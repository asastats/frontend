"""WebSocket API (#49): block-time accounts pushed as they change.

`wss://<site>/api/v2/live/`, authenticated at the handshake with the REST
API's `Authorization` header. One page per connection; the first message is
the whole account, later ones RFC 7386 merge patches of it. It reads the live
pass's `lvn:` snapshots, so it adds no engine load. See docs/logbook.md.
"""

import asyncio
import hashlib
import json
import logging
import time
from urllib.parse import parse_qs

import msgpack
from algosdk.encoding import is_valid_address
from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpRequest
from django.utils import translation
from django.utils.translation import gettext
from rest_framework.exceptions import (
    AuthenticationFailed,
    PermissionDenied,
    ValidationError,
)

from api import live
from api.authentication import ApiKeyAuthentication, RevocableJWTAuthentication
from api.main import (
    annotated_account,
    fetch_and_serialize_account,
    fiat_choices_text,
    processed_account,
    resolved_nft_links,
)
from api.tiers import bundle_limit_text, max_addresses
from api.translation import translated_engine_text
from utils.clients import redis_instance
from languages.services import api_language
from utils.helpers import check_bundle_addresses

logger = logging.getLogger(__name__)

#: The route, matched before the site's origin-checked WebSocket stack.
STREAM_PATH = "/api/v2/live/"
#: Open connections per account: `wsc:<user pk>`, members scored by heartbeat.
CONNECTIONS_PREFIX = "wsc"
#: A connection that has not refreshed its member for this long is gone.
CONNECTION_STALE = 120
#: Seconds between snapshot checks; a block is ~2.8 s.
TICK = 1.0
#: Seconds between renewing the page in the live pass and the member above.
RENEW_EVERY = 30
#: Seconds between checks that the credential and the tier still hold.
RECHECK_EVERY = 300
#: Seconds of silence before a heartbeat frame (nginx reads time out at 241).
HEARTBEAT_EVERY = 60
#: Subscribe messages one connection may send per minute.
SUBSCRIBES_PER_MINUTE = 10
#: Largest snapshot frame sent; see the historic consumer's batching note.
MAX_FRAME = 1_000_000
#: Subscribe options passed on to `processed_account`, as REST query params.
OPTIONS = ("fiat", "usd", "headers", "limit")
#: Close codes: 4000 plus the HTTP status the condition would be over REST.
CLOSE_UNAUTHENTICATED = 4401
CLOSE_FORBIDDEN = 4403
CLOSE_TOO_MANY = 4429
CLOSE_UNAVAILABLE = 4503


def off_thread(function):
    """Run `function` in a worker thread; only for Redis and engine calls.

    The default thread-sensitive executor is one thread per process, so an
    engine call there would stall every other connection.
    """
    return sync_to_async(function, thread_sensitive=False)


# # documents
def keyed(account):
    """Return `account` with its item lists keyed by identity.

    `asaitems` by asset id and `nftcollections` by name, as strings, so a
    merge patch can name one row. Items without an identity keep their index.

    :param account: a processed account, as the REST API returns it
    :type account: dict
    :return: dict
    """
    def by(items, identity):
        result = {}
        for index, item in enumerate(items or ()):
            key = identity(item)
            result[str(index if key is None else key)] = item
        return result

    document = dict(account)
    if "asaitems" in document:
        document["asaitems"] = by(
            document["asaitems"], lambda item: (item.get("asset") or {}).get("id")
        )
    if "nftcollections" in document:
        document["nftcollections"] = by(
            document["nftcollections"], lambda item: item.get("name")
        )
    return document


def merge_patch(old, new):
    """Return the RFC 7386 merge patch that turns `old` into `new`.

    :param old: the document the client holds
    :type old: dict
    :param new: the current document
    :type new: dict
    :return: dict, empty when nothing changed
    """
    patch = {}
    for key in old:
        if key not in new:
            patch[key] = None
    for key, value in new.items():
        if key not in old:
            patch[key] = value
        elif isinstance(value, dict) and isinstance(old[key], dict) and value:
            inner = merge_patch(old[key], value)
            if inner:
                patch[key] = inner
        elif value != old[key]:
            patch[key] = value
    return patch


