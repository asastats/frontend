"""The real engine, and the websockets in front of it, refuse strangers.

Nothing here processes, deletes or changes anything on the engine: requests that could
are sent without a valid key only. Why: docs/logbook.md.
"""

import json
from http.client import HTTPConnection
from unittest import mock
from urllib.parse import urlsplit

import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client

from api import stream
from api.client import BackendError, engine_request, export_status
from config.asgi import application
from core.models import ApiKey, BundleName
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from utils.helpers import create_bundle

from .conftest import BACKEND_URL, TEST_ADDRESS

#: Bundle hash nothing was ever processed for.
UNKNOWN = "0123456789ABCDEF0123456789ABCDEF01234567"
#: Every address is valid, and six of them are more than anybody may view.
SIX = " ".join(
    (
        TEST_ADDRESS,
        "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4",
        "STATSEJBVP7OTEF6R3XKSXEXGFXC62USSJQ6BQKILMHLX4GBDB2C5SNVBM",
        "OGRUNXPSMO7Z7EGOGONA7BVEIN7YIJZZB372GZGJIAPB363C6KB42CEN2M",
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HFKQ",
        "Y76M3MSY6DKBRHBL7C3NNDXGS5IIMQVQVUAB6MP4XEMMGVF2QWNPL226CA",
    )
)
PRIVATE_ROUTES = (
    ("GET", "historic/{}/events/"),
    ("POST", "historic/{}/process/"),
    ("POST", "historic/{}/evaluate/"),
    ("POST", "historic/{}/timestamp/"),
    ("DELETE", "historic/{}/"),
    ("GET", "pnl/{}/events/"),
    ("GET", "pnl/{}/state/"),
    ("POST", "pnl/{}/process/"),
    ("POST", "pnl/{}/evaluate/"),
    ("POST", "pnl/{}/asset/"),
    ("DELETE", "pnl/{}/"),
    ("GET", "exports/{}/status/"),
    ("GET", "exports/{}/download/"),
    ("POST", "exports/{}/cancel/"),
    ("DELETE", "exports/{}/"),
)


def engine(method, path, headers=None):
    """Return the engine's status for `path`, sent as written: no dots tidied."""
    connection = HTTPConnection(urlsplit(BACKEND_URL).netloc, timeout=30)
    try:
        connection.request(method, f"/api/v2/{path}", headers=headers or {})
        return connection.getresponse().status
    finally:
        connection.close()


@pytest.fixture(autouse=True)
def clear(db, settings):
    cache.clear()
    settings.CHANNEL_LAYERS = {
        "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
    }


def test_private_data_integration_talks_to_the_local_engine():
    assert urlsplit(settings.ASASTATS_API_URL).hostname in ("127.0.0.1", "localhost")


# # the engine
class TestEngineRefuses:
    """The engine itself, whatever the website in front of it does."""

    @pytest.mark.parametrize("key", [None, "Bearer wrong", "Bearer ", "Basic Og=="])
    @pytest.mark.parametrize("method,path", PRIVATE_ROUTES)
    def test_private_data_integration_without_a_key(self, method, path, key):
        headers = {"Authorization": key} if key else {}
        assert engine(method, path.format(UNKNOWN), headers) in (401, 403)

    @pytest.mark.parametrize("value", ["x", "%2E%2E", "..", "a%2Fb", UNKNOWN + "0"])
    @pytest.mark.parametrize(
        "path", ["historic/{}/events/", "pnl/{}/events/", "exports/{}/status/"]
    )
    def test_private_data_integration_a_value_that_is_no_account(self, path, value):
        key = {"Authorization": f"Bearer {settings.ASASTATS_API_KEY}"}
        assert engine("GET", path.format(value), key) == 404

    def test_private_data_integration_the_websites_key_is_let_in(self):
        """Without this the refusals above could be an engine refusing everybody."""
        assert export_status(UNKNOWN) == {}
        response = engine_request(
            "pnl:events", "GET", f"/api/v2/pnl/{UNKNOWN}/events/", ["pnl:events"]
        )
        assert response.status_code == 200


