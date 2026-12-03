"""Integration tests of application opt-ins (#27, #15), through to the engine."""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from api.client import BackendError, account_optins

ASASTATS_NFD_ADDRESS = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
APP_FIELDS = {"id", "provider", "name", "minimum", "deleted", "action", "why"}


class OptinsIntegrationTest(TestCase):
    """The engine's `internal/accounts/<address>/optins` and `/optins/<value>/<index>/`."""

    def setUp(self):
        cache.clear()

    def test_optins_integration_engine_totals_add_up(self):
        answer = account_optins(ASASTATS_NFD_ADDRESS)
        self.assertEqual(answer["address"], ASASTATS_NFD_ADDRESS)
        self.assertGreater(answer["round"], 0)
        for app in answer["apps"]:
            self.assertTrue(APP_FIELDS <= set(app))
        self.assertEqual(answer["minimum"], sum(app["minimum"] for app in answer["apps"]))
        self.assertEqual(
            answer["recoverable"],
            sum(app["minimum"] for app in answer["apps"] if app["action"]),
        )

    def test_optins_integration_engine_refuses_a_bad_address(self):
        with self.assertRaises(BackendError) as raised:
            account_optins("A" * 58)
        self.assertEqual(raised.exception.status_code, 400)

    def test_optins_integration_view_anonymous_gets_nothing(self):
        response = self.client.get(f"/optins/{ASASTATS_NFD_ADDRESS}/0/")
        self.assertEqual(response.json(), {"signed_in": False})

    def test_optins_integration_view_signed_in(self):
        self.client.force_login(User.objects.create(username="optinsintegration"))
        response = self.client.get(f"/optins/{ASASTATS_NFD_ADDRESS}/0/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["address"], ASASTATS_NFD_ADDRESS)
        self.assertEqual(body["count"], 1)
        for app in body["apps"]:
            self.assertEqual(set(app), APP_FIELDS)

    def test_optins_integration_view_index_past_the_end(self):
        self.client.force_login(User.objects.create(username="optinsindex"))
        response = self.client.get(f"/optins/{ASASTATS_NFD_ADDRESS}/1/")
        self.assertEqual(response.status_code, 404)
