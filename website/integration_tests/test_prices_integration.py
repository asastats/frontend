"""Integration tests of the price history endpoints, through to the engine.

They need the backend's deployment token to carry the scope `prices:read`;
without it every request here answers 503.
"""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.client import price_candles
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

USDC = 31566704
CANDLE_KEYS = ["t", "o", "h", "l", "c", "n"]


class PricesIntegrationTest(TestCase):
    """Testing class for the price candles fetched from the engine."""

    def setUp(self):
        cache.clear()

    def check_page(self, body, interval, most):
        """Assert the shape every candles answer has."""
        self.assertEqual(body["asset"]["id"], USDC)
        self.assertEqual(body["interval"], interval)
        self.assertLessEqual(len(body["candles"]), most)
        self.assertTrue(body["candles"])
        times = [candle["t"] for candle in body["candles"]]
        self.assertEqual(times, sorted(times))
        for candle in body["candles"]:
            self.assertEqual(list(candle), CANDLE_KEYS)
            self.assertLessEqual(candle["l"], min(candle["o"], candle["c"]))
            self.assertGreaterEqual(candle["h"], max(candle["o"], candle["c"]))
            self.assertLessEqual(candle["t"], body["as_of"])

    def test_prices_integration_engine_candles(self):
        body = price_candles(USDC, {"interval": "1d", "quote": "usd", "limit": 5})
        self.check_page(body, "1d", 5)
        # USDC in USD stays near one dollar
        self.assertAlmostEqual(body["candles"][-1]["c"], 1.0, places=1)

    def test_prices_integration_daily_needs_no_token(self):
        response = APIClient().get(f"/api/v2/prices/{USDC}/daily/", {"quote": "algo"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")
        self.check_page(response.json(), "1d", 30)

    def test_prices_integration_chart_ranges(self):
        week = APIClient().get(f"/api/v2/prices/{USDC}/chart/", {"range": "7d"})
        year = APIClient().get(f"/api/v2/prices/{USDC}/chart/", {"range": "1y"})
        self.check_page(week.json(), "1h", 168)
        self.check_page(year.json(), "1d", 365)

    def test_prices_integration_candles_with_a_token(self):
        user = User.objects.create(username="pricesintegration")
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
        user.profile.save()
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.get(
            f"/api/v2/prices/{USDC}/candles/", {"interval": "4h", "limit": "10"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["X-RateLimit-Limit"], "120")
        self.check_page(response.json(), "4h", 10)

    def test_prices_integration_unpriced_asset_is_404(self):
        response = APIClient().get("/api/v2/prices/999999999999/daily/")
        self.assertEqual(response.status_code, 404)
        self.assertIn("No market price history", response.json()["detail"])