def encoded(content):
    """Return `content` as JSON text, decimals included.

    :param content: a frame
    :type content: dict
    :return: str
    """
    return json.dumps(content, cls=DjangoJSONEncoder, separators=(",", ":"))


def normalized(document):
    """Return `document` as the client will decode it.

    Decimals become strings on the wire, so patches are computed on the
    decoded form or every Decimal would differ from its string.

    :param document: a keyed account
    :type document: dict
    :return: dict
    """
    return json.loads(encoded(document))


# # authentication and limits (sync: database and Redis)
def authenticate(headers):
    """Return the user the handshake's `Authorization` header names, or None.

    :param headers: the ASGI scope's headers
    :type headers: list of (bytes, bytes)
    :raises AuthenticationFailed: for a bad or revoked credential
    :raises PermissionDenied: for a server key whose tier lost keys
    :return: :class:`django.contrib.auth.models.User` or None
    """
    value = dict(headers).get(b"authorization", b"")
    # DRF >= 3.18 reads `request.headers`, simplejwt reads `request.META`.
    request = HttpRequest()
    request.META["HTTP_AUTHORIZATION"] = value.decode("latin-1")
    for authenticator in (RevocableJWTAuthentication(), ApiKeyAuthentication()):
        result = authenticator.authenticate(request)
        if result is not None:
            return result[0]
    return None


def entitlement(user):
    """Return `(permission, connection limit, refusal)` for `user`.

    :param user: the authenticated user
    :type user: :class:`django.contrib.auth.models.User`
    :return: tuple of (int, int, tuple of (int, str, str) or None)
    """
    profile = getattr(user, "profile", None)
    permission = getattr(profile, "permission", 0) or 0
    limit = profile.websocket_connections_limit() if profile else 0
    if not limit or live.is_shared_token(user.pk):
        return permission, 0, (
            CLOSE_FORBIDDEN,
            "forbidden",
            gettext(
                "The WebSocket API comes with Professional and Cluster subscriptions."
            ),
        )
    if not live.subscribing_enabled():
        return permission, limit, (
            CLOSE_UNAVAILABLE,
            "unavailable",
            gettext("Live data is not available right now; use the REST API."),
        )
    return permission, limit, None


def claim(user_pk, channel, limit, client=None, now=None):
    """Register `channel` as one of the account's open connections, if it fits.

    :param user_pk: the account
    :type user_pk: int
    :param channel: this connection's unique name
    :type channel: str
    :param limit: connections the tier allows
    :type limit: int
    :param client: Redis client instance, for tests
    :param now: unix time, for tests
    :type now: float
    :return: bool
    """
    client = redis_instance() if client is None else client
    now = time.time() if now is None else now
    key = f"{CONNECTIONS_PREFIX}:{user_pk}"
    client.zremrangebyscore(key, "-inf", now - CONNECTION_STALE)
    if client.zcard(key) >= limit:
        return False
    client.zadd(key, {channel: now})
    client.expire(key, CONNECTION_STALE)
    return True


def refresh(user_pk, channel, client=None, now=None):
    """Keep `channel`'s registration alive.

    :param user_pk: the account
    :type user_pk: int
    :param channel: this connection's unique name
    :type channel: str
    :param client: Redis client instance, for tests
    :param now: unix time, for tests
    :type now: float
    """
    client = redis_instance() if client is None else client
    now = time.time() if now is None else now
    key = f"{CONNECTIONS_PREFIX}:{user_pk}"
    client.zadd(key, {channel: now})
    client.expire(key, CONNECTION_STALE)


def release(user_pk, channel, client=None):
    """Forget `channel`'s registration.

    :param user_pk: the account
    :type user_pk: int
    :param channel: this connection's unique name
    :type channel: str
    :param client: Redis client instance, for tests
    """
    client = redis_instance() if client is None else client
    client.zrem(f"{CONNECTIONS_PREFIX}:{user_pk}", channel)


