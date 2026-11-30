"""Functional tests for the circulating supply in an asset row, both designs.

The engine call is mocked; the request from the page to
`/api/v2/asas/<id>/supply/` is real.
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


def _engine_supply(asset_id):
    """Return supply figures as the engine would, in base units."""
    return {
        "asset_id": asset_id,
        "decimals": 2,
        "total": 100_000_000,
        "circulating": 41_230_000,
        "reserve": 58_770_000,
        "burned": 0,
        "method": "reserve",
    }


class SupplyMixin:
    """Opening a row and reading its circulating supply."""

    def check_supply(self, mocked_supply):
        """Open the first row with a supply cell and read the figure."""
        # The served page carries a placeholder: the figure is fetched on open.
        self.assertIn("data-supply-asset", self.browser.page_source)
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-supply-bound');"
            ),
            timeout=30,
        )
        asset_id = self.browser.execute_script(
            "var cell = document.querySelector('[data-supply-asset]');"
            "var row = cell.closest('details');"
            "row.classList.remove('folded');"
            "row.querySelector('summary').click();"
            "return cell.getAttribute('data-supply-asset');"
        )
        selector = f'[data-supply-asset="{asset_id}"]'
        self.wait_until(
            lambda: self.browser.find_element(By.CSS_SELECTOR, selector).get_attribute(
                "data-supply-state"
            )
            == "done",
            timeout=10,
        )
        cell = self.browser.find_element(By.CSS_SELECTOR, selector)
        self.assertEqual(cell.text, "412,300 (41.2%)")
        self.assertIn("reserve address", cell.get_attribute("title"))
        mocked_supply.assert_called_once_with(int(asset_id))
        self.assertEqual(self.javascript_errors(), [])


class ClassicSupplyTest(SupplyMixin, FunctionalTest):
    """The circulating supply in design 1's asset rows."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("api.supply.client.asset_supply", side_effect=_engine_supply)
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_opens_an_asset_and_sees_its_circulating_supply(
        self, mocked_fetch, mocked_status, mocked_capabilities, mocked_supply
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.check_supply(mocked_supply)


class DynamicSupplyTest(MoneyPageMixin, SupplyMixin, FunctionalTest):
    """The circulating supply in the dynamic design's asset rows."""

    @mock.patch("api.supply.client.asset_supply", side_effect=_engine_supply)
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_opens_an_asset_and_sees_its_circulating_supply(
        self, mocked_fetch, mocked_status, mocked_capabilities, mocked_supply
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("sam-supply@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        self.assertTrue(self.browser.find_elements(By.CSS_SELECTOR, ".dynamic-page"))
        self.check_supply(mocked_supply)
