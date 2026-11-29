"""Testing module for :py:mod:`api.prices` module."""

import pytest
from django.contrib.auth.models import User
from django.urls import resolve
from rest_framework.test import APIClient

from api import prices
from api.client import BackendError
from api.prices import (
    FreePricesRateThrottle,
    PriceCandlesView,
    PriceChartRateThrottle,
    PriceChartView,
    PriceDailyView,
    PriceTierThrottle,
    candle_params,
)
from api.views import BundleNameView
from utils.constants.apiv2 import (
    PRICES_CLOSED_CACHE_SECONDS,
    PRICES_FREE_DAYS,
    PRICES_OPEN_CACHE_SECONDS,
)
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

GOBTC = 386192725
CANDLES = f"/api/v2/prices/{GOBTC}/candles/"
DAILY = f"/api/v2/prices/{GOBTC}/daily/"
CHART = f"/api/v2/prices/{GOBTC}/chart/"
AS_OF = 1_795_910_400


def page(**kwargs):
    """Return an engine page of candles."""
    return {
        "asset": {"id": GOBTC, "name": "goBTC", "unit": "goBTC", "decimals": 8},
        "quote": "usd",
        "interval": "1d",
        "as_of": AS_OF,
        "next": None,
        "candles": [{"t": AS_OF - 86400, "o": 1.0, "h": 2.0, "l": 0.5, "c": 1.5, "n": 3}],
        **kwargs,
    }


@pytest.fixture
def engine(mocker):
    """Return the mocked engine call."""
    return mocker.patch("api.prices.client.price_candles", return_value=page())


@pytest.fixture
def subscriber(db):
    """Return an API client signed in as a Professional subscriber."""
    user = User.objects.create(username="pricesuser")
    user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
    user.profile.save()
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestApiPricesUrls:
    """Testing class for the price routes in :py:mod:`api.urls`."""

    @pytest.mark.parametrize(
        "path,view,name",
        [
            (CANDLES, PriceCandlesView, "api_v2_prices_candles"),
            (DAILY, PriceDailyView, "api_v2_prices_daily"),
            (CHART, PriceChartView, "api_v2_prices_chart"),
            ("/api/v2/prices/0/daily/", PriceDailyView, "api_v2_prices_daily"),
        ],
    )
    def test_api_prices_urls_resolve_to_their_views(self, path, view, name):
        match = resolve(path)
        assert match.func.view_class is view
        assert match.url_name == name

    def test_api_prices_urls_prices_is_not_a_bundle_name(self):
        assert resolve("/api/v2/prices/").func.view_class is BundleNameView
        assert resolve(DAILY).func.view_class is not BundleNameView


class TestApiPricesCandleParams:
    """Testing class for :func:`api.prices.candle_params`."""

    def test_api_prices_candle_params_defaults(self):
        assert candle_params({}) == {
            "interval": "1d",
            "quote": "usd",
            "limit": 500,
            "fill": "false",
        }

    def test_api_prices_candle_params_all_given(self):
        assert candle_params(
            {
                "interval": "4h",
                "quote": "EUR",
                "limit": "1000",
                "fill": "1",
                "start": "1700000000",
                "end": " 1700086400",
            }
        ) == {
            "interval": "4h",
            "quote": "eur",
            "limit": 1000,
            "fill": "true",
            "start": 1700000000,
            "end": 1700086400,
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"interval": "3600"},
            {"interval": "2h"},
            {"quote": "btc"},
            {"limit": "0"},
            {"limit": "1001"},
            {"limit": "-5"},
            {"limit": "１０"},
            {"start": "1.5"},
            {"end": "abc"},
            {"fill": "yes"},
        ],
    )
    def test_api_prices_candle_params_refusals(self, params):
        with pytest.raises(prices.ValidationError):
            candle_params(params)