# # the website's pages
def reader(username, tier=None):
    """Return a client signed in as a new reader of `tier`."""
    user = User.objects.create(username=username)
    client = Client()
    # before the tier: signing in an authorized reader looks their tier up on chain
    client.force_login(user)
    if tier:
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS[tier]
        user.profile.address = TEST_ADDRESS
        user.profile.authorized = "H5G2PTZSXGRSWLMEAWE24DGJTIBSTHND3ANAVGEVROWOVBMCXULQ"
        user.profile.save()
    client.profile = user.profile
    return client


class TestPrivateBundle:
    """A bundle of six addresses, saved by its owner."""

    PAGES = ("/widgets/historic/{}", "/widgets/pnl/{}", "/export/{}/")

    @pytest.fixture
    def bundle(self):
        self.owner = reader("owner", "Cluster")
        bundle = create_bundle(SIX)
        self.saved = BundleName.objects.create(
            profile=self.owner.profile, name="six", addresses=SIX, bundle=bundle
        )
        return bundle

    @pytest.mark.parametrize("page", PAGES)
    def test_private_data_integration_bundle_is_its_owners(self, bundle, page):
        path = page.format(bundle)
        assert self.owner.get(path).status_code == 200
        for stranger in (Client(), reader("stranger", "Cluster")):
            response = stranger.get(path)
            assert response.status_code == 302
            assert bundle not in response["Location"].partition("?")[0]

        self.saved.public = True
        self.saved.save()
        assert reader("anyone", "Cluster").get(path).status_code == 200

    def test_private_data_integration_export_is_its_owners(self, bundle):
        path = f"/export/download/?report=a_b_{bundle}"
        with mock.patch("core.views.download_export", return_value=b"x") as download:
            assert reader("stranger", "Cluster").get(path).status_code == 302
            download.assert_not_called()
            assert self.owner.get(path).content == b"x"

    def test_private_data_integration_an_export_not_made_yet(self):
        path = f"/export/download/?report=a_b_{TEST_ADDRESS}"
        assert Client().get(path)["Location"].startswith("/accounts/login/")
        # the file if this engine has one
        response = reader("anyone", "Cluster").get(path)
        assert response.status_code == 200 or response["Location"] == "/"

    @pytest.mark.parametrize(
        "value", ["../capabilities/?z=", "..%2Fcapabilities", "x" * 41, ""]
    )
    def test_private_data_integration_export_of_another_address(self, value):
        with mock.patch("api.client.requests.request") as request:
            response = Client().get("/export/download/", {"report": f"a_b_{value}"})
        assert response.status_code == 302
        assert not [
            call for call in request.call_args_list if "/exports/" in call.args[1]
        ]

    @pytest.mark.parametrize("value", ["..", "%2E%2E", "a/../b"])
    def test_private_data_integration_client_refuses_to_climb(self, value):
        with pytest.raises(BackendError):
            export_status(value)


# # the historic websocket
def session(client):
    return client.cookies[settings.SESSION_COOKIE_NAME].value


def historic(bundle, client=None, origin="http://localhost"):
    headers = [(b"origin", origin.encode()), (b"host", b"localhost")]
    if client:
        cookie = f"{settings.SESSION_COOKIE_NAME}={session(client)}"
        headers.append((b"cookie", cookie.encode()))
    return WebsocketCommunicator(
        application, f"/widgets/historic/{bundle}/", headers=headers
    )


async def refused(communicator):
    connected, _ = await communicator.connect(timeout=60)
    await communicator.disconnect()
    return not connected


