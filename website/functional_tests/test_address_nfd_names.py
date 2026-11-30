"""Functional tests for NFD names beside a page's addresses (user request #14).

An Asastatser reader sees each address's primary NFD next to it, in both
designs, and a press copies the name; below Asastatser nothing is shown.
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

NAME = "asastats.algo"


@mock.patch("core.views_nfd.primary_names")
@mock.patch("core.context_processors.fetch_capabilities")
@mock.patch("core.views.check_export_status")
@mock.patch("core.views.fetch_and_serialize_account")
class NfdNamesTest(MoneyPageMixin, FunctionalTest):
    """The names, by tier, in both designs."""

    def _mock(self, fetch, status, capabilities, names, permission):
        fetch.return_value = _sample_payload()
        status.return_value = {}
        capabilities.return_value = {"permission": permission}
        names.return_value = {ADDRESS: NAME}

    def test_an_asastatser_reader_sees_and_copies_the_name(self, *mocks):
        self._mock(*mocks, ASASTATSER)
        for layout in ("classic", "dynamic"):
            with self.subTest(layout=layout):
                self.sign_in(f"nfd-{layout}@example.com", ASASTATSER, layout)
                self.open_address()
                button = self.wait_until(
                    lambda: self.browser.find_elements(By.CSS_SELECTOR, ".nfd-name"),
                    timeout=15,
                )[0]
                self.assertEqual(button.text, NAME)
                previous = self.browser.execute_script(
                    "return arguments[0].previousElementSibling"
                    ".getAttribute('data-nfd-address');",
                    button,
                )
                self.assertEqual(previous, ADDRESS)
                # The clipboard needs permission in headless Chromium, so the
                # press is checked by its stand-in.
                self.browser.execute_script(
                    "Object.defineProperty(navigator, 'clipboard', {configurable: true,"
                    " value: {writeText: function (t) { window._copied = t; }}});"
                )
                button.click()
                self.assertEqual(
                    self.browser.execute_script("return window._copied;"), NAME
                )

    def test_below_asastatser_no_name_is_shown(self, *mocks):
        fetch, status, capabilities, names = mocks
        self._mock(fetch, status, capabilities, names, SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        self.sign_in("nfd-intro@example.com", SUBSCRIPTION_TIER_PERMISSIONS["Intro"], "")
        self.open_address()
        self.wait_until(
            lambda: self.browser.execute_script(
                "return window.asastatsNfdNames !== undefined;"
            ),
            timeout=15,
        )
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, ".nfd-name"))
        names.assert_not_called()