# # pages (sync)
def resolve(page, permission):
    """Return the addresses `page` names, checked against the tier.

    :param page: an address or a bundle hash
    :type page: str
    :param permission: the caller's permission integer
    :type permission: int
    :raises ValidationError: for an unknown page or a bundle over the limit
    :return: str, "" for a single address
    """
    if not isinstance(page, str):
        raise ValidationError(gettext("`page` is an address or a bundle hash."))
    if is_valid_address(page):
        return ""
    addresses = check_bundle_addresses(page) if len(page) == 40 else ""
    if not addresses:
        raise ValidationError(gettext("`page` is an address or a bundle hash."))
    allowed = max_addresses(permission)
    asked = len(addresses.split())
    if asked > allowed:
        raise ValidationError(bundle_limit_text(asked, allowed))
    return addresses


def checked_options(content):
    """Return the subscribe message's processing options.

    :param content: the subscribe message
    :type content: dict
    :raises ValidationError: for an option `processed_account` would refuse
    :return: dict
    """
    options = {key: content[key] for key in OPTIONS if key in content}
    if "limit" in options:
        limit = options["limit"]
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValidationError(gettext("`limit` is a positive integer."))
    fiat = str(options.get("fiat") or "").upper()
    if fiat and fiat not in settings.FIAT_CURRENCIES:
        raise ValidationError({"fiat": fiat_choices_text()})
    return options


def document_from(serialized, options):
    """Return the keyed, wire-normal document for an engine account.

    :param serialized: the engine's payload or a live snapshot, annotated
    :type serialized: dict
    :param options: the subscription's processing options
    :type options: dict
    :return: dict
    """
    processed = processed_account(resolved_nft_links(serialized), options)
    return normalized(keyed(translated_engine_text(processed)))


def first_document(page, addresses, options):
    """Return `(document, digest)` for a new subscription.

    From the live snapshot when the pass has one, else from the engine, as
    the REST API's first request is.

    :param page: an address or a bundle hash
    :type page: str
    :param addresses: the bundle's addresses, "" for a single address
    :type addresses: str
    :param options: the subscription's processing options
    :type options: dict
    :return: tuple of (dict, str)
    """
    raw, digest = raw_snapshot(page, addresses)
    if raw is not None:
        serialized = annotated_account(msgpack.unpackb(raw, strict_map_key=False))
    else:
        serialized = fetch_and_serialize_account(page, addresses)
    return document_from(serialized, options), digest


def raw_snapshot(page, addresses, client=None):
    """Return `(bytes, digest)` of the page's live snapshot, or `(None, "")`.

    :param page: an address or a bundle hash
    :type page: str
    :param addresses: the bundle's addresses, "" for a single address
    :type addresses: str
    :param client: Redis client instance, for tests
    :return: tuple
    """
    client = redis_instance() if client is None else client
    raw = client.get(f"{live.SNAPSHOT_PREFIX}:{live.page_key(page, addresses)}")
    if not raw:
        return None, ""
    return raw, hashlib.sha256(raw).hexdigest()


def changed_document(page, addresses, options, digest):
    """Return `(document, digest)` when the snapshot moved past `digest`.

    :param page: an address or a bundle hash
    :type page: str
    :param addresses: the bundle's addresses, "" for a single address
    :type addresses: str
    :param options: the subscription's processing options
    :type options: dict
    :param digest: the digest of the snapshot last sent
    :type digest: str
    :return: tuple of (dict, str), or None when unchanged or absent
    """
    raw, current = raw_snapshot(page, addresses)
    if raw is None or current == digest:
        return None
    serialized = annotated_account(msgpack.unpackb(raw, strict_map_key=False))
    return document_from(serialized, options), current


