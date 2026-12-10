"""Requests that used to answer 500, a wrong 304 or the wrong account.

Found 2026-12-10 with Schemathesis; see docs/logbook.md.
"""

import copy
import json
from pathlib import Path
from urllib.parse import quote

import pytest
from django.contrib.auth.models import User
from django.http import QueryDict
from django.urls import Resolver404, resolve
from django.utils.translation import gettext_lazy
from rest_framework.exceptions import ErrorDetail, ValidationError
from rest_framework.test import APIClient

from api.client import BackendError
from api.helpers import validate_limit
from api.renderers import YAMLRenderer
from api.views import BundleNameView, _etag_for

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ACCOUNT = f"/api/v2/{ADDRESS}/"
SAMPLE = json.loads(
    (Path(__file__).resolve().parents[2] / "utils/tests/sample_serialized_540A5.json")
    .read_text()
)


@pytest.fixture
def fetched(mocker):
    """Return the mocked engine call, answering with a captured payload."""
    mocker.patch("api.views.validate_address", side_effect=lambda value: value)
    mocker.patch("api.views.live.subscribe", return_value=False)
    return mocker.patch(
        "api.views.fetch_and_serialize_account",
        side_effect=lambda *args, **kwargs: copy.deepcopy(SAMPLE),
    )


@pytest.fixture
def client(db):
    """Return an API client signed in, reporting a crash as 500."""
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(user=User.objects.create(username="malformed"))
    return client


class TestApiFilteredLists:
    """Filters return lists, which can be cut and hashed."""

    @pytest.mark.parametrize(
        "path",
        [
            "asas/?provider=tinyman&limit=1",
            "asas/?program=x&limit=1",
            "asas/?type=staking&limit=1",
            "nftcollections/?type=no-floor&limit=1",
            "nftcollections/?market=x&limit=1",
        ],
    )
    def test_api_filter_with_limit(self, client, fetched, path):
        response = client.get(ACCOUNT + path)
        assert response.status_code == 200
        assert len(response.json()) <= 1

    def test_api_missing_collection_in_usd(self, client, fetched):
        response = client.get(ACCOUNT + "nftcollections/nope/?usd=true")
        assert response.status_code == 200
        assert response.json()["nfts"] == []

    @pytest.mark.parametrize(
        "path",
        [
            "?headers=true&usd=true",
            "asas/?headers=true",
            "asas/?type=staking",
            "nfts/?headers=true",
            "nftcollections/?headers=true",
            "nftcollections/?usd=true",
        ],
    )
    def test_api_etag_is_the_body(self, client, fetched, path):
        etags = {client.get(ACCOUNT + path)["ETag"] for _ in range(5)}
        assert len(etags) == 1

    def test_api_changed_body_is_never_304(self, client, fetched):
        path = ACCOUNT + "asas/?headers=true"
        etag = client.get(path)["ETag"]
        for amount in range(1, 30):
            payload = copy.deepcopy(SAMPLE)
            payload["asaitems"][0]["amount"] = -amount
            fetched.side_effect = [payload]
            assert client.get(path, headers={"if-none-match": etag}).status_code == 200

    def test_api_etag_refuses_an_iterator(self):
        assert _etag_for(item for item in [1]) == ""
        assert _etag_for({"name": gettext_lazy("Name")})


class TestApiLimit:
    @pytest.mark.parametrize(
        "raw", ["abc", "-1", "-400", "1.5", "null", "²", "٣", pytest.param("9" * 5000, id="huge")]
    )
    @pytest.mark.parametrize("path", ["", "asas/", "nfts/", "nftcollections/"])
    def test_api_limit_refused(self, client, fetched, path, raw):
        response = client.get(ACCOUNT + path, {"limit": raw})
        assert response.status_code == 400
        assert response.json() == {"detail": "limit must be a whole number."}

    def test_api_limit_0_returns_no_items(self, client, fetched):
        body = client.get(ACCOUNT, {"limit": "0"}).json()
        assert (body["asaitems"], body["nftcollections"]) == ([], [])

    @pytest.mark.parametrize(
        "query,expected",
        [("", None), ("limit=", None), ("limit=0", 0), ("limit=7", 7), ("limit=+7", 7)],
    )
    def test_api_validate_limit(self, query, expected):
        assert validate_limit(QueryDict(query)) == expected

    def test_api_validate_limit_raises(self):
        with pytest.raises(ValidationError):
            validate_limit({"limit": "x"})


class TestApiValueAmount:
    @pytest.mark.parametrize("raw", ["²", "٣", pytest.param("9" * 5000, id="huge"), "-1", ""])
    def test_api_value_amount_refused(self, client, mocker, raw):
        engine = mocker.patch(
            "api.value.client.asset_value", side_effect=BackendError("reached")
        )
        response = client.get("/api/v2/asas/31566704/value/", {"amount": raw})
        assert response.status_code == 400
        engine.assert_not_called()


