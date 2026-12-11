"""No route of the website answers 500 to a malformed request, or with the engine down.

Network and Redis are stubbed: the engine, the node and every other service are down.
Why, and what it found: docs/logbook.md.
"""

import re
import socket
import sys

import pytest
import requests
from django.contrib.auth.models import User
from django.core.signals import got_request_exception
from django.db import transaction
from django.test import Client
from django.urls import URLPattern, get_resolver
from django.urls.resolvers import LocalePrefixPattern, RoutePattern
from django.utils import translation
from rest_framework.throttling import SimpleRateThrottle

from walletauth.models import LinkedAddress

hypothesis = pytest.importorskip("hypothesis")

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
CONVERTERS = {"int": "(?:0|31566704|99999999999999999999)", "str": "(?:x|0|a b)"}
#: Third-party sign-in pages that ask their provider first.
EXCLUDED = ("_login", "_callback")
#: The whole page is the engine's answer, so with the engine down it is the 500 page.
ENGINE_PAGES = {"address", "bundle", "custom_address1", "export_address", "export_bundle"}

QUERY = "?q=%00&limit=-1&page=x&index=-1&fiat=x&range=x&next=//x&address=%00"
WRONG = '"%s"' % ("x" * 600)
FIELDS = (
    "address addresses amount asset_id profile-0-address profile-0-id profile-0-user profile-TOTAL_FORMS profile-INITIAL_FORMS first_name chain code email endpoint group ids keys language "
    "login message name next nonce password platform query signature signedTransaction "
    "text token username"
).split()


def _json(value):
    return "{%s}" % ",".join(f'"{field}":{value}' for field in FIELDS)


BODIES = [
    ("application/json", "[]"),
    ("application/json", "null"),
    ("application/json", "{bad"),
    *(
        ("application/json", _json(value))
        for value in ("1", "[1]", '{"p256dh":1,"auth":[]}', '"\\u0000"', '"\\ud800"', WRONG)
    ),
    ("application/json", '{"endpoint":"x","keys":{"p256dh":%s,"auth":"x"}}' % WRONG),
    ("application/x-www-form-urlencoded", ""),
    *(
        (
            "application/x-www-form-urlencoded",
            "&".join(f"{field}={value}" for field in FIELDS),
        )
        for value in ("%00", "x" * 600)
    ),
]


def _regex(pattern):
    """Return the regular expression of one URL `pattern`, unanchored."""
    if isinstance(pattern, RoutePattern):
        parts = re.split(r"<(?:(\w+):)?\w+>", pattern._route)
        return re.escape(parts[0]) + "".join(
            CONVERTERS.get(kind or "str", "x") + re.escape(text)
            for kind, text in zip(parts[1::2], parts[2::2], strict=True)
        )
    if isinstance(pattern, LocalePrefixPattern):
        return ""
    unnamed = re.sub(r"\(\?P<\w+>", "(?:", pattern._regex)
    return unnamed.removeprefix("^").removesuffix("$")


def _routes(patterns=None, prefix=""):
    """Yield (name, regular expression of the path) for every route."""
    for entry in get_resolver().url_patterns if patterns is None else patterns:
        path = prefix + _regex(entry.pattern)
        if isinstance(entry, URLPattern):
            yield entry.name or entry.lookup_str, path
        else:
            yield from _routes(entry.url_patterns, path)


ROUTES = [route for route in _routes() if not str(route[0]).endswith(EXCLUDED)]


def _paths(regex):
    """Return a few paths `regex` matches, the same ones on every run."""
    found = set()

    @hypothesis.settings(
        max_examples=10,
        database=None,
        deadline=None,
        derandomize=True,
        phases=[hypothesis.Phase.generate],
        suppress_health_check=list(hypothesis.HealthCheck),
    )
    @hypothesis.given(hypothesis.strategies.from_regex(f"(?:{regex})", fullmatch=True))
    def collect(path):
        found.add(path)

    collect()
    paths = sorted(found, key=lambda path: (len(path), path))[:2]
    real = [re.sub(r"\w{58}", ADDRESS, re.sub(r"\w{40}(?!\w)", "a" * 40, p)) for p in paths]
    return sorted({*paths, *real})


def _redis(command, *args, **kwargs):
    """Answer as a Redis that knows every bundle, as one address, and nothing else."""
    if command == "GET" and re.fullmatch(r"[0-9A-Za-z]{40}", str(args[0])):
        return ADDRESS.encode()
    if command == "MGET":
        return [None] * len(args)
    return [] if command in ("LRANGE", "ZRANGE", "SMEMBERS") else None


