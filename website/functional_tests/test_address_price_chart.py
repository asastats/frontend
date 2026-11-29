"""Functional tests for the price history chart in an asset row, both designs.

The engine call is mocked; the request from the page to
`/api/v2/prices/<id>/chart/` is real.
"""

from unittest import mock

from django.core.cache import cache
from selenium.webdriver.common.by import By

from api.client import BackendError

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    INTRO,
    MoneyPageMixin,
    _sample_payload,
)

AS_OF = 1_800_000_000


def _engine_page(asset_id, params):
    """Return a rising series of `params['limit']` candles, as the engine would."""
    step = 3600 if params["interval"] == "1h" else 86400
    count = params["limit"]
    return {
        "asset": {"id": asset_id, "name": "X", "unit": "X", "decimals": 6},
        "quote": params["quote"],
        "interval": params["interval"],
        "as_of": AS_OF,
        "next": None,
        "candles": [
            {
                "t": AS_OF - (count - index) * step,
                "o": 1.0 + index,
                "h": 1.0 + index,
                "l": 1.0 + index,
                "c": 1.0 + index,
                "n": 1,
            }
            for index in range(count)
        ],
    }


class PriceChartMixin:
    """Opening a row and reading its chart."""

    def open_first_chart_row(self):
        """Open the first row that has a chart; return its asset id."""
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-pricechart-bound');"
            ),
            timeout=30,
        )
        return self.browser.execute_script(
            "var box = document.querySelector('.pricechart');"
            "var row = box.closest('details');"
            "row.classList.remove('folded');"
            "row.querySelector('summary').click();"
            "return box.getAttribute('data-asset');"
        )

    def chart_label(self):
        """Wait for the drawn chart; return its accessible label."""
        self.wait_until(
            lambda: self.browser.find_elements(By.CSS_SELECTOR, ".pricechart svg"),
            timeout=10,
        )
        return self.browser.find_element(
            By.CSS_SELECTOR, ".pricechart svg"
        ).get_attribute("aria-label")

    def check_chart(self, mocked_candles):
        """Open a row, check the week chart, switch to the year."""
        # The served page carries an empty placeholder: the chart is the reader's own.
        self.assertIn('class="pricechart', self.browser.page_source)
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, ".pricechart svg"))

        asset_id = self.open_first_chart_row()
        self.assertEqual(self.chart_label(), "7D price: 1 to 168 ALGO")
        mocked_candles.assert_called_once_with(
            int(asset_id),
            {"interval": "1h", "quote": "algo", "limit": 168, "fill": "false"},
        )

        self.browser.find_element(
            By.CSS_SELECTOR, '.pricechart [data-pricechart-range="1y"]'
        ).click()
        self.wait_until(lambda: self.chart_label() == "1Y price: 1 to 365 ALGO")
        self.assertEqual(
            self.browser.find_element(
                By.CSS_SELECTOR, '.pricechart [aria-pressed="true"]'
            ).text,
            "1Y",
        )
        self.assertEqual(self.javascript_errors(), [])


class ClassicPriceChartTest(PriceChartMixin, FunctionalTest):
    """The chart in design 1's asset rows."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("api.prices.client.price_candles", side_effect=_engine_page)
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_opens_an_asset_and_sees_its_price_history(
        self, mocked_fetch, mocked_status, mocked_capabilities, mocked_candles
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.check_chart(mocked_candles)

    @mock.patch(
        "api.prices.client.price_candles",
        side_effect=BackendError(
            "404", status_code=404, detail="No market price history for asset 1."
        ),
    )
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_an_asset_without_history_says_so(
        self, mocked_fetch, mocked_status, mocked_capabilities, mocked_candles
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.open_first_chart_row()
        self.wait_until(
            lambda: "No price history for this asset yet."
            in self.browser.find_element(By.CSS_SELECTOR, ".pricechart").text,
            timeout=10,
        )


class DynamicPriceChartTest(MoneyPageMixin, PriceChartMixin, FunctionalTest):
    """The chart in the dynamic design's asset rows."""

    @mock.patch("api.prices.client.price_candles", side_effect=_engine_page)
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_opens_an_asset_and_sees_its_price_history(
        self, mocked_fetch, mocked_status, mocked_capabilities, mocked_candles
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("sam-chart@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        self.assertTrue(self.browser.find_elements(By.CSS_SELECTOR, ".dynamic-page"))
        self.check_chart(mocked_candles)
