"""Testing module for :py:mod:`api.stream` (WebSocket API, #49)."""

import asyncio
import hashlib
from decimal import Decimal

import msgpack
import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import User
from django.utils import translation
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import AccessToken

from api import stream
from core.models import ApiKey, Profile
from utils.constants.users import (
    SUBSCRIPTION_TIER_PERMISSIONS,
    WEBSOCKET_CONNECTIONS_PER_TIER,
)

ADDRESS = "GCXBS5KQR344RES6HNNOQQ4WWIWV25LCE63JHIMOOFOHFF4P4MGSIX3V54"
OTHER = "JAP6KI4NSFRI3USI2LWXH5VZDTJNR6GHNTOS7DUU7G4QRAIB4TAQCI7ZAE"
BUNDLE = "a" * 40


class FakeRedis:
    """The few commands `api.stream` uses, in memory."""

    def __init__(self):
        self.values = {}
        self.sets = {}

    def get(self, key):
        return self.values.get(key)

    def zadd(self, key, mapping):
        self.sets.setdefault(key, {}).update(mapping)

    def zcard(self, key):
        return len(self.sets.get(key, {}))

    def zrem(self, key, member):
        self.sets.get(key, {}).pop(member, None)

    def zremrangebyscore(self, key, low, high):
        members = self.sets.get(key, {})
        for member, score in list(members.items()):
            if score <= high:
                del members[member]

    def expire(self, key, seconds):
        pass


def _account(price="1.5", extra=None):
    account = {
        "total": {"value": price, "pricealgo": "0.2"},
        "asaitems": [
            {"asset": {"id": 31566704, "unit": "USDC"}, "value": price, "programs": []},
            {"asset": {"id": 0, "unit": "ALGO"}, "value": "10", "programs": []},
        ],
        "nftcollections": [{"name": "Cats", "value": "3", "nfts": []}],
    }
    if extra:
        account.update(extra)
    return account


def _user(username, tier="Professional"):
    user = User.objects.create(username=username)
    Profile.objects.filter(user=user).update(
        permission=SUBSCRIPTION_TIER_PERMISSIONS.get(tier, 0)
    )
    return User.objects.get(pk=user.pk)


# # documents
class TestKeyedAndPatch:
    def test_api_stream_keyed_keys_items_by_identity(self):
        document = stream.keyed(_account())
        assert list(document["asaitems"]) == ["31566704", "0"]
        assert list(document["nftcollections"]) == ["Cats"]
        assert document["total"] == {"value": "1.5", "pricealgo": "0.2"}

    def test_api_stream_keyed_falls_back_to_the_index(self):
        document = stream.keyed({"asaitems": [{"value": "1"}], "nftcollections": [{}]})
        assert document["asaitems"] == {"0": {"value": "1"}}
        assert document["nftcollections"] == {"0": {}}

    def test_api_stream_keyed_leaves_a_headerless_account(self):
        assert stream.keyed({"total": {}}) == {"total": {}}

    def test_api_stream_keyed_does_not_change_its_input(self):
        account = _account()
        stream.keyed(account)
        assert isinstance(account["asaitems"], list)

    def test_api_stream_merge_patch_sends_only_differences(self):
        old = stream.keyed(_account("1.5"))
        new = stream.keyed(_account("1.6"))
        assert stream.merge_patch(old, new) == {
            "total": {"value": "1.6"},
            "asaitems": {"31566704": {"value": "1.6"}},
        }

    def test_api_stream_merge_patch_removes_and_adds_keys(self):
        old = {"a": 1, "b": {"c": 1, "d": 2}}
        new = {"b": {"c": 1}, "e": [1]}
        assert stream.merge_patch(old, new) == {"a": None, "b": {"d": None}, "e": [1]}

    def test_api_stream_merge_patch_replaces_lists_and_empty_dicts(self):
        assert stream.merge_patch({"a": [1], "b": {"x": 1}}, {"a": [2], "b": {}}) == {
            "a": [2],
            "b": {},
        }

    def test_api_stream_merge_patch_replaces_a_dict_with_a_scalar(self):
        assert stream.merge_patch({"a": {"x": 1}}, {"a": 3}) == {"a": 3}

    def test_api_stream_merge_patch_of_equal_documents_is_empty(self):
        assert stream.merge_patch(_account(), _account()) == {}

    @pytest.mark.parametrize("price", ("1.5", "2"))
    def test_api_stream_patch_applied_rebuilds_the_new_document(self, price):
        """RFC 7386 applied by a client gives back the new document."""

        def apply(target, patch):
            result = dict(target)
            for key, value in patch.items():
                if value is None:
                    result.pop(key, None)
                elif isinstance(value, dict) and isinstance(result.get(key), dict):
                    result[key] = apply(result[key], value)
                else:
                    result[key] = value
            return result

        old = stream.keyed(_account("1.5", {"gone": 1}))
        new = stream.keyed(_account(price, {"added": {"x": 1}}))
        assert apply(old, stream.merge_patch(old, new)) == new

    def test_api_stream_normalized_turns_decimals_into_strings(self):
        assert stream.normalized({"value": Decimal("1.50")}) == {"value": "1.50"}

    def test_api_stream_encoded_is_compact(self):
        assert stream.encoded({"a": 1, "b": Decimal("2")}) == '{"a":1,"b":"2"}'