class TestApiRawPost:
    @pytest.mark.parametrize(
        "body",
        [
            "[]",
            "null",
            "5",
            '"x"',
            '{"addresses": 1}',
            '{"addresses": true}',
            '{"addresses": ["a"]}',
            '{"addresses": {"a": 1}}',
            '{"addresses": "\\ud800"}',
        ],
    )
    def test_api_raw_post_json(self, client, body):
        response = client.post("/api/v2/", body, content_type="application/json")
        assert response.status_code == 400

    @pytest.mark.parametrize(
        "body", ["<a/>", "<a>1</a>", "<a><addresses>1</addresses></a>"]
    )
    def test_api_raw_post_xml(self, client, body):
        response = client.post("/api/v2/", body, content_type="application/xml")
        assert response.status_code == 400


class TestApiYaml:
    @pytest.mark.parametrize(
        "body", ["@", 'addresses: "', "a: *x", "- [", "!!python/object:x {}"]
    )
    def test_api_malformed_yaml_without_signing_in(self, db, body):
        response = APIClient(raise_request_exception=False).post(
            "/api/v2/token/", body, content_type="application/yaml"
        )
        assert response.status_code == 400
        assert response.json()["detail"].startswith("YAML parse error")

    def test_api_yaml_body_is_read(self, client, mocker):
        mocker.patch("api.views.validate_raw_addresses", return_value=ADDRESS)
        response = client.post(
            "/api/v2/", f"addresses: {ADDRESS}", content_type="application/yaml"
        )
        assert response.json() == {"bundle": ADDRESS}

    def test_api_yaml_errors(self, client, fetched):
        anonymous = APIClient(raise_request_exception=False)
        token = anonymous.post("/api/v2/token/?format=yaml", {}, format="json")
        assert token.status_code == 400
        assert b"- This field is required." in token.content
        assert anonymous.get(ACCOUNT + "?format=yaml").status_code == 401
        assert client.get(ACCOUNT + "?format=yaml&fiat=Q").status_code == 400
        assert client.get("/api/v2/foo/?format=yaml").status_code == 404

    def test_api_yaml_settings(self, client):
        assert client.get("/api/v2/settings/?format=yaml").status_code == 200

    def test_api_yaml_renders_text_as_text(self):
        rendered = YAMLRenderer().render(
            {"a": ErrorDetail("x", code="y"), "b": gettext_lazy("z")}
        )
        assert rendered == b"a: x\nb: z\n"


class TestApiAccountUrls:
    @pytest.mark.parametrize(
        "path",
        [
            f"junk/{ADDRESS}/",
            f"junk/{ADDRESS}/asas/",
            f"x/{'a' * 40}/",
            "x/name.algo/",
            "x.y.name.algo/",
        ],
    )
    def test_api_junk_before_an_account_is_not_found(self, path):
        with pytest.raises(Resolver404):
            resolve(f"/api/v2/{path}", "config.urls")

    @pytest.mark.parametrize("value", ["A" + ADDRESS, "a" * 41])
    def test_api_overlong_account_is_a_name(self, value):
        match = resolve(f"/api/v2/{value}/")
        assert match.func.view_class is BundleNameView


class TestApiAccountEngineFailure:
    """The engine's failure is 503, and its refusal is passed on."""

    @pytest.mark.parametrize("path", ["", "asas/", "nfts/1/", "entities/"])
    @pytest.mark.parametrize(
        "error,status",
        [
            (BackendError("could not reach the backend"), 503),
            (BackendError("500: x", status_code=500, detail="secret"), 503),
            (BackendError("401: x", status_code=401, detail="secret"), 503),
            (BackendError("404: <html>", status_code=404), 503),
            (BackendError("400: x", status_code=400, detail="refused"), 400),
            (BackendError("404: x", status_code=404, detail="refused"), 404),
        ],
    )
    def test_api_account_engine_failure(self, client, fetched, path, error, status):
        fetched.side_effect = error
        response = client.get(ACCOUNT + path)
        assert response.status_code == status
        expected = "Values are unavailable." if status == 503 else "refused"
        assert response.json() == {"detail": expected}


class TestApiOneCollection:
    """One NFT collection, for every kind of account."""

    @pytest.mark.parametrize("account", [ADDRESS, "a" * 40, "name.algo"])
    def test_api_one_collection_is_not_the_account(
        self, client, fetched, mocker, account
    ):
        mocker.patch("api.views.check_bundle_addresses", return_value=ADDRESS)
        mocker.patch("api.views.validate_bundle", side_effect=lambda value: value)
        mocker.patch("api.views.validate_nfd_name", return_value=ADDRESS)
        name = SAMPLE["nftcollections"][0]["name"]
        response = client.get(f"/api/v2/{account}/nftcollections/{quote(name)}/")
        assert response.status_code == 200
        assert response.json()["name"] == name
        assert "total" not in response.json()
