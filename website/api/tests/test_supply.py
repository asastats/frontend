"""Testing module for :py:mod:`api.supply` module."""

import pytest
from django.core.cache import cache
from django.urls import resolve
from rest_framework.test import APIClient

from api.client import BackendError
from api.supply import AssetSupplyRateThrottle, AssetSupplyView, public_supply
from utils.constants.apiv2 import SUPPLY_CACHE_SECONDS

GOBTC = 386192725
SUPPLY = f"/api/v2/asas/{GOBTC}/supply/"
ENGINE = {
    "asset_id": GOBTC,
    "decimals": 8,
    "total": 2_100_000_000_000_000,
    "circulating": 10_550_000_000,
    "reserve": 2_099_989_450_000_000,
    "burned": 0,
    "method": "reserve",
}


@pytest.fixture
def engine(mocker):
    """Return the mocked engine call."""
    return mocker.patch("api.supply.client.asset_supply", return_value=ENGINE)


class TestApiSupplyUrls:
    """Testing class for the supply route in :py:mod:`api.urls`."""

    def test_api_supply_url_resolves_to_its_view(self):
        match = resolve(SUPPLY)
        assert match.func.view_class is AssetSupplyView
        assert match.url_name == "api_v2_asas_supply"


class TestApiSupplyPublicSupply:
    """Testing class for :func:`api.supply.public_supply`."""

    def test_api_supply_public_supply_in_whole_tokens(self):
        assert public_supply(ENGINE) == {
            "asset_id": GOBTC,
            "decimals": 8,
            "total": "21000000.00000000",
            "circulating": "105.50000000",
            "circulating_share": 0.0,
            "method": "reserve",
            "reserve": "20999894.50000000",
            "burned": "0.00000000",
        }

    def test_api_supply_public_supply_arc62_has_no_breakdown(self):
        returned = public_supply(
            {
                "asset_id": 5,
                "decimals": 0,
                "total": 1000,
                "circulating": 412,
                "reserve": None,
                "burned": None,
                "method": "arc62",
            }
        )
        assert returned["total"] == "1000"
        assert returned["circulating"] == "412"
        assert returned["circulating_share"] == 41.2
        assert returned["reserve"] is None
        assert returned["burned"] is None

    def test_api_supply_public_supply_zero_total(self):
        returned = public_supply({"decimals": 0, "total": 0, "circulating": 0})
        assert returned["circulating_share"] == 0.0


class TestApiSupplyView:
    """Testing class for :class:`api.supply.AssetSupplyView`."""

    def test_api_supply_needs_no_token_and_allows_any_origin(self, engine):
        response = APIClient().get(SUPPLY, HTTP_AUTHORIZATION="Bearer nonsense")
        assert response.status_code == 200
        assert response.json()["circulating"] == "105.50000000"
        assert response["Access-Control-Allow-Origin"] == "*"
        assert response["Content-Type"] == "application/json"
        engine.assert_called_once_with(GOBTC)

    def test_api_supply_is_cached_for_an_hour(self, engine, mocker):
        cache_set = mocker.spy(cache, "set")
        client = APIClient()
        client.get(SUPPLY)
        client.get(SUPPLY)
        engine.assert_called_once()
        # the throttle writes to the same cache
        stored = [
            call.args
            for call in cache_set.call_args_list
            if call.args[0] == f"supply:{GOBTC}"
        ]
        assert len(stored) == 1
        assert stored[0][2] == SUPPLY_CACHE_SECONDS

    @pytest.mark.parametrize("asset_id", [0, 2**64])
    def test_api_supply_algo_and_past_the_largest_are_404(self, engine, asset_id):
        response = APIClient().get(f"/api/v2/asas/{asset_id}/supply/")
        assert response.status_code == 404
        engine.assert_not_called()

    def test_api_supply_engine_404_passes_through_and_is_not_cached(self, mocker):
        engine = mocker.patch(
            "api.supply.client.asset_supply",
            side_effect=BackendError("404", status_code=404, detail="No asset."),
        )
        client = APIClient()
        assert client.get(SUPPLY).status_code == 404
        assert client.get(SUPPLY).status_code == 404
        assert engine.call_count == 2

    @pytest.mark.parametrize(
        "error",
        [
            BackendError("503", status_code=503, detail="unavailable"),
            BackendError("could not reach the backend"),
        ],
    )
    def test_api_supply_engine_failure_is_503(self, mocker, error):
        mocker.patch("api.supply.client.asset_supply", side_effect=error)
        response = APIClient().get(SUPPLY)
        assert response.status_code == 503
        assert response["Access-Control-Allow-Origin"] == "*"


class TestApiSupplyThrottle:
    """Testing class for :class:`api.supply.AssetSupplyRateThrottle`."""

    def test_api_supply_rate_is_configured(self):
        assert AssetSupplyRateThrottle().rate == "60/min"

    def test_api_supply_throttle_counts_apart(self, engine, mocker):
        mocker.patch.object(AssetSupplyRateThrottle, "get_rate", return_value="1/min")
        client = APIClient()
        assert client.get(SUPPLY).status_code == 200
        limited = client.get(SUPPLY)
        assert limited.status_code == 429
        assert limited["Access-Control-Allow-Origin"] == "*"
        assert client.get(f"/api/v2/prices/{GOBTC}/chart/").status_code != 429