# # authentication and limits
@pytest.mark.django_db
class TestAuthenticate:
    def test_api_stream_authenticate_without_a_header(self):
        assert stream.authenticate([]) is None

    def test_api_stream_authenticate_a_jwt(self):
        user = _user("ws_jwt")
        token = AccessToken.for_user(user)
        assert stream.authenticate([(b"authorization", f"Bearer {token}".encode())]) == user

    def test_api_stream_authenticate_a_server_key(self):
        user = _user("ws_key")
        _, secret = ApiKey.issue(user.profile, "bot")
        headers = [(b"authorization", f"Api-Key {secret}".encode())]
        assert stream.authenticate(headers) == user


@pytest.mark.django_db
class TestEntitlement:
    def test_api_stream_constant(self):
        assert WEBSOCKET_CONNECTIONS_PER_TIER == {"Professional": 3, "Cluster": 20}

    @pytest.mark.parametrize("tier,limit", (("Professional", 3), ("Cluster", 20)))
    def test_api_stream_entitlement_allows_professional_and_up(
        self, settings, tier, limit
    ):
        settings.API_LIVE_ENABLED = True
        user = _user(f"ent_{tier}", tier)
        permission, allowed, refusal = stream.entitlement(user)
        assert permission == SUBSCRIPTION_TIER_PERMISSIONS[tier]
        assert allowed == limit
        assert refusal is None

    @pytest.mark.parametrize("tier", ("Trial", "Intro", "Asastatser"))
    def test_api_stream_entitlement_refuses_below_professional(self, settings, tier):
        settings.API_LIVE_ENABLED = True
        _, allowed, refusal = stream.entitlement(_user(f"ent_{tier}", tier))
        assert allowed == 0
        assert refusal[0] == stream.CLOSE_FORBIDDEN

    def test_api_stream_entitlement_refuses_a_shared_token(self, settings):
        settings.API_LIVE_ENABLED = True
        user = _user("ent_shared")
        settings.API_LIVE_SHARED_TOKEN_USER_IDS = frozenset({user.pk})
        assert stream.entitlement(user)[2][0] == stream.CLOSE_FORBIDDEN

    def test_api_stream_entitlement_refuses_a_user_without_profile(self, settings):
        settings.API_LIVE_ENABLED = True

        class _Bare:
            pk = 1

        assert stream.entitlement(_Bare())[1:] == (
            0,
            (
                stream.CLOSE_FORBIDDEN,
                "forbidden",
                "The WebSocket API comes with Professional and Cluster subscriptions.",
            ),
        )

    def test_api_stream_entitlement_needs_the_live_pass(self, settings):
        settings.API_LIVE_ENABLED = False
        assert stream.entitlement(_user("ent_off"))[2][0] == stream.CLOSE_UNAVAILABLE


