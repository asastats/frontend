"""Functional tests for the staking options in an asset row, both designs.

The engine call is mocked; the requests from the page to
`/api/v2/asas/<id>/staking/` and `/staking/idle/` are real.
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


def _engine_staking(asset_id):
    """Return one open pool for any asset, as the engine would."""
    return {
        "asset_id": asset_id,
        "options": [
            {
                "asset_id": asset_id,
                "provider": "Pact",
                "name": "Pact farm",
                "kind": "farm",
                "app_id": 3767131033,
                "url": "https://app.pact.fi/farm/3767131033",
            }
        ],
    }


def _algo_lp_tokens():
    """Return the ALGO row's LP token ids, and those with some LP in the wallet."""
    algo = next(
        item for item in _sample_payload()["asaitems"] if item["asset"]["id"] == 0
    )
    linked = [
        ld
        for program in algo.get("programs", [])
        for ld in program.get("linked", [])
        if ld.get("text") == "Source LP token" and ld.get("id")
    ]
    return {str(ld["id"]) for ld in linked}, {
        str(ld["id"]) for ld in linked if ld.get("balance")
    }


class StakingMixin:
    """Opening a row and reading its staking options."""

    def check_staking(self, mocked_staking):
        """Open the first row with a staking cell and read its link."""
        # The served page carries a placeholder: the options are fetched on open.
        self.assertIn("data-staking-asset", self.browser.page_source)
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-staking-bound');"
            ),
            timeout=30,
        )
        asset_id = self.browser.execute_script(
            "var cell = document.querySelector('[data-staking-asset]');"
            "var row = cell.closest('details');"
            "row.classList.remove('folded');"
            "row.querySelector('summary').click();"
            "return cell.getAttribute('data-staking-asset');"
        )
        selector = f'[data-staking-asset="{asset_id}"]'
        self.wait_until(
            lambda: self.browser.find_element(By.CSS_SELECTOR, selector).get_attribute(
                "data-staking-state"
            )
            == "done",
            timeout=10,
        )
        link = self.browser.find_element(By.CSS_SELECTOR, f"{selector} a")
        self.assertEqual(link.text, "Pact farm")
        self.assertEqual(
            link.get_attribute("href"), "https://app.pact.fi/farm/3767131033"
        )
        self.assertEqual(link.get_attribute("target"), "_blank")
        mocked_staking.assert_called_once_with(int(asset_id))

        # A reader who knows a pool we miss opens the feedback form from here.
        cell_element = self.browser.find_element(By.CSS_SELECTOR, selector)
        self.browser.execute_script(
            "arguments[0].closest('details')"
            ".querySelector(\"button[hx-get*='topic=staking']\").click();",
            cell_element,
        )
        self.wait_until(
            lambda: self.browser.execute_script(
                "var d = document.getElementById('id-asset-feedback-dialog');"
                "return !!(d && d.open);"
            ),
            timeout=10,
        )
        dialog = self.browser.find_element(By.ID, "id-asset-feedback-dialog")
        self.assertIn("be staked?", dialog.text)
        self.assertEqual(
            dialog.find_element(By.NAME, "kind").get_attribute("value"), "staking"
        )
        self.assertTrue(cell_element.is_displayed())
        self.assertEqual(self.javascript_errors(), [])

    def check_lp_farms(self, signed_in):
        """Open the ALGO row: each LP position lists its farms; idle ones get a badge."""
        self.browser.execute_script(
            "document.querySelectorAll('dialog[open]').forEach("
            "function (d) { d.close(); });"
            "var row = document.getElementById('f0');"
            "row.classList.remove('folded');"
            "if (!row.open) row.querySelector('summary').click();"
        )
        cells = "#f0 [data-farms-lp]"
        self.wait_until(
            lambda: all(
                cell.get_attribute("data-farms-state") == "done"
                for cell in self.browser.find_elements(By.CSS_SELECTOR, cells)
            ),
            timeout=10,
        )
        lps = {
            cell.get_attribute("data-farms-lp"): cell
            for cell in self.browser.find_elements(By.CSS_SELECTOR, cells)
        }
        expected, in_wallet = _algo_lp_tokens()
        self.assertEqual(set(lps), expected)
        for cell in lps.values():
            self.assertIn("Pact farm", cell.text)
        # The mocked engine has an open farm for every LP token.
        idle = in_wallet if signed_in else set()
        self.wait_until(
            lambda: {
                lp
                for lp, cell in lps.items()
                if cell.find_elements(By.CSS_SELECTOR, ".farms-idle")
            }
            == idle,
            timeout=10,
        )
        # Every Pact farm line has an open Pact farm in the mock: none ended.
        self.assertEqual(
            self.browser.find_elements(By.CSS_SELECTOR, "#f0 .farms-ended"), []
        )
        # Each LP position links to its pool's top holders (#1464).
        links = self.browser.find_elements(By.CSS_SELECTOR, "#f0 [data-holders-lp]")
        self.assertEqual(
            {link.get_attribute("data-holders-lp") for link in links}, expected
        )
        for link in links:
            lp = link.get_attribute("data-holders-lp")
            self.assertTrue(link.get_attribute("href").endswith(f"/holders/{lp}/"))
            self.assertEqual(link.text, "Top holders of this pool")
        self.assertEqual(self.javascript_errors(), [])


class ClassicStakingTest(StakingMixin, FunctionalTest):
    """The staking options in design 1's asset rows."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("api.staking.client.asset_staking", side_effect=_engine_staking)
    @mock.patch("api.supply.client.asset_supply", return_value={"total": 0})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_opens_an_asset_and_sees_where_to_stake_it(
        self, mocked_fetch, mocked_status, mocked_capabilities, _supply, mocked_staking
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.check_staking(mocked_staking)
        self.check_lp_farms(signed_in=False)


class DynamicStakingTest(MoneyPageMixin, StakingMixin, FunctionalTest):
    """The staking options in the dynamic design's asset rows."""

    @mock.patch("api.staking.client.asset_staking", side_effect=_engine_staking)
    @mock.patch("api.supply.client.asset_supply", return_value={"total": 0})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_opens_an_asset_and_sees_where_to_stake_it(
        self, mocked_fetch, mocked_status, mocked_capabilities, _supply, mocked_staking
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("sam-staking@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        self.assertTrue(self.browser.find_elements(By.CSS_SELECTOR, ".dynamic-page"))
        self.check_staking(mocked_staking)
        self.check_lp_farms(signed_in=True)
