"""Functional tests for the bundle "By address" table (user request #19).

An Asastatser reader presses "By address" in the charts panel and gets one row
per asset, one column per address, and a CSV button; below Asastatser the
press names the tier.
"""

from unittest import mock

from selenium.webdriver.common.by import By

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

from .base import FunctionalTest
from .test_address_by_wallet import ADDRESS2, BUNDLE, PANELS
from .test_address_dynamic_page import (
    ADDRESS,
    ASASTATSER,
    MoneyPageMixin,
    _sample_payload,
)


def _wallet(value, addresses, **kwargs):
    """One address's light account: ALGO in both, USDC only in the first."""
    assets = [
        {
            "asset": {"id": 0, "unit": "ALGO", "name": "Algo", "decimals": 6},
            "amount": 2_000_000 if value == ADDRESS else 1_000_000,
            "value": "2" if value == ADDRESS else "1",
        }
    ]
    if value == ADDRESS:
        assets.append(
            {
                "asset": {"id": 31566704, "unit": "USDC", "name": "USDC", "decimals": 6},
                "amount": 2_500_000,
                "value": "11.2",
            }
        )
    return {"total": {"total": "13.2" if value == ADDRESS else "1"}, "asaitems": assets}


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
class ByAddressTest(MoneyPageMixin, FunctionalTest):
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
        wallet_fetch.side_effect = _wallet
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
        button = self.browser.find_element(By.CSS_SELECTOR, ".byaddress-load")
        self.browser.execute_script("arguments[0].scrollIntoView();", button)
        button.click()

    def test_an_asastatser_reader_sees_the_table(self, *mocks):
        wallet_fetch = self._mock(mocks, ASASTATSER)
        for layout in ("classic", "dynamic"):
            with self.subTest(layout=layout):
                self.sign_in(f"byaddress-{layout}@example.com", ASASTATSER, layout)
                self._press(layout)
                self.wait_until(
                    lambda: self.browser.find_element(
                        By.CSS_SELECTOR, ".byaddress-csv"
                    ).is_displayed(),
                    timeout=15,
                )
                rows = self.browser.find_elements(
                    By.CSS_SELECTOR, ".byaddress-table tbody tr"
                )
                self.assertEqual(len(rows), 2)
                cells = [cell.text for cell in rows[0].find_elements(By.TAG_NAME, "td")]
                self.assertEqual(cells, ["USDC", "2.5", "", "2.5"])
                cells = [cell.text for cell in rows[1].find_elements(By.TAG_NAME, "td")]
                self.assertEqual(cells, ["ALGO", "2", "1", "3"])
                self.assertEqual(self.javascript_errors(), [])
        self.assertTrue(
            all(
                call.args[0] in (ADDRESS, ADDRESS2)
                for call in wallet_fetch.call_args_list
            )
        )

    def test_below_asastatser_the_press_names_the_tier(self, *mocks):
        wallet_fetch = self._mock(mocks, SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        self.sign_in(
            "byaddress-intro@example.com", SUBSCRIPTION_TIER_PERMISSIONS["Intro"], ""
        )
        self._press("classic")
        note = self.browser.find_element(By.CSS_SELECTOR, ".byaddress-note")
        self.wait_until(lambda: "Asastatser" in note.text, timeout=15)
        wallet_fetch.assert_not_called()