class TestConnections:
    def test_api_stream_claim_up_to_the_limit(self):
        client = FakeRedis()
        assert stream.claim(7, "a", 2, client, now=100)
        assert stream.claim(7, "b", 2, client, now=100)
        assert not stream.claim(7, "c", 2, client, now=100)

    def test_api_stream_claim_forgets_stale_connections(self):
        client = FakeRedis()
        stream.claim(7, "a", 1, client, now=100)
        assert not stream.claim(7, "b", 1, client, now=100 + stream.CONNECTION_STALE - 1)
        assert stream.claim(7, "b", 1, client, now=100 + stream.CONNECTION_STALE)

    def test_api_stream_refresh_keeps_a_connection_alive(self):
        client = FakeRedis()
        stream.claim(7, "a", 1, client, now=100)
        stream.refresh(7, "a", client, now=200)
        assert not stream.claim(7, "b", 1, client, now=100 + stream.CONNECTION_STALE)

    def test_api_stream_release_frees_the_slot(self):
        client = FakeRedis()
        stream.claim(7, "a", 1, client, now=100)
        stream.release(7, "a", client)
        assert stream.claim(7, "b", 1, client, now=100)

    def test_api_stream_connection_functions_default_to_redis(self, mocker):
        client = FakeRedis()
        mocker.patch("api.stream.redis_instance", return_value=client)
        assert stream.claim(7, "a", 1)
        stream.refresh(7, "a")
        stream.release(7, "a")
        assert client.zcard("wsc:7") == 0


# # pages
class TestResolveAndOptions:
    def test_api_stream_resolve_an_address(self):
        assert stream.resolve(ADDRESS, 0) == ""

    @pytest.mark.parametrize("page", (None, 5, "nope", "b" * 40))
    def test_api_stream_resolve_refuses_unknown_pages(self, mocker, page):
        mocker.patch("api.stream.check_bundle_addresses", return_value="")
        with pytest.raises(ValidationError):
            stream.resolve(page, 0)

    def test_api_stream_resolve_a_bundle(self, mocker):
        mocker.patch(
            "api.stream.check_bundle_addresses", return_value=f"{ADDRESS} {OTHER}"
        )
        permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
        assert stream.resolve(BUNDLE, permission) == f"{ADDRESS} {OTHER}"

    def test_api_stream_resolve_enforces_the_address_limit(self, mocker):
        mocker.patch(
            "api.stream.check_bundle_addresses", return_value=" ".join([ADDRESS] * 6)
        )
        permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
        with pytest.raises(ValidationError, match="6 addresses"):
            stream.resolve(BUNDLE, permission)

    def test_api_stream_checked_options_keeps_known_keys(self, settings):
        settings.FIAT_CURRENCIES = {"USD": {}, "EUR": {}}
        content = {"action": "subscribe", "fiat": "eur", "limit": 3, "x": 1}
        assert stream.checked_options(content) == {"fiat": "eur", "limit": 3}

    @pytest.mark.parametrize("limit", (0, -1, "3", True, 1.5))
    def test_api_stream_checked_options_refuses_a_bad_limit(self, limit):
        with pytest.raises(ValidationError):
            stream.checked_options({"limit": limit})

    def test_api_stream_checked_options_refuses_an_unknown_fiat(self, settings):
        settings.FIAT_CURRENCIES = {"USD": {}}
        with pytest.raises(ValidationError):
            stream.checked_options({"fiat": "XYZ"})