class TestApiPriceCandlesView:
    """Testing class for :class:`api.prices.PriceCandlesView`."""

    def test_api_prices_candles_needs_a_token(self, engine):
        assert APIClient().get(CANDLES).status_code == 401
        engine.assert_not_called()

    def test_api_prices_candles_returns_the_engine_page(self, subscriber, engine):
        response = subscriber.get(CANDLES, {"interval": "1h", "quote": "algo"})
        assert response.status_code == 200
        assert response.json() == page()
        engine.assert_called_once_with(
            GOBTC, {"interval": "1h", "quote": "algo", "limit": 500, "fill": "false"}
        )
        assert response["X-RateLimit-Limit"] == "120"
        assert response["X-RateLimit-Remaining"] == "119"
        assert "Access-Control-Allow-Origin" not in response

    def test_api_prices_candles_bad_parameter_is_400(self, subscriber, engine):
        response = subscriber.get(CANDLES, {"limit": "3000"})
        assert response.status_code == 400
        assert response.json() == {"detail": "limit must be from 1 to 1000."}
        engine.assert_not_called()

    def test_api_prices_candles_etag_and_304(self, subscriber, engine):
        first = subscriber.get(CANDLES)
        second = subscriber.get(CANDLES, HTTP_IF_NONE_MATCH=first["ETag"])
        assert second.status_code == 304
        assert second["ETag"] == first["ETag"]


class TestApiPricesEngineAnswers:
    """Testing class for :func:`api.prices.candles_response`, through the free view."""

    def test_api_prices_engine_404_passes_through_and_is_not_cached(self, mocker):
        engine = mocker.patch(
            "api.prices.client.price_candles",
            side_effect=[
                BackendError("404", status_code=404, detail="No market price history."),
                page(),
            ],
        )
        first = APIClient().get(DAILY)
        assert first.status_code == 404
        assert first.json() == {"detail": "No market price history."}
        assert APIClient().get(DAILY).status_code == 200
        assert engine.call_count == 2

    def test_api_prices_engine_400_passes_through(self, mocker):
        mocker.patch(
            "api.prices.client.price_candles",
            side_effect=BackendError("400", status_code=400, detail="Too many rows."),
        )
        response = APIClient().get(DAILY)
        assert response.status_code == 400
        assert response.json() == {"detail": "Too many rows."}

    @pytest.mark.parametrize(
        "error",
        [
            BackendError("could not reach the backend"),
            BackendError("500", status_code=500, detail="boom"),
            BackendError("403", status_code=403, detail="no scope"),
            BackendError("400", status_code=400, detail={"limit": ["bad"]}),
        ],
    )
    def test_api_prices_engine_failure_is_503(self, mocker, error):
        mocker.patch("api.prices.client.price_candles", side_effect=error)
        logger = mocker.patch("api.prices.logger")
        response = APIClient().get(DAILY)
        assert response.status_code == 503
        assert response.json() == {"detail": "Price service unavailable."}
        logger.error.assert_called_once()

    def test_api_prices_asset_id_past_the_largest_is_404(self, engine):
        response = APIClient().get(f"/api/v2/prices/{2**64}/daily/")
        assert response.status_code == 404
        engine.assert_not_called()

    def test_api_prices_open_range_is_cached_briefly(self, engine, mocker):
        cached = mocker.spy(prices.cache, "set")
        APIClient().get(DAILY)
        APIClient().get(DAILY, {"quote": "USD"})
        engine.assert_called_once()
        assert cached.call_args_list[-1].args[2] == PRICES_OPEN_CACHE_SECONDS
        APIClient().get(DAILY, {"quote": "eur"})
        assert engine.call_count == 2

    def test_api_prices_closed_range_is_cached_longer(self, subscriber, engine, mocker):
        cached = mocker.spy(prices.cache, "set")
        subscriber.get(CANDLES, {"end": str(AS_OF)})
        assert [
            call.args[2]
            for call in cached.call_args_list
            if call.args[0].startswith("prices:candles:")
        ] == [PRICES_CLOSED_CACHE_SECONDS]

    def test_api_prices_range_past_as_of_is_open(self, subscriber, engine, mocker):
        cached = mocker.spy(prices.cache, "set")
        subscriber.get(CANDLES, {"end": str(AS_OF + 1)})
        assert [
            call.args[2]
            for call in cached.call_args_list
            if call.args[0].startswith("prices:candles:")
        ] == [PRICES_OPEN_CACHE_SECONDS]


