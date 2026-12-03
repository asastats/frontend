"""Integration tests of consensus participation (#32), through to the engine."""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from api.client import BackendError, account_consensus

ASASTATS_NFD_ADDRESS = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
EXAMPLE_ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ROW_FIELDS = {"address", "online", "eligible", "stake", "stake_share", "round"}


class ConsensusIntegrationTest(TestCase):
    """The engine's `internal/consensus/` and the website's `/consensus/<value>/`."""

    def setUp(self):
        cache.clear()

    def test_consensus_integration_engine_rows_in_order(self):
        accounts = account_consensus([EXAMPLE_ADDRESS, ASASTATS_NFD_ADDRESS])["accounts"]
        self.assertEqual(
            [row["address"] for row in accounts], [EXAMPLE_ADDRESS, ASASTATS_NFD_ADDRESS]
        )
        for row in accounts:
            self.assertTrue(ROW_FIELDS <= set(row))
            if not row["online"]:
                self.assertEqual(row["stake"], 0)
                self.assertIsNone(row["stake_share"])

    def test_consensus_integration_engine_refuses_a_bad_address(self):
        with self.assertRaises(BackendError) as raised:
            account_consensus(["NOTANADDRESS"])
        self.assertEqual(raised.exception.status_code, 400)

    def test_consensus_integration_engine_refuses_51_addresses(self):
        with self.assertRaises(BackendError) as raised:
            account_consensus([EXAMPLE_ADDRESS] * 51)
        self.assertEqual(raised.exception.status_code, 400)

    def test_consensus_integration_view_anonymous(self):
        response = self.client.get(f"/consensus/{EXAMPLE_ADDRESS}/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["signed_in"])
        self.assertEqual(body["accounts"][0]["address"], EXAMPLE_ADDRESS)
        self.assertNotIn("proposals", body["accounts"][0])

    def test_consensus_integration_view_signed_in(self):
        self.client.force_login(User.objects.create(username="consensusintegration"))
        response = self.client.get(f"/consensus/{ASASTATS_NFD_ADDRESS}/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["signed_in"])
        row = body["accounts"][0]
        if row["online"]:
            self.assertIn("proposals", row)