class TestDocuments:
    def test_api_stream_raw_snapshot_absent(self):
        assert stream.raw_snapshot(ADDRESS, "", FakeRedis()) == (None, "")

    def test_api_stream_raw_snapshot_present(self, mocker):
        client = FakeRedis()
        client.values[f"lvn:{ADDRESS}"] = b"raw"
        mocker.patch("api.stream.redis_instance", return_value=client)
        assert stream.raw_snapshot(ADDRESS, "") == (
            b"raw",
            hashlib.sha256(b"raw").hexdigest(),
        )

    def test_api_stream_first_document_from_the_snapshot(self, mocker):
        client = FakeRedis()
        client.values[f"lvn:{ADDRESS}"] = msgpack.packb(_account())
        mocker.patch("api.stream.redis_instance", return_value=client)
        engine = mocker.patch("api.stream.fetch_and_serialize_account")
        document, digest = stream.first_document(ADDRESS, "", {})
        assert document == stream.keyed(_account())
        assert digest
        engine.assert_not_called()

    def test_api_stream_first_document_from_the_engine(self, mocker):
        mocker.patch("api.stream.redis_instance", return_value=FakeRedis())
        engine = mocker.patch(
            "api.stream.fetch_and_serialize_account", return_value=_account()
        )
        document, digest = stream.first_document(ADDRESS, "", {"headers": True})
        engine.assert_called_once_with(ADDRESS, "")
        assert digest == ""
        assert "Cats" in document["nftcollections"]

    def test_api_stream_changed_document(self, mocker):
        client = FakeRedis()
        raw = msgpack.packb(_account("2"))
        client.values[f"lvn:{ADDRESS}"] = raw
        mocker.patch("api.stream.redis_instance", return_value=client)
        digest = hashlib.sha256(raw).hexdigest()

        assert stream.changed_document(ADDRESS, "", {}, digest) is None
        document, current = stream.changed_document(ADDRESS, "", {}, "old")
        assert current == digest
        assert document["total"]["value"] == "2"

    def test_api_stream_changed_document_without_a_snapshot(self, mocker):
        mocker.patch("api.stream.redis_instance", return_value=FakeRedis())
        assert stream.changed_document(ADDRESS, "", {}, "") is None

    def test_api_stream_detail_shapes(self):
        assert stream._detail(ValidationError("plain")) == "plain"
        assert stream._detail(ValidationError({"fiat": "One of"})) == "One of"
        error = ValidationError("x")
        error.detail = []
        assert stream._detail(error) == ""


# # the consumer
@pytest.fixture
def live_world(mocker, settings):
    """Live pass on, Redis in memory, ticks fast, the engine mocked."""
    settings.API_LIVE_ENABLED = True
    client = FakeRedis()
    mocker.patch("api.stream.redis_instance", return_value=client)
    mocker.patch("api.stream.TICK", 0.01)
    subscribe = mocker.patch("api.live.subscribe", return_value=True)
    engine = mocker.patch(
        "api.stream.fetch_and_serialize_account", return_value=_account()
    )
    return {"redis": client, "subscribe": subscribe, "engine": engine}


async def _connect(header):
    headers = [(b"authorization", header.encode())] if header else []
    communicator = WebsocketCommunicator(
        stream.LiveConsumer.as_asgi(), stream.STREAM_PATH, headers=headers
    )
    connected, _ = await communicator.connect()
    assert connected
    return communicator


async def _keyed_user(username, tier="Professional"):
    def make():
        user = _user(username, "Professional")
        _, secret = ApiKey.issue(user.profile, "bot")
        Profile.objects.filter(user=user).update(
            permission=SUBSCRIPTION_TIER_PERMISSIONS.get(tier, 0)
        )
        return user, secret

    return await sync_to_async(make)()


async def _closed_with(communicator, code, error):
    frame = await communicator.receive_json_from()
    assert frame["type"] == "error"
    assert frame["error"] == error
    closed = await communicator.receive_output()
    assert closed == {"type": "websocket.close", "code": code}
    return frame


