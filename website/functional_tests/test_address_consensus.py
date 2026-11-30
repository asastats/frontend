"""Functional tests for the consensus line in the ALGO row, both designs (#32).

The engine call is mocked; the request from the page to `/consensus/<value>/`
is real.
"""

from unittest import mock

from django.core.cache import cache
from selenium.webdriver.common.by import By

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    INTRO,
    MoneyPageMixin,
    _sample_payload,
)


def _engine_consensus(addresses, proposals=False):
    """Return every address online, as the engine would."""
    accounts = []
    for address in addresses:
        account = {
            "address": address,
            "online": True,
            "eligible": True,
            "first_valid": 67101215,
            "last_valid": 68101215,
            "last_proposed": 67450569,
            "round": 67450737,
            "stake_share": 0.840775,
        }
        if proposals:
            account["proposals"] = {"count": 8284, "capped": False, "days": 30}
        accounts.append(account)
    return {"accounts": accounts}


class ConsensusMixin:
    """Opening the ALGO row and reading its consensus line."""

    def check_consensus(self, mocked_consensus, signed_in):
        # The served page carries a placeholder: the line is fetched on open.
        self.assertIn("data-consensus-url", self.browser.page_source)
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-consensus-bound');"
            ),
            timeout=30,
        )
        self.browser.execute_script(
            "var row = document.getElementById('f0');"
            "row.classList.remove('folded');"
            "row.querySelector('summary').click();"
        )
        selector = "#f0 [data-consensus-url]"
        self.wait_until(
            lambda: self.browser.find_element(By.CSS_SELECTOR, selector).get_attribute(
                "data-consensus-state"
            )
            == "done",
            timeout=10,
        )
        text = self.browser.find_element(By.CSS_SELECTOR, selector).text
        self.assertIn("online, earns rewards", text)
        self.assertIn("0.84% of online stake", text)
        if signed_in:
            self.assertIn("8,284 blocks proposed in 30 days", text)
        else:
            self.assertIn("sign in to see blocks proposed", text)
        mocked_consensus.assert_called_once()
        self.assertEqual(mocked_consensus.call_args.kwargs, {"proposals": signed_in})
        self.assertEqual(self.javascript_errors(), [])


class ClassicConsensusTest(ConsensusMixin, FunctionalTest):
    """The consensus line in design 1's ALGO row, signed out."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("api.client.account_consensus", side_effect=_engine_consensus)
    @mock.patch("api.staking.client.asset_staking", return_value={"options": []})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_opens_algo_and_sees_the_participation(
        self, mocked_fetch, mocked_status, mocked_capabilities, _staking, mocked_consensus
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.check_consensus(mocked_consensus, signed_in=False)


class DynamicConsensusTest(MoneyPageMixin, ConsensusMixin, FunctionalTest):
    """The consensus line in the dynamic design's ALGO row, signed in."""

    @mock.patch("api.client.account_consensus", side_effect=_engine_consensus)
    @mock.patch("api.staking.client.asset_staking", return_value={"options": []})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_opens_algo_and_sees_blocks_proposed(
        self, mocked_fetch, mocked_status, mocked_capabilities, _staking, mocked_consensus
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("sam-consensus@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        self.check_consensus(mocked_consensus, signed_in=True)
