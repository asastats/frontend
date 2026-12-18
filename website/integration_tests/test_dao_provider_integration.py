"""Integration tests of the DAO pages' provider against the Voting dApp on mainnet.

The functional tests run the pages on ``daovoting.tests.fakes.FakeProvider``; this
reads the real boxes (read-only) and checks what the contract guarantees, so a
layout that drifted from the deployed app shows. Skips without a mainnet algod.
docs/logbook.md#websiteintegration_teststest_dao_provider_integrationpy-2026-12-18
"""

from unittest import SkipTest

from algosdk.encoding import is_valid_address
from django.core.cache import cache
from django.test import TestCase, override_settings

from core.dao_provider import get_dao_provider
from permissiondapp.dapp.helpers import environment_variables

PROVIDER = "core.dao_providers.votingdapp.VotingDappProvider"
MICRO = 1_000_000
#: session 1, created and announced 2026-12-10
SESSION = 1


@override_settings(DAO_PROVIDER=PROVIDER, DAO_NETWORK="mainnet")
class VotingDappProviderIntegrationTest(TestCase):
    """The decoded boxes agree with each other as the contract keeps them."""

    @classmethod
    def setUpClass(cls):
        if not environment_variables().get("algod_address_mainnet"):
            raise SkipTest("no mainnet algod configured")
        super().setUpClass()

    def setUp(self):
        cache.clear()
        self.provider = get_dao_provider()

    def test_integration_dao_provider_is_the_voting_dapp(self):
        self.assertEqual(type(self.provider).__name__, "VotingDappProvider")
        self.assertTrue(self.provider.available())
        self.assertGreater(self.provider.current_round(), 0)

    def test_integration_dao_session_box_decodes(self):
        self.assertGreaterEqual(self.provider.session_count(), SESSION)
        session = self.provider.session(SESSION)

        self.assertLess(session["start_round"], session["end_round"])
        self.assertGreaterEqual(session["options_count"], 2)
        self.assertEqual(len(session["totals"]), session["options_count"])
        self.assertLessEqual(session["weighed_count"], session["voters_count"])

    def test_integration_dao_ballots_add_up_to_the_session(self):
        session = self.provider.session(SESSION)
        ballots = self.provider.ballots(SESSION)

        self.assertEqual(len(ballots), session["voters_count"])
        weighed = [ballot for ballot in ballots.values() if ballot["weighed"]]
        self.assertEqual(len(weighed), session["weighed_count"])
        for address, ballot in ballots.items():
            self.assertTrue(is_valid_address(address))
            self.assertLess(ballot["option"], session["options_count"])
            self.assertGreater(ballot["max_votes"], 0)
            self.assertLessEqual(ballot["weight"], ballot["max_votes"] * MICRO)
        for option, total in enumerate(session["totals"]):
            self.assertEqual(
                total,
                sum(ballot["weight"] for ballot in weighed if ballot["option"] == option),
            )

    def test_integration_dao_permission_boxes_decode(self):
        # today's seats: a voter's seat may have changed since it voted
        seats = self.provider.seat_votes()

        self.assertTrue(seats)
        for address, votes in seats.items():
            self.assertTrue(is_valid_address(address))
            self.assertGreater(votes, 0)

    def test_integration_dao_pages_render_from_the_chain(self):
        for url in ("/dao/", "/dao/governors/", f"/dao/session/{SESSION}/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["available"])