@pytest.mark.django_db(transaction=True)
class TestLiveConsumer:
    async def test_api_stream_consumer_refuses_no_header(self, live_world):
        communicator = await _connect("")
        frame = await _closed_with(
            communicator, stream.CLOSE_UNAUTHENTICATED, "not_authenticated"
        )
        assert "Api-Key" in frame["detail"]

    async def test_api_stream_consumer_refuses_a_bad_key(self, live_world):
        communicator = await _connect("Api-Key asak_nope")
        await _closed_with(communicator, stream.CLOSE_UNAUTHENTICATED, "not_authenticated")

    async def test_api_stream_consumer_refuses_a_downgraded_key(self, live_world):
        _, secret = await _keyed_user("ws_down", "Asastatser")
        communicator = await _connect(f"Api-Key {secret}")
        await _closed_with(communicator, stream.CLOSE_FORBIDDEN, "forbidden")

    async def test_api_stream_consumer_refuses_asastatser_jwt(self, live_world):
        from asgiref.sync import sync_to_async

        user = await sync_to_async(_user)("ws_asa", "Asastatser")
        token = AccessToken.for_user(user)
        communicator = await _connect(f"Bearer {token}")
        frame = await _closed_with(communicator, stream.CLOSE_FORBIDDEN, "forbidden")
        assert "Professional and Cluster" in frame["detail"]

    async def test_api_stream_consumer_says_when_live_is_off(self, live_world, settings):
        settings.API_LIVE_ENABLED = False
        _, secret = await _keyed_user("ws_off")
        communicator = await _connect(f"Api-Key {secret}")
        await _closed_with(communicator, stream.CLOSE_UNAVAILABLE, "unavailable")

    async def test_api_stream_consumer_caps_connections(self, live_world):
        _, secret = await _keyed_user("ws_cap")
        open_ones = []
        for _ in range(3):
            communicator = await _connect(f"Api-Key {secret}")
            assert await communicator.receive_json_from() == {
                "type": "ready",
                "connections": 3,
            }
            open_ones.append(communicator)

        fourth = await _connect(f"Api-Key {secret}")
        frame = await _closed_with(fourth, stream.CLOSE_TOO_MANY, "too_many_connections")
        assert "3 open connections" in frame["detail"]

        await open_ones[0].disconnect()
        fifth = await _connect(f"Api-Key {secret}")
        assert (await fifth.receive_json_from())["type"] == "ready"
        for communicator in (*open_ones[1:], fifth):
            await communicator.disconnect()

    async def test_api_stream_consumer_snapshot_then_patches(self, live_world):
        _, secret = await _keyed_user("ws_flow")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()

        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        snapshot = await communicator.receive_json_from()
        assert snapshot == {
            "type": "snapshot",
            "page": ADDRESS,
            "data": stream.keyed(_account()),
        }
        live_world["engine"].assert_called_once_with(ADDRESS, "")

        live_world["redis"].values[f"lvn:{ADDRESS}"] = msgpack.packb(_account("1.7"))
        update = await communicator.receive_json_from(timeout=2)
        assert update == {
            "type": "update",
            "page": ADDRESS,
            "patch": {
                "total": {"value": "1.7"},
                "asaitems": {"31566704": {"value": "1.7"}},
            },
        }

        # The same snapshot again sends nothing; a ping still answers.
        await communicator.send_json_to({"action": "ping"})
        assert await communicator.receive_json_from() == {"type": "pong"}

        await communicator.send_json_to({"action": "unsubscribe"})
        assert await communicator.receive_json_from() == {"type": "unsubscribed"}
        live_world["redis"].values[f"lvn:{ADDRESS}"] = msgpack.packb(_account("9"))
        assert await communicator.receive_nothing(timeout=0.2)
        await communicator.disconnect()

    async def test_api_stream_consumer_skips_a_snapshot_with_no_change(
        self, live_world
    ):
        """A new snapshot whose processed figures are the same sends nothing."""
        live_world["redis"].values[f"lvn:{ADDRESS}"] = msgpack.packb(_account())
        _, secret = await _keyed_user("ws_same")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        await communicator.receive_json_from()

        reordered = dict(reversed(list(_account().items())))
        raw = msgpack.packb(reordered)
        assert raw != live_world["redis"].values[f"lvn:{ADDRESS}"]
        live_world["redis"].values[f"lvn:{ADDRESS}"] = raw
        assert await communicator.receive_nothing(timeout=0.2)
        await communicator.disconnect()

    async def test_api_stream_consumer_reports_a_full_live_set(self, live_world):
        live_world["subscribe"].return_value = False
        _, secret = await _keyed_user("ws_full")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        frame = await communicator.receive_json_from()
        assert frame["error"] == "live_set_full"
        live_world["engine"].assert_not_called()
        await communicator.disconnect()

    async def test_api_stream_consumer_bad_requests_keep_the_connection(
        self, live_world
    ):
        _, secret = await _keyed_user("ws_bad")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()

        await communicator.send_to(text_data="not json")
        assert (await communicator.receive_json_from())["error"] == "bad_request"
        await communicator.send_json_to({"action": "dance"})
        assert (await communicator.receive_json_from())["error"] == "bad_request"
        await communicator.send_json_to(["subscribe"])
        assert (await communicator.receive_json_from())["error"] == "bad_request"
        await communicator.send_json_to({"action": "subscribe", "page": "nope"})
        frame = await communicator.receive_json_from()
        assert frame["error"] == "bad_request"
        assert "address or a bundle hash" in frame["detail"]

        await communicator.send_json_to({"action": "ping"})
        assert await communicator.receive_json_from() == {"type": "pong"}
        await communicator.disconnect()

    async def test_api_stream_consumer_throttles_subscribes(self, live_world, mocker):
        mocker.patch("api.stream.SUBSCRIBES_PER_MINUTE", 2)
        _, secret = await _keyed_user("ws_throttle")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        for _ in range(2):
            await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
            assert (await communicator.receive_json_from())["type"] == "snapshot"
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        assert (await communicator.receive_json_from())["error"] == "throttled"
        await communicator.disconnect()

    async def test_api_stream_consumer_engine_failure(self, live_world):
        live_world["engine"].side_effect = RuntimeError("engine down")
        _, secret = await _keyed_user("ws_engine")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        assert (await communicator.receive_json_from())["error"] == "unavailable"
        await communicator.disconnect()

    async def test_api_stream_consumer_too_large(self, live_world, mocker):
        mocker.patch("api.stream.MAX_FRAME", 50)
        _, secret = await _keyed_user("ws_large")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        frame = await communicator.receive_json_from()
        assert frame["error"] == "too_large"
        assert "`headers`" in frame["detail"]
        await communicator.disconnect()

    async def test_api_stream_consumer_renews_and_heartbeats(self, live_world, mocker):
        mocker.patch("api.stream.RENEW_EVERY", 0)
        mocker.patch("api.stream.HEARTBEAT_EVERY", 0)
        _, secret = await _keyed_user("ws_renew")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        frames = [await communicator.receive_json_from() for _ in range(3)]
        assert {"type": "heartbeat"} in frames
        assert live_world["subscribe"].call_count >= 2
        await communicator.disconnect()

    @pytest.mark.parametrize(
        "change, code, error",
        [
            ("revoked", stream.CLOSE_UNAUTHENTICATED, "not_authenticated"),
            ("lapsed", stream.CLOSE_FORBIDDEN, "forbidden"),
        ],
    )
    async def test_api_stream_consumer_closes_when_the_right_to_it_ends(
        self, live_world, mocker, change, code, error
    ):
        mocker.patch("api.stream.RECHECK_EVERY", 0)
        user, secret = await _keyed_user(f"ws_{change}")
        communicator = await _connect(f"Api-Key {secret}")
        assert (await communicator.receive_json_from())["type"] == "ready"

        def end():
            if change == "revoked":
                ApiKey.objects.filter(profile__user=user).delete()
            else:
                Profile.objects.filter(user=user).update(permission=0)

        await sync_to_async(end)()
        await _closed_with(communicator, code, error)
        await communicator.disconnect()

    async def test_api_stream_consumer_keeps_a_connection_still_entitled(
        self, live_world, mocker
    ):
        mocker.patch("api.stream.RECHECK_EVERY", 0)
        checks = mocker.spy(stream, "entitlement")
        _, secret = await _keyed_user("ws_still")
        communicator = await _connect(f"Api-Key {secret}")
        assert (await communicator.receive_json_from())["type"] == "ready"
        assert await communicator.receive_nothing(timeout=0.3)
        assert checks.call_count >= 2
        await communicator.disconnect()

    async def test_api_stream_consumer_drops_a_page_the_renewal_refuses(
        self, live_world, mocker
    ):
        mocker.patch("api.stream.RENEW_EVERY", 0)
        _, secret = await _keyed_user("ws_lost")
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        await communicator.receive_json_from()
        live_world["subscribe"].return_value = False
        frame = await communicator.receive_json_from(timeout=2)
        assert frame["error"] == "live_set_full"
        await communicator.disconnect()

    async def test_api_stream_consumer_survives_a_failing_step(self, live_world, mocker):
        _, secret = await _keyed_user("ws_step")
        mocker.patch(
            "api.stream.changed_document", side_effect=RuntimeError("redis gone")
        )
        communicator = await _connect(f"Api-Key {secret}")
        await communicator.receive_json_from()
        await communicator.send_json_to({"action": "subscribe", "page": ADDRESS})
        assert (await communicator.receive_json_from())["type"] == "snapshot"
        await asyncio.sleep(0.05)
        await communicator.send_json_to({"action": "ping"})
        assert await communicator.receive_json_from() == {"type": "pong"}
        await communicator.disconnect()

    async def test_api_stream_consumer_ignores_messages_after_a_refusal(
        self, live_world
    ):
        consumer = stream.LiveConsumer()
        consumer.user = None
        assert await consumer.receive_json({"action": "ping"}) is None

    async def test_api_stream_consumer_encodes_decimals(self):
        assert await stream.LiveConsumer.encode_json({"v": Decimal("1")}) == '{"v":"1"}'


