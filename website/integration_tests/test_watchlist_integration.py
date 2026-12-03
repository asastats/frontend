"""Integration tests of the watchlist (#21), through to the engine."""

import json

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

USDC = 31566704
#: No asset has this id on Mainnet.
MISSING_ASSET = 1


class WatchlistIntegrationTest(TestCase):
    """`/watchlist/search/`, `/watchlist/assets/` (add, priced list) and `/watchlist/remove/`."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create(username="watchlistintegration")
        self.client.force_login(self.user)

    def _add(self, asset_id):
        return self.client.post(
            "/watchlist/assets/",
            json.dumps({"asset_id": asset_id}),
            content_type="application/json",
        )

    def test_watchlist_integration_search_finds_usdc(self):
        response = self.client.get("/watchlist/search/", {"q": "USDC"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(USDC, [asset["id"] for asset in response.json()["assets"]])

    def test_watchlist_integration_add_looks_up_unit_and_name(self):
        response = self._add(USDC)
        self.assertEqual(response.status_code, 200)
        entry = response.json()["assets"][0]
        self.assertEqual(entry["id"], USDC)
        self.assertEqual(entry["unit"], "USDC")
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.watchlist[0]["id"], USDC)

    def test_watchlist_integration_add_missing_asset_is_404(self):
        self.assertEqual(self._add(MISSING_ASSET).status_code, 404)

    def test_watchlist_integration_priced_in_algo_and_usd(self):
        self._add(USDC)
        for quote in ("algo", "usd"):
            response = self.client.get("/watchlist/assets/", {"quote": quote})
            self.assertEqual(response.status_code, 200)
            asset = response.json()["assets"][0]
            self.assertEqual(asset["id"], USDC)
            self.assertGreater(asset["price"], 0)
        # one USDC is about one dollar
        self.assertAlmostEqual(asset["price"], 1.0, delta=0.1)

    def test_watchlist_integration_remove(self):
        self._add(USDC)
        response = self.client.post(
            "/watchlist/remove/",
            json.dumps({"asset_id": USDC}),
            content_type="application/json",
        )
        self.assertEqual(response.json()["assets"], [])
