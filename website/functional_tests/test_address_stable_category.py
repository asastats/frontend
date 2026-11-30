"""Functional tests for the "Stable & wrapped" category (request #24), both designs.

The engine marks stablecoins and wrapped assets with `asset.category == "stable"`
and every position of such an asset leaves Balance, Staked, Liquidity and DeFi
for the sixth category. The captured payload predates the field, so it is added
here to the assets the payload holds.
"""

from unittest import mock

from django.core.cache import cache
from selenium.webdriver.common.by import By

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    ASASTATSER,
    MoneyPageMixin,
    _sample_payload,
)

#: USDC, USDt, goETH, xUSD: the stable and wrapped assets the sample holds.
STABLE_IDS = (31566704, 312769, 386195940, 760037151)


def _stable_payload():
    payload = _sample_payload()
    for item in payload["asaitems"]:
        if item["asset"]["id"] in STABLE_IDS:
            item["asset"]["category"] = "stable"
    return payload


class ClassicStableCategoryTest(FunctionalTest):
    """Design 1: a seventh header figure, and USDC's positions counted in it."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_stable_assets_have_their_own_figure(
        self, mocked_fetch, mocked_status, mocked_capabilities
    ):
        mocked_fetch.return_value = _stable_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")

        figure = self.browser.find_element(
            By.CSS_SELECTOR, '#id-cons-header .cons-value[data-band="stable"]'
        )
        self.assertGreater(float(figure.get_attribute("data-val")), 0)
        label = self.browser.execute_script(
            "return arguments[0].parentElement.querySelector('.cons-text').textContent;",
            figure,
        )
        self.assertEqual(label.strip(), "Stable & wrapped")

        cats = self.browser.execute_script(
            "return Array.from(document.querySelectorAll("
            "'.program-value[data-asset=\"31566704\"]'), e => e.dataset.cat);"
        )
        self.assertTrue(cats)
        self.assertEqual(set(cats), {"stable"})
        others = self.browser.execute_script(
            "return Array.from(document.querySelectorAll("
            "'.program-value[data-cat]'), e => e.dataset.cat);"
        )
        self.assertIn("balance", others)
        self.assertEqual(self.javascript_errors(), [])


class DynamicStableCategoryTest(MoneyPageMixin, FunctionalTest):
    """The dynamic design: a sixth band category that filters like the others."""

    def press(self, selector):
        self.browser.find_element(By.CSS_SELECTOR, selector).click()

    def owner_hidden(self, asset_id):
        return self.browser.execute_script(
            "return Array.from(document.querySelectorAll("
            "'.position[data-owner=\"f' + arguments[0] + '\"]'))"
            ".every(e => e.classList.contains('tb-hidden'));",
            asset_id,
        )

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_the_band_draws_and_filters_stable_assets(
        self, mocked_fetch, mocked_status, mocked_capabilities
    ):
        mocked_fetch.return_value = _stable_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": ASASTATSER}
        self.sign_in("stable@example.com", ASASTATSER, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        self.wait_until(
            lambda: self.browser.execute_script(
                "return !!(window.asastatsToolbar && window.asastatsToolbar.state());"
            ),
            timeout=30,
        )

        fig = self.browser.find_element(By.CSS_SELECTOR, '.figs .fig[data-band="stable"]')
        self.assertIn("Stable & wrapped", fig.text)
        share = float(fig.find_element(By.CSS_SELECTOR, ".fig-share").text.rstrip("%"))
        self.assertGreater(share, 0)
        segment = self.browser.find_element(
            By.CSS_SELECTOR, '#allocation-bar [data-band="stable"]'
        )
        self.assertGreater(segment.size["width"], 0)
        # violet, not a theme colour: the category colours are fixed
        self.assertNotEqual(
            self.computed(segment, "backgroundColor"),
            self.computed(
                self.browser.find_element(
                    By.CSS_SELECTOR, '#allocation-bar [data-band="liquidity"]'
                ),
                "backgroundColor",
            ),
        )

        cats = self.browser.execute_script(
            "return Array.from(document.querySelectorAll("
            "'.position[data-owner=\"f31566704\"]'), e => e.dataset.cat);"
        )
        self.assertTrue(cats)
        self.assertEqual(set(cats), {"stable"})

        # Switching the category off hides every USDC position, and only those.
        self.press('.figs .fig[data-band="stable"]')
        self.wait_until(lambda: self.owner_hidden(31566704), timeout=10)
        self.assertFalse(self.owner_hidden(0))

        self.press('.figs .fig[data-band="stable"]')
        self.wait_until(lambda: not self.owner_hidden(31566704), timeout=10)
        self.assertEqual(self.javascript_errors(), [])