class LiveConsumer(AsyncJsonWebsocketConsumer):
    """One API caller's live connection; see the module docstring."""

    @classmethod
    async def encode_json(cls, content):
        """Encode decimals as the REST API does."""
        return encoded(content)

    async def connect(self):
        """Accept, then authenticate and admit, or say why and close."""
        self.user = None
        self.subscription = None
        self.loop = None
        self.subscribes = []
        await self.accept()

        admitted = await self.admitted()
        if admitted is None:
            return None
        user, permission, limit = admitted
        if not await off_thread(claim)(user.pk, self.channel_name, limit):
            return await self.refuse(
                CLOSE_TOO_MANY,
                "too_many_connections",
                gettext("Your subscription allows %(limit)s open connections.")
                % {"limit": limit},
            )

        self.user = user
        self.permission = permission
        self.checked = self.sent = time.monotonic()
        await self.send_json({"type": "ready", "connections": limit})
        self.loop = asyncio.ensure_future(self.watch())

    async def admitted(self):
        """Return `(user, permission, limit)`, or None after refusing the caller."""
        try:
            user = await database_sync_to_async(authenticate)(
                self.scope.get("headers", [])
            )
        except AuthenticationFailed as error:
            return await self.refuse(
                CLOSE_UNAUTHENTICATED, "not_authenticated", str(error.detail)
            )
        except PermissionDenied as error:
            return await self.refuse(CLOSE_FORBIDDEN, "forbidden", str(error.detail))
        if user is None:
            return await self.refuse(
                CLOSE_UNAUTHENTICATED,
                "not_authenticated",
                gettext(
                    "Send `Authorization: Bearer <token>` or `Authorization: "
                    "Api-Key <key>` with the handshake."
                ),
            )

        permission, limit, refusal = await database_sync_to_async(entitlement)(user)
        if refusal:
            return await self.refuse(*refusal)
        return user, permission, limit

    async def refuse(self, code, error, detail):
        """Send an error frame and close with `code`."""
        await self.send_json({"type": "error", "error": error, "detail": detail})
        await self.close(code=code)

    async def disconnect(self, code):
        """Stop watching and free the connection slot."""
        if self.loop is not None:
            self.loop.cancel()
        if self.user is not None:
            await off_thread(release)(self.user.pk, self.channel_name)

    async def error(self, error, detail):
        """Send an error frame and keep the connection."""
        await self.send_json({"type": "error", "error": error, "detail": detail})

    async def receive_json(self, content, **kwargs):
        """Handle `subscribe`, `unsubscribe` and `ping`."""
        if self.user is None:
            return
        action = content.get("action") if isinstance(content, dict) else None
        if action == "ping":
            return await self.send_json({"type": "pong"})
        if action == "unsubscribe":
            self.subscription = None
            return await self.send_json({"type": "unsubscribed"})
        if action == "subscribe":
            return await self.subscribe(content)
        await self.error(
            "bad_request", gettext("`action` is one of subscribe, unsubscribe, ping.")
        )

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        """Refuse what is not JSON instead of dropping the connection."""
        try:
            return await super().receive(text_data, bytes_data, **kwargs)
        except (ValueError, TypeError):
            await self.error("bad_request", gettext("Send JSON text frames."))

    async def subscribe(self, content):
        """Watch the page `content` names, starting with the whole account."""
        now = time.monotonic()
        self.subscribes = [moment for moment in self.subscribes if now - moment < 60]
        if len(self.subscribes) >= SUBSCRIBES_PER_MINUTE:
            return await self.error(
                "throttled",
                gettext("At most %(count)s subscribes a minute.")
                % {"count": SUBSCRIBES_PER_MINUTE},
            )
        self.subscribes.append(now)

        page = content.get("page")
        try:
            addresses = await off_thread(resolve)(page, self.permission)
            options = checked_options(content)
        except ValidationError as error:
            return await self.error("bad_request", _detail(error))

        if not await self.renew(page, addresses):
            return

        try:
            document, digest = await off_thread(first_document)(
                page, addresses, options
            )
        except Exception as error:  # noqa: BLE001 - the engine may be down
            logger.warning("api stream first document failed: %s", error)
            return await self.error(
                "unavailable", gettext("The account could not be valued; try again.")
            )

        frame = {"type": "snapshot", "page": page, "data": document}
        if len(encoded(frame)) > MAX_FRAME:
            return await self.error(
                "too_large",
                gettext(
                    "This account is too large for one frame; subscribe with "
                    "`headers` or `limit`."
                ),
            )
        self.subscription = {
            "page": page,
            "addresses": addresses,
            "options": options,
            "document": document,
            "digest": digest,
            "renewed": now,
        }
        await self.send_json(frame)
        self.sent = time.monotonic()

    async def renew(self, page, addresses):
        """Keep the page in the live pass; False, with an error sent, if over cap."""
        fresh = await off_thread(live.subscribe)(
            page, addresses, self.user.pk, self.permission
        )
        if not fresh:
            self.subscription = None
            await self.error(
                "live_set_full",
                gettext(
                    "This page does not fit the addresses your subscription keeps "
                    "live; unsubscribe elsewhere or use the REST API."
                ),
            )
        return fresh

    async def watch(self):
        """Push changes, renew, heartbeat; runs until the connection closes."""
        renewed = time.monotonic()
        while True:
            await asyncio.sleep(TICK)
            try:
                renewed = await self.step(renewed)
            except Exception as error:  # noqa: BLE001 - keep the connection
                logger.warning("api stream step failed: %s", error, exc_info=True)

    async def step(self, renewed):
        """Run one tick and return when the connection was last renewed."""
        now = time.monotonic()
        if now - self.checked >= RECHECK_EVERY:
            self.checked = now
            admitted = await self.admitted()
            if admitted is None:
                self.subscription = None
                return renewed
            self.permission = admitted[1]

        subscription = self.subscription
        if now - renewed >= RENEW_EVERY:
            await off_thread(refresh)(self.user.pk, self.channel_name)
            if subscription is not None:
                await self.renew(subscription["page"], subscription["addresses"])
                subscription = self.subscription
            renewed = now

        if subscription is not None:
            changed = await off_thread(changed_document)(
                subscription["page"],
                subscription["addresses"],
                subscription["options"],
                subscription["digest"],
            )
            if changed is not None and self.subscription is subscription:
                document, digest = changed
                patch = merge_patch(subscription["document"], document)
                subscription["document"] = document
                subscription["digest"] = digest
                if patch:
                    await self.send_json(
                        {"type": "update", "page": subscription["page"], "patch": patch}
                    )
                    self.sent = now

        if now - self.sent >= HEARTBEAT_EVERY:
            await self.send_json({"type": "heartbeat"})
            self.sent = now
        return renewed


