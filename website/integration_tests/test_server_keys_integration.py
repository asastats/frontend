"""Integration tests of server API keys (#60): a key's request reaches the engine."""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.data import API_EXAMPLE_ADDRESS1
from core.models import ApiKey
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS


class ServerKeysIntegrationTest(TestCase):
    """`Authorization: Api-Key <key>` on the account endpoint."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create(username="serverkeysintegration")
        self.profile = self.user.profile
        self.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
        self.profile.save()
        self.key, secret = ApiKey.issue(self.profile, "integration")
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Api-Key {secret}")

    def _account(self):
        return self.client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/")

    def test_server_keys_integration_account_through_the_engine(self):
        response = self._account()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["account_info"]["addresses"], [API_EXAMPLE_ADDRESS1]
        )
        self.key.refresh_from_db()
        self.assertIsNotNone(self.key.last_used)

    def test_server_keys_integration_lower_tier_is_403(self):
        self.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        self.profile.save()
        self.assertEqual(self._account().status_code, 403)

    def test_server_keys_integration_revoked_is_401(self):
        self.profile.api_tokens_valid_from = timezone.now()
        self.profile.save()
        self.assertEqual(self._account().status_code, 401)

    def test_server_keys_integration_unknown_key_is_401(self):
        self.key.delete()
        self.assertEqual(self._account().status_code, 401)