@pytest.fixture
def reader(db, mocker):
    """Return a client signed in at the highest tier, every service down."""
    down = ConnectionRefusedError(111, "down")
    mocker.patch.object(socket.socket, "connect", side_effect=down)
    mocker.patch.object(socket, "getaddrinfo", side_effect=socket.gaierror("down"))
    mocker.patch.object(
        requests.Session, "request", side_effect=requests.ConnectionError("down")
    )
    mocker.patch("time.sleep")
    mocker.patch("redis.Redis.execute_command", side_effect=_redis)
    mocker.patch.object(SimpleRateThrottle, "allow_request", return_value=True)
    user = User.objects.create(username="malformed", email="malformed@example.com")
    user.profile.permission = 10**13
    user.profile.address = ADDRESS
    user.profile.save()
    # Linked, not authorized: an authorized profile page 500s by design with the node down.
    LinkedAddress.objects.create(
        profile=user.profile,
        address=ADDRESS,
        canonical_address=ADDRESS,
        chain="algorand",
        auth_method="algorand_wallet",
    )
    client = Client(raise_request_exception=False)
    client.force_login(user)
    session = dict(client.cookies)

    def send(method, path, **kwargs):
        client.cookies.update(session)  # some route signs out
        point = transaction.savepoint()
        try:
            return getattr(client, method)(path, **kwargs)
        finally:
            transaction.set_rollback(False)
            transaction.savepoint_rollback(point)

    # a route that changes the language must not change it for the next test
    with translation.override(translation.get_language()):
        yield send


@pytest.mark.parametrize("name,regex", ROUTES, ids=[str(name) for name, _ in ROUTES])
def test_malformed_requests_never_crash(reader, name, regex):
    crashes, raised = {}, []

    def record(sender, **kwargs):
        raised.append(repr(sys.exc_info()[1])[:150])

    got_request_exception.connect(record)
    allowed = "BackendError" if name in ENGINE_PAGES else None
    for path in _paths(regex):
        url = "/" + path.replace(" ", "%20").replace("?", "%3F")
        requests_made = [("get", url + QUERY, {})] + [
            ("post", url, {"data": body, "content_type": kind}) for kind, body in BODIES
        ]
        for method, target, kwargs in requests_made:
            raised.clear()
            status = reader(method, target, **kwargs).status_code
            # 502 and 503 are the routes' own word for a service that is down
            if status >= 500 and status not in (502, 503):
                if allowed and raised and raised[-1].startswith(allowed):
                    continue
                what = f"{method} {target} {kwargs.get('data', '')[:60]}"
                crashes.setdefault(raised[-1] if raised else str(status), what)
    got_request_exception.disconnect(record)
    assert not crashes


@pytest.mark.parametrize("address", ["A" * 59, "x", "a\x00"])
def test_malformed_profile_address_is_an_error_on_the_form(reader, address):
    prefix = "profile"
    data = {
        f"{prefix}-TOTAL_FORMS": "1",
        f"{prefix}-INITIAL_FORMS": "1",
        f"{prefix}-0-id": str(User.objects.get().profile.pk),
        f"{prefix}-0-user": str(User.objects.get().pk),
        f"{prefix}-0-address": address,
    }
    assert reader("post", "/profile/", data=data).status_code == 200


def test_malformed_bundle_is_an_error_on_the_form(reader):
    response = reader("post", "/profile/add-bundle", data={"name": "x"})
    assert response.status_code == 200
    assert response.context["form"].errors["addresses"]


def test_signing_in_works_with_the_node_down(reader):
    user = User.objects.get()
    user.set_password("password01")
    user.save()
    user.profile.authorized = "authorized"
    user.profile.save()
    client = Client(raise_request_exception=False)
    assert client.login(username="malformed", password="password01")


@pytest.mark.parametrize("path", ["/nosuch.algo", "/nosuch.algo/nfd"])
def test_a_name_page_with_the_node_down_goes_to_the_index(reader, path):
    response = reader("get", path)
    assert (response.status_code, response.url) == (302, "/")


def test_malformed_requests_reach_every_route():
    """A resolver walk that broke would pass the test above by testing nothing."""
    names = {name for name, _ in ROUTES}
    assert len(ROUTES) > 150
    assert {"wallet_login_nonce", "alerts_subscribe", "profile", "pnl_rows"} <= names
