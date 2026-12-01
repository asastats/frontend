"""Testing module for :py:mod:`api.value` (request #48)."""

import pytest
from django.contrib.auth.models import User
from django.urls import resolve
from rest_framework.test import APIClient

from api.client import BackendError
from api.value import AssetValueView, _algo_usd
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

VALUE = "/api/v2/asas/393537671/value/"
ENGINE = {
    "asset_id": 393537671,
    "amount": 100,
    "value_algo": 3.0,
    "proxy": False,
    "venues": [
        {"name": "Pact swap", "amount": 70, "value_algo": 2.0},
        {"name": "Tinyman swap", "amount": 30, "value_algo": 1.0},
    ],
}


@pytest.fixture
def engine(mocker):
    """Return the mocked engine call."""
    return mocker.patch("api.value.client.asset_value", return_value=dict(ENGINE))


def _client(db, tier):
    user = User.objects.create(username=f"valueuser{tier}")
    user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS[tier]
    user.profile.save()
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def subscriber(db):
    """Return an API client signed in as a Professional subscriber."""
    return _client(db, "Professional")


class TestApiValueUrls:
    def test_api_value_url_resolves_to_its_view(self):
        match = resolve(VALUE)
        assert match.func.view_class is AssetValueView
        assert match.url_name == "api_v2_asas_value"


class TestApiValueView:
    def test_api_value_needs_a_token(self, db, engine):
        assert APIClient().get(VALUE, {"amount": 100}).status_code in (401, 403)
        engine.assert_not_called()

    def test_api_value_tiers(self, db, engine, settings):
        # the v2 rule: refused only once API_TIER_ENFORCED is on
        settings.API_TIER_ENFORCED = True
        assert _client(db, "Intro").get(VALUE, {"amount": 1}).status_code == 403
        assert _client(db, "Asastatser").get(VALUE, {"amount": 1}).status_code == 200

    def test_api_value_in_algo(self, subscriber, engine):
        response = subscriber.get(VALUE, {"amount": 100})
        assert response.status_code == 200
        assert response.json() == {
            "asset_id": 393537671,
            "amount": 100,
            "currency": "algo",
            "value": 3.0,
            "proxy": False,
            "venues": [
                {"name": "Pact swap", "amount": 70, "value": 2.0},
                {"name": "Tinyman swap", "amount": 30, "value": 1.0},
            ],
        }
        engine.assert_called_once_with(393537671, 100)

    def test_api_value_in_usd(self, subscriber, engine, mocker):
        prices = mocker.patch(
            "api.value.client.prices_latest", return_value=[{"price": 0.25}]
        )
        body = subscriber.get(VALUE, {"amount": 100, "currency": "usd"}).json()
        prices.assert_called_once_with([0], "usd")
        assert body["currency"] == "usd" and body["value"] == 0.75
        assert [venue["value"] for venue in body["venues"]] == [0.5, 0.25]

    def test_api_value_without_an_algo_price_is_503(self, subscriber, engine, mocker):
        mocker.patch("api.value.client.prices_latest", return_value=[{"price": 0}])
        response = subscriber.get(VALUE, {"amount": 100, "currency": "usd"})
        assert response.status_code == 503

    def test_api_value_engine_answer_without_venues(self, subscriber, engine):
        engine.return_value = {**ENGINE, "venues": None, "proxy": True}
        body = subscriber.get(VALUE, {"amount": 100}).json()
        assert body["venues"] == [] and body["proxy"] is True

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"amount": "x"},
            {"amount": "0"},
            {"amount": "-1"},
            {"amount": str(2**64)},
            {"amount": "5", "currency": "eur"},
        ],
    )
    def test_api_value_bad_parameters_are_400(self, subscriber, engine, params):
        assert subscriber.get(VALUE, params).status_code == 400
        engine.assert_not_called()

    @pytest.mark.parametrize("code", [400, 404])
    def test_api_value_engine_refusals_pass_through(self, subscriber, engine, code):
        engine.side_effect = BackendError("no", status_code=code, detail="No asset 5.")
        response = subscriber.get(VALUE, {"amount": 5})
        assert response.status_code == code
        assert response.json() == {"detail": "No asset 5."}

    def test_api_value_engine_failure_is_503(self, subscriber, engine):
        engine.side_effect = BackendError("down", status_code=500)
        assert subscriber.get(VALUE, {"amount": 5}).status_code == 503

    def test_api_value_algo_usd_without_prices(self, mocker):
        mocker.patch("api.value.client.prices_latest", return_value=[])
        assert _algo_usd() is None