class TestWebsocketApplication:
    async def test_api_stream_application_routes_the_stream_path(self, mocker):
        calls = []

        async def site(scope, receive, send):
            calls.append(("site", scope["path"]))

        async def consumer(scope, receive, send):
            calls.append(("stream", scope["path"]))

        mocker.patch.object(stream.LiveConsumer, "as_asgi", return_value=consumer)
        application = stream.WebsocketApplication(site)
        assert application.site is site
        await application({"path": stream.STREAM_PATH}, None, None)
        await application({"path": "/widgets/historic/x/"}, None, None)
        assert calls == [("stream", stream.STREAM_PATH), ("site", "/widgets/historic/x/")]


# # ?lang= (D8)
async def _connect_app(header, query=""):
    headers = [(b"authorization", header.encode())] if header else []
    communicator = WebsocketCommunicator(
        stream.WebsocketApplication(None), f"{stream.STREAM_PATH}{query}", headers=headers
    )
    connected, _ = await communicator.connect()
    assert connected
    return communicator


class TestStreamLanguage:
    @pytest.mark.parametrize(
        "query,code",
        [(b"lang=hr", "hr"), (b"lang=pt_BR&x=1", "pt-br"), (b"lang=zu", "en"), (b"", "en")],
    )
    def test_api_stream_stream_language(self, query, code):
        assert stream.stream_language({"query_string": query}) == code

    def test_api_stream_stream_language_without_query_string(self):
        assert stream.stream_language({}) == "en"

    def test_api_stream_document_from_translates_the_programs(self):
        account = _account()
        account["asaitems"][0]["programs"] = [
            {"program": {"type": "Staked", "name": "Pact farm"}, "amount": 1}
        ]
        with translation.override("hr"):
            document = stream.document_from(account, {})
        program = document["asaitems"]["31566704"]["programs"][0]["program"]
        assert program == {"type": "U stakingu", "name": "Pact farma"}

    def test_api_stream_messages_follow_the_language(self, settings):
        with translation.override("hr"):
            with pytest.raises(ValidationError) as raised:
                stream.resolve(None, 0)
            assert stream._detail(raised.value) == "`page` je adresa ili hash skupine."
        with translation.override("de"):
            with pytest.raises(ValidationError) as raised:
                stream.checked_options({"limit": 0})
            assert stream._detail(raised.value) == "`limit` ist eine positive ganze Zahl."


@pytest.mark.django_db(transaction=True)
class TestLiveConsumerLanguage:
    async def test_api_stream_consumer_refusal_in_lang(self, live_world):
        communicator = await _connect_app("", "?lang=hr")
        frame = await _closed_with(
            communicator, stream.CLOSE_UNAUTHENTICATED, "not_authenticated"
        )
        assert frame["detail"].startswith("Pošalji `Authorization: Bearer <token>`")

    async def test_api_stream_consumer_later_frames_in_lang(self, live_world):
        _, secret = await _keyed_user("ws_lang")
        communicator = await _connect_app(f"Api-Key {secret}", "?lang=de")
        assert (await communicator.receive_json_from())["type"] == "ready"
        await communicator.send_json_to({"action": "dance"})
        frame = await communicator.receive_json_from()
        assert frame["detail"] == (
            "`action` ist einer dieser Werte: subscribe, unsubscribe, ping."
        )
        await communicator.disconnect()

    async def test_api_stream_consumer_without_lang_is_english(self, live_world):
        communicator = await _connect_app("")
        frame = await _closed_with(
            communicator, stream.CLOSE_UNAUTHENTICATED, "not_authenticated"
        )
        assert frame["detail"].startswith("Send `Authorization: Bearer <token>`")