class TestApiPriceDailyView:
    """Testing class for :class:`api.prices.PriceDailyView`."""

    def test_api_prices_daily_needs_no_token_and_asks_for_30_days(self, engine):
        response = APIClient().get(DAILY, {"quote": "eur", "fill": "true"})
        assert response.status_code == 200
        engine.assert_called_once_with(
            GOBTC,
            {"interval": "1d", "quote": "eur", "limit": PRICES_FREE_DAYS, "fill": "true"},
        )
        assert response["Access-Control-Allow-Origin"] == "*"
        assert response["Content-Type"] == "application/json"

    def test_api_prices_daily_ignores_interval_and_range(self, engine):
        APIClient().get(DAILY, {"interval": "5m", "limit": "1000", "start": "1"})
        assert engine.call_args.args[1]["interval"] == "1d"
        assert engine.call_args.args[1]["limit"] == PRICES_FREE_DAYS
        assert "start" not in engine.call_args.args[1]

    def test_api_prices_daily_a_token_sent_is_not_looked_at(self, engine):
        response = APIClient().get(DAILY, HTTP_AUTHORIZATION="Bearer nonsense")
        assert response.status_code == 200

    def test_api_prices_daily_bad_quote_is_400(self, engine):
        response = APIClient().get(DAILY, {"quote": "btc"})
        assert response.status_code == 400
        assert response["Access-Control-Allow-Origin"] == "*"


class TestApiPriceChartView:
    """Testing class for :class:`api.prices.PriceChartView`."""

    @pytest.mark.parametrize(
        "query,interval,limit",
        [({}, "1h", 168), ({"range": "7d"}, "1h", 168), ({"range": "1y"}, "1d", 365)],
    )
    def test_api_prices_chart_ranges(self, engine, query, interval, limit):
        response = APIClient().get(CHART, {**query, "quote": "algo"})
        assert response.status_code == 200
        engine.assert_called_once_with(
            GOBTC,
            {"interval": interval, "quote": "algo", "limit": limit, "fill": "false"},
        )
        assert "Access-Control-Allow-Origin" not in response

    def test_api_prices_chart_unknown_range_is_400(self, engine):
        assert APIClient().get(CHART, {"range": "5y"}).status_code == 400
        engine.assert_not_called()

    def test_api_prices_chart_is_not_in_the_schema(self):
        from drf_spectacular.generators import SchemaGenerator

        paths = SchemaGenerator().get_schema(public=True)["paths"]
        assert "/api/v2/prices/{asset_id}/chart/" not in paths
        assert "/api/v2/prices/{asset_id}/candles/" in paths
        assert "/api/v2/prices/{asset_id}/daily/" in paths


class TestApiPricesThrottles:
    """Testing class for the price throttles."""

    def test_api_prices_keyless_rates_are_configured(self):
        assert FreePricesRateThrottle().rate == "60/min"
        assert PriceChartRateThrottle().rate == "60/min"

    def test_api_prices_keyless_throttles_count_apart(self, engine, mocker):
        mocker.patch.object(FreePricesRateThrottle, "get_rate", return_value="1/min")
        client = APIClient()
        assert client.get(DAILY).status_code == 200
        limited = client.get(DAILY)
        assert limited.status_code == 429
        assert "Retry-After" in limited
        assert limited["Access-Control-Allow-Origin"] == "*"
        # the chart and Vestige have their own counts
        assert client.get(CHART).status_code == 200
        assert (
            client.get("/api/vestige/assets/price", {"asset_ids": "0"}).status_code != 429
        )

    @pytest.mark.parametrize(
        "tier,rate",
        [
            ("Asastatser", "30"),
            ("Professional", "120"),
            ("Cluster", "1000"),
            (None, "30"),
        ],
    )
    def test_api_prices_tier_throttle_uses_the_band(self, db, engine, tier, rate):
        user = User.objects.create(username=f"tier{tier}")
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS[tier] if tier else 0
        user.profile.save()
        client = APIClient()
        client.force_authenticate(user=user)
        assert client.get(CANDLES)["X-RateLimit-Limit"] == rate

    def test_api_prices_tier_throttle_is_per_user(self, subscriber, engine, mocker):
        mocker.patch("api.prices.price_band_for", return_value={"rate": "1/min"})
        assert subscriber.get(CANDLES).status_code == 200
        assert subscriber.get(CANDLES).status_code == 429
        other = User.objects.create(username="otherpricesuser")
        client = APIClient()
        client.force_authenticate(user=other)
        assert client.get(CANDLES).status_code == 200

    def test_api_prices_tier_throttle_key(self, mocker):
        request = mocker.Mock()
        request.user.pk = 42
        assert PriceTierThrottle().get_cache_key(request, None) == "throttle_prices_42"
