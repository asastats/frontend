"""Functional tests for the bundle "By wallet" chart (user request #17).

An Asastatser reader presses "By wallet" in the charts panel and gets one
slice per address, each valued on its own; below Asastatser the press names
the tier.
"""

from unittest import mock

from selenium.webdriver.common.by import By

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    ASASTATSER,
    MoneyPageMixin,
    _sample_payload,
)

ADDRESS2 = "VCMJKWOY5P5P7SKMZFFOCEROPJCZOTIJMNIYNUCKH7LRO45JMJP6UYBIJA"
BUNDLE = "A" * 40
#: The charts panel of each design.
PANELS = {"classic": "id-cons", "dynamic": "charts"}


#: `check_pnl_state` resolves the bundle again through `api.helpers`.
@mock.patch("api.helpers.check_bundle_addresses")
@mock.patch("core.views_wallets.check_forbidden_addresses")
@mock.patch("core.views_wallets.check_bundle_addresses")
@mock.patch("core.views_wallets.fetch_and_serialize_account")
@mock.patch("core.context_processors.fetch_capabilities")
@mock.patch("core.views.check_export_status")
@mock.patch("core.views.check_forbidden_addresses")
@mock.patch("core.views.check_bundle_addresses")
@mock.patch("core.views.fetch_and_serialize_account")
class ByWalletTest(MoneyPageMixin, FunctionalTest):
    """The press, by tier, in both designs."""

    def _mock(self, mocks, permission):
        (
            page_fetch,
            page_bundle,
            _,
            status,
            capabilities,
            wallet_fetch,
            wallet_bundle,
            _,
            pnl_bundle,
        ) = mocks
        addresses = f"{ADDRESS} {ADDRESS2}"
        page_fetch.return_value = _sample_payload()
        page_bundle.return_value = addresses
        pnl_bundle.return_value = addresses
        wallet_bundle.return_value = addresses
        status.return_value = {}
        capabilities.return_value = {"permission": permission}
        wallet_fetch.side_effect = lambda value, addresses, **kwargs: {
            "total": {"total": "30" if value == ADDRESS else "10"}
        }
        return wallet_fetch

    def _press(self, layout):
        self.browser.get(f"{self.server_url}/{BUNDLE}")
        self.wait_until(
            lambda: self.browser.execute_script("return document.readyState")
            == "complete",
            timeout=30,
        )
        self.browser.execute_script(
            "document.getElementById(arguments[0]).open = true;", PANELS[layout]
        )
        button = self.browser.find_element(By.CSS_SELECTOR, ".bywallet-load")
        self.browser.execute_script("arguments[0].scrollIntoView();", button)
        button.click()
        return self.browser.find_element(By.CSS_SELECTOR, ".bywallet-note")

    def test_an_asastatser_reader_sees_every_wallet(self, *mocks):
        wallet_fetch = self._mock(mocks, ASASTATSER)
        for layout in ("classic", "dynamic"):
            with self.subTest(layout=layout):
                self.sign_in(f"bywallet-{layout}@example.com", ASASTATSER, layout)
                note = self._press(layout)
                self.wait_until(lambda: "valued on its own" in note.text, timeout=15)
                if layout == "dynamic":
                    chart = self.browser.find_element(
                        By.CSS_SELECTOR, '#charts-grid [data-chart="bywallet"]'
                    )
                    self.assertEqual(len(chart.find_elements(By.CSS_SELECTOR, ".key")), 2)
                    self.assertIn("40.00", chart.text)
                else:
                    self.assertTrue(
                        self.browser.find_elements(
                            By.CSS_SELECTOR, ".bywallet-chart canvas"
                        )
                    )
                self.assertFalse(
                    self.browser.find_element(
                        By.CSS_SELECTOR, ".bywallet-load"
                    ).is_displayed()
                )
        self.assertEqual(
            {call.args[0] for call in wallet_fetch.call_args_list}, {ADDRESS, ADDRESS2}
        )

    def test_below_asastatser_the_press_names_the_tier(self, *mocks):
        wallet_fetch = self._mock(mocks, SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        self.sign_in(
            "bywallet-intro@example.com", SUBSCRIPTION_TIER_PERMISSIONS["Intro"], ""
        )
        note = self._press("classic")
        self.wait_until(lambda: "Asastatser" in note.text, timeout=15)
        self.assertTrue(note.find_elements(By.CSS_SELECTOR, "a[href='/subscriptions/']"))
        wallet_fetch.assert_not_called()
