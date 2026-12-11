"""Integration tests of the staking options per asset (#25), through to the engine.

The engine answers 503, and these skip, unless Huey built its index in the last two
hours. To build it by hand: docs/logbook.md (2026-12-11).
"""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from api.client import BackendError, asset_staking

ASASTATS = 393537671
OPTION_FIELDS = {"provider", "name", "kind", "app_id", "url"}


class StakingIntegrationTest(TestCase):
    """The engine's `internal/assets/<id>/staking/` and the keyless API over it."""

    def setUp(self):
        cache.clear()

    def _engine(self, asset_id):
        try:
            return asset_staking(asset_id)
        except BackendError as error:
            self.assertEqual(error.status_code, 503)
            self.skipTest("the engine's staking index is not built yet")

    def test_staking_integration_engine_asastats(self):
        body = self._engine(ASASTATS)
        self.assertEqual(body["asset_id"], ASASTATS)
        self.assertIsInstance(body["options"], list)
        for option in body["options"]:
            self.assertTrue(OPTION_FIELDS <= set(option))

    def test_staking_integration_engine_algo_is_asset_zero(self):
        body = self._engine(0)
        self.assertEqual(body["asset_id"], 0)

    def test_staking_integration_api_public_fields_only(self):
        self._engine(ASASTATS)
        response = self.client.get(f"/api/v2/asas/{ASASTATS}/staking/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")
        for option in response.json()["options"]:
            self.assertEqual(set(option), OPTION_FIELDS)

    def test_staking_integration_idle_farms_follow_the_index(self):
        body = self._engine(ASASTATS)
        self.client.force_login(User.objects.create(username="idlefarmsintegration"))
        response = self.client.get("/staking/idle/", {"lp": str(ASASTATS)})
        self.assertEqual(response.status_code, 200)
        expected = [ASASTATS] if body["options"] else []
        self.assertEqual(response.json()["farmable"], expected)