@pytest.mark.django_db(transaction=True)
class TestHistoricSocket:
    """The whole ASGI application, with the engine's answers."""

    async def test_private_data_integration_socket_signed_out(self):
        bundle = await sync_to_async(create_bundle)(TEST_ADDRESS)
        assert await refused(historic(bundle))

    @pytest.mark.parametrize("tier", [None, "Intro"])
    async def test_private_data_integration_socket_lower_tier(self, tier):
        bundle = await sync_to_async(create_bundle)(TEST_ADDRESS)
        client = await sync_to_async(reader)("lower", tier)
        assert await refused(historic(bundle, client))

    async def test_private_data_integration_socket_of_a_private_bundle(self):
        bundle = await sync_to_async(create_bundle)(SIX)
        owner = await sync_to_async(reader)("owner", "Cluster")
        stranger = await sync_to_async(reader)("stranger", "Cluster")
        await BundleName.objects.acreate(
            profile=owner.profile, name="six", addresses=SIX, bundle=bundle
        )
        assert await refused(historic(bundle, stranger))
        assert not await refused(historic(bundle, owner))

    async def test_private_data_integration_socket_from_another_site(self):
        bundle = await sync_to_async(create_bundle)(TEST_ADDRESS)
        client = await sync_to_async(reader)("asastatser", "Asastatser")
        assert await refused(historic(bundle, client, "https://example.com"))
        assert not await refused(historic(bundle, client))

    async def test_private_data_integration_socket_of_an_unknown_bundle(self):
        client = await sync_to_async(reader)("asastatser", "Asastatser")
        assert await refused(historic(UNKNOWN, client))

    async def test_private_data_integration_socket_answers_its_reader(self):
        bundle = await sync_to_async(create_bundle)(TEST_ADDRESS)
        client = await sync_to_async(reader)("asastatser", "Asastatser")
        communicator = historic(bundle, client)
        connected, _ = await communicator.connect(timeout=60)
        assert connected

        # processed on this engine or not, the last answer is one of the two
        types = set()
        while not types & {"show_update", "update_charts"}:
            frame = await communicator.receive_from(timeout=60)
            if frame.startswith("{"):
                types.add(json.loads(frame)["type"])
        await communicator.disconnect()


# # the API's websocket
def live(secret=None, cookie=None):
    headers = [(b"host", b"localhost")]
    if secret:
        headers.append((b"authorization", secret.encode()))
    if cookie:
        headers.append((b"cookie", cookie.encode()))
    return WebsocketCommunicator(application, stream.STREAM_PATH, headers=headers)


def keyed(tier):
    """Return a server key whose owner has come to hold `tier`."""
    profile = reader("keyed", "Cluster").profile
    _, secret = ApiKey.issue(profile, "integration")
    profile.permission = SUBSCRIPTION_TIER_PERMISSIONS[tier]
    profile.save()
    return f"Api-Key {secret}"


@pytest.mark.django_db(transaction=True)
class TestLiveSocket:
    """`/api/v2/live/`, with a key and an account valued by the engine."""

    @pytest.fixture(autouse=True)
    def live_pass(self, settings):
        settings.API_LIVE_ENABLED = True

    async def closed(self, communicator):
        connected, _ = await communicator.connect(timeout=10)
        assert connected
        assert (await communicator.receive_json_from(timeout=10))["type"] == "error"
        return (await communicator.receive_output(timeout=10))["code"]

    @pytest.mark.parametrize("secret", [None, "Api-Key asak_nope", "Bearer nope"])
    async def test_private_data_integration_live_without_a_key(self, secret):
        assert await self.closed(live(secret)) == stream.CLOSE_UNAUTHENTICATED

    async def test_private_data_integration_live_a_browsers_session_is_not_a_key(self):
        client = await sync_to_async(reader)("browser", "Cluster")
        cookie = f"{settings.SESSION_COOKIE_NAME}={session(client)}"
        assert await self.closed(live(cookie=cookie)) == stream.CLOSE_UNAUTHENTICATED

    async def test_private_data_integration_live_lower_tier(self):
        secret = await sync_to_async(keyed)("Asastatser")
        assert await self.closed(live(secret)) == stream.CLOSE_FORBIDDEN

    async def test_private_data_integration_live_account_from_the_engine(self):
        secret = await sync_to_async(keyed)("Professional")
        communicator = live(secret)
        connected, _ = await communicator.connect(timeout=10)
        assert connected
        assert (await communicator.receive_json_from(timeout=10))["type"] == "ready"

        await communicator.send_json_to({"action": "subscribe", "page": "nothing"})
        answer = await communicator.receive_json_from(timeout=10)
        assert answer["error"] == "bad_request"

        await communicator.send_json_to(
            {"action": "subscribe", "page": TEST_ADDRESS, "limit": 2}
        )
        frame = await communicator.receive_json_from(timeout=120)
        assert frame["type"] == "snapshot", frame
        assert frame["data"]["account_info"]["addresses"] == [TEST_ADDRESS]
        await communicator.disconnect()