def _detail(error):
    """Return a ValidationError's detail as one string."""
    detail = error.detail
    if isinstance(detail, dict):
        detail = next(iter(detail.values()))
    if isinstance(detail, list):
        detail = detail[0] if detail else ""
    return str(detail)


def stream_language(scope):
    """Return the handshake's `?lang=` language, else English.

    :param scope: the ASGI scope
    :type scope: dict
    :var query: the handshake's query parameters
    :type query: dict
    :return: str
    """
    query = parse_qs((scope.get("query_string") or b"").decode("latin-1"))
    return api_language(STREAM_PATH, (query.get("lang") or [None])[0])


class WebsocketApplication:
    """The WebSocket app: the API stream at `STREAM_PATH`, else `site`.

    The stream is outside the origin check because server clients send no
    `Origin`; it authenticates by header, never by cookie.

    :param site: the site's origin-checked WebSocket stack
    """

    def __init__(self, site):
        self.site = site
        self.stream = LiveConsumer.as_asgi()

    async def __call__(self, scope, receive, send):
        """Dispatch on the path."""
        if scope.get("path") == STREAM_PATH:
            # The consumer's tasks and threads inherit the language.
            with translation.override(stream_language(scope)):
                return await self.stream(scope, receive, send)
        return await self.site(scope, receive, send)
