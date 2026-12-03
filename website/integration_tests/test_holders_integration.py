"""Integration tests of top holders and stakers (#26, #28, #1464), through to the engine.

Nothing here queues a run: a run reads the indexer for minutes.
"""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from api.client import BackendError, asset_holders, queue_asset_holders
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

ASASTATS = 393537671
#: Cometa staking app with ASASTATS stakers (production check 2026-12-02).
COMETA_APP = 1200689207
STATES = ("ready", "running", "none")


class HoldersIntegrationTest(TestCase):
    """The engine's `internal/assets/<id>/holders/` and the website's JSON views."""

    def setUp(self):
        cache.clear()

    def _user(self, tier):
        user = User.objects.create(username=f"holders{tier.lower()}")
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS[tier]
        user.profile.save()
        return user

    def _check_ready(self, result):
        if result["state"] == "ready":
            for row in result["holders"]:
                self.assertIn("address", row)

    def test_holders_integration_engine_asset_state(self):
        result = asset_holders(ASASTATS)
        self.assertIn(result["state"], STATES)
        self._check_ready(result)

    def test_holders_integration_engine_app_state(self):
        result = asset_holders(COMETA_APP)
        self.assertIn(result["state"], STATES)
        self._check_ready(result)

    def test_holders_integration_engine_refuses_algo_run(self):
        with self.assertRaises(BackendError) as raised:
            queue_asset_holders(0)
        self.assertEqual(raised.exception.status_code, 400)

    def test_holders_integration_data_view_professional(self):
        self.client.force_login(self._user("Professional"))
        response = self.client.get(f"/holders/{ASASTATS}/data/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn(body["state"], STATES)
        self.assertEqual(body["runs_left"], 3)
        self.assertTrue(body["csrf"])

    def test_holders_integration_data_view_app_for_cluster(self):
        self.client.force_login(self._user("Cluster"))
        response = self.client.get(f"/holders/{COMETA_APP}/data/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(response.json()["state"], STATES)

    def test_holders_integration_data_view_refuses_lower_tier(self):
        self.client.force_login(self._user("Asastatser"))
        response = self.client.get(f"/holders/{ASASTATS}/data/")
        self.assertEqual(response.status_code, 403)

    def test_holders_integration_page_renders_for_an_app(self):
        response = self.client.get(f"/holders/{COMETA_APP}/")
        self.assertEqual(response.status_code, 200)
