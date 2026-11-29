"""Functional tests for pricing from direct ALGO pools only (user request #12).

An Asastatser reader ticks the setting, and both designs then ask the engine
for direct prices and say so beside the total; below Asastatser the setting is
shown disabled with the tier named.
"""

from unittest import mock

from django.contrib.auth import get_user_model
from django.urls import reverse
from selenium.webdriver.common.by import By

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

from .base import FunctionalTest
from .test_address_dynamic_page import ASASTATSER, MoneyPageMixin, _sample_payload

LABEL = "Priced from direct ALGO pools only."


class DirectPricesTest(MoneyPageMixin, FunctionalTest):
    """The setting, saved through the form, reaches both designs."""

    def _settings(self):
        self.browser.get(self.server_url + reverse("profile_settings"))
        return self.browser.find_element(By.ID, "id-section-directprices")

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_switches_to_direct_prices(
        self, mocked_fetch, mocked_status, mocked_capabilities
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": ASASTATSER}

        for layout in ("classic", "dynamic"):
            with self.subTest(layout=layout):
                email = f"direct-{layout}@example.com"
                self.sign_in(email, ASASTATSER, layout)

                # Routed until asked for.
                self.open_address()
                self.assertNotIn(
                    LABEL, self.browser.find_element(By.TAG_NAME, "body").text
                )
                self.assertFalse(mocked_fetch.call_args.kwargs["direct"])

                section = self._settings()
                section.find_element(
                    By.CSS_SELECTOR, 'input[name="direct_prices"]'
                ).click()
                section.find_element(By.ID, "id_save_directprices").click()
                self.wait_until(
                    lambda: get_user_model()
                    .objects.get(username=email)
                    .profile.direct_prices,
                    timeout=10,
                )

                self.open_address()
                self.wait_until(
                    lambda: LABEL in self.browser.find_element(By.TAG_NAME, "body").text,
                    timeout=10,
                )
                self.assertTrue(mocked_fetch.call_args.kwargs["direct"])

    def test_below_asastatser_the_setting_is_disabled_and_names_the_tier(self):
        self.sign_in(
            "direct-intro@example.com", SUBSCRIPTION_TIER_PERMISSIONS["Intro"], ""
        )

        section = self._settings()
        checkbox = section.find_element(By.CSS_SELECTOR, 'input[type="checkbox"]')

        self.assertFalse(checkbox.is_enabled())
        self.assertIn("Asastatser", section.text)
