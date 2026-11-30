"""Testing module for :py:mod:`api.staking` module."""

import pytest
from django.core.cache import cache
from django.urls import resolve
from rest_framework.test import APIClient

from api.client import BackendError
from api.staking import AssetStakingRateThrottle, AssetStakingView, public_staking
from utils.constants.apiv2 import STAKING_CACHE_SECONDS

STAKING = "/api/v2/asas/0/staking/"
OPTION = {
    "asset_id": 0,
    "provider": "Tinyman",
    "name": "Tinyman liquid staking (tALGO)",
    "kind": "liquid",
    "app_id": 2537022861,
    "url": "https://app.tinyman.org/liquid-stake/stake",
}
ENGINE = {"asset_id": 0, "options": [OPTION]}


@pytest.fixture
def engine(mocker):
    """Return the mocked engine call."""
    return mocker.patch("api.staking.client.asset_staking", return_value=ENGINE)


class TestApiStakingUrls:
    """Testing class for the staking route in :py:mod:`api.urls`."""

    def test_api_staking_url_resolves_to_its_view(self):
        match = resolve(STAKING)
        assert match.func.view_class is AssetStakingView
        assert match.url_name == "api_v2_asas_staking"


class TestApiStakingPublicStaking:
    """Testing class for :func:`api.staking.public_staking`."""

    def test_api_staking_public_staking_keeps_the_public_fields(self):
        assert public_staking(ENGINE) == {
            "asset_id": 0,
            "options": [{k: v for k, v in OPTION.items() if k != "asset_id"}],
        }

    def test_api_staking_public_staking_without_options(self):
        assert public_staking({"asset_id": 5}) == {"asset_id": 5, "options": []}


class TestApiStakingView:
    """Testing class for :class:`api.staking.AssetStakingView`."""

    def test_api_staking_needs_no_token_and_allows_any_origin(self, engine):
        response = APIClient().get(STAKING, HTTP_AUTHORIZATION="Bearer nonsense")
        assert response.status_code == 200
        assert response.json()["options"][0]["provider"] == "Tinyman"
        assert response["Access-Control-Allow-Origin"] == "*"
        assert response["Content-Type"] == "application/json"
        engine.assert_called_once_with(0)

    def test_api_staking_is_cached(self, engine, mocker):
        cache_set = mocker.spy(cache, "set")
        client = APIClient()
        client.get(STAKING)
        client.get(STAKING)
        engine.assert_called_once()
        # the throttle writes to the same cache
        stored = [
            call.args for call in cache_set.call_args_list if call.args[0] == "staking:0"
        ]
        assert len(stored) == 1
        assert stored[0][2] == STAKING_CACHE_SECONDS

    def test_api_staking_past_the_largest_is_404(self, engine):
        response = APIClient().get(f"/api/v2/asas/{2**64}/staking/")
        assert response.status_code == 404
        engine.assert_not_called()

    @pytest.mark.parametrize(
        "error",
        [
            BackendError("503", status_code=503, detail="not built yet"),
            BackendError("could not reach the backend"),
        ],
    )
    def test_api_staking_engine_failure_is_503_and_not_cached(self, mocker, error):
        engine = mocker.patch("api.staking.client.asset_staking", side_effect=error)
        client = APIClient()
        response = client.get(STAKING)
        assert response.status_code == 503
        assert response["Access-Control-Allow-Origin"] == "*"
        client.get(STAKING)
        assert engine.call_count == 2


class TestApiStakingThrottle:
    """Testing class for :class:`api.staking.AssetStakingRateThrottle`."""

    def test_api_staking_rate_is_configured(self):
        assert AssetStakingRateThrottle().rate == "60/min"

    def test_api_staking_throttle_counts_apart(self, engine, mocker):
        mocker.patch.object(AssetStakingRateThrottle, "get_rate", return_value="1/min")
        mocker.patch("api.supply.client.asset_supply", return_value={"total": 0})
        client = APIClient()
        assert client.get(STAKING).status_code == 200
        limited = client.get(STAKING)
        assert limited.status_code == 429
        assert limited["Access-Control-Allow-Origin"] == "*"
        assert client.get("/api/v2/asas/5/supply/").status_code != 429
