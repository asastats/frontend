"""Integration tests of the circulating supply (#13), through to the engine."""

from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase

from api.client import BackendError, asset_supply

USDC = 31566704
USDC_TOTAL = 18446744073709551615
#: No asset has this id on Mainnet.
MISSING_ASSET = 1


class SupplyIntegrationTest(TestCase):
    """The engine's `internal/assets/<id>/supply/` and the keyless API over it."""

    def setUp(self):
        cache.clear()

    def test_supply_integration_engine_usdc_in_base_units(self):
        body = asset_supply(USDC)
        self.assertEqual(body["asset_id"], USDC)
        self.assertEqual(body["decimals"], 6)
        self.assertEqual(body["total"], USDC_TOTAL)
        self.assertIn(body["method"], ("arc62", "reserve"))
        self.assertGreater(body["circulating"], 0)
        self.assertLessEqual(body["circulating"], body["total"])

    def test_supply_integration_engine_refuses_algo(self):
        with self.assertRaises(BackendError) as raised:
            asset_supply(0)
        self.assertEqual(raised.exception.status_code, 404)

    def test_supply_integration_engine_missing_asset_is_404(self):
        with self.assertRaises(BackendError) as raised:
            asset_supply(MISSING_ASSET)
        self.assertEqual(raised.exception.status_code, 404)

    def test_supply_integration_api_in_whole_tokens(self):
        response = self.client.get(f"/api/v2/asas/{USDC}/supply/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], "18446744073709.551615")
        self.assertGreater(Decimal(body["circulating"]), 0)
        # USDC's total is 2**64 - 1 base units: its share rounds to 0.0
        share = 100 * Decimal(body["circulating"]) / Decimal(body["total"])
        self.assertAlmostEqual(body["circulating_share"], float(share), delta=0.005)
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")

    def test_supply_integration_api_missing_asset_is_404(self):
        response = self.client.get(f"/api/v2/asas/{MISSING_ASSET}/supply/")
        self.assertEqual(response.status_code, 404)
