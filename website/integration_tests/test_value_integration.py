"""Integration tests of the Maximum Value Engine value endpoint (#48), through to the engine."""

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from api.client import BackendError, asset_value
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

USDC = 31566704


class ValueIntegrationTest(TestCase):
    """The engine's `internal/assets/<id>/value/`, directly and through the API."""

    def test_value_integration_engine_values_usdc(self):
        body = asset_value(USDC, 1_000_000)
        self.assertEqual(body["asset_id"], USDC)
        self.assertEqual(body["amount"], 1_000_000)
        self.assertGreater(body["value_algo"], 0)
        self.assertTrue(body["venues"])

    def test_value_integration_engine_refuses_algo(self):
        with self.assertRaises(BackendError) as raised:
            asset_value(0, 5)
        self.assertEqual(raised.exception.status_code, 404)

    def test_value_integration_api_in_usd(self):
        user = User.objects.create(username="valueintegration")
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
        user.profile.save()
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.get(
            f"/api/v2/asas/{USDC}/value/", {"amount": 1_000_000, "currency": "usd"}
        )
        self.assertEqual(response.status_code, 200)
        # one USDC is worth about one dollar when sold
        self.assertAlmostEqual(response.json()["value"], 1.0, delta=0.1)
