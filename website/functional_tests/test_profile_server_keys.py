"""Functional tests for server keys on profile_api.html (#60).

A Professional reader creates a key, copies it, calls the API with it, then
revokes it. The API call goes to the live test server's `/api/v2/settings/`.
"""

import requests
from django.urls import reverse
from selenium.webdriver.common.by import By

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

from .base import FunctionalTest
from .test_profile_api import CLIPBOARD_STUB

ASASTATSER = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
PROFESSIONAL = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]


class ServerKeysTest(FunctionalTest):
    """The "Server keys" section of the API token page."""

    def _open(self):
        self.browser.get(self.server_url + reverse("profile_api"))
        return self.wait_until(
            lambda: self.browser.find_element(By.ID, "server-keys")
        )

    def _settings(self, secret):
        return requests.get(
            self.server_url + reverse("api_v2_settings"),
            headers={"Authorization": f"Api-Key {secret}"},
            timeout=30,
        )

    def test_a_professional_reader_creates_uses_and_revokes_a_key(self):
        self.create_cookie_and_go_to_index_page_tier(
            "keys@example.com", permission=PROFESSIONAL
        )
        self.record_javascript_errors()

        # The section says how many keys the tier allows.
        section = self._open()
        self.assertIn("0 of 2", section.text)

        # She names a key and creates it.
        name = section.find_element(By.ID, "id_server_key_name")
        name.send_keys("price bot")
        section.find_element(By.CSS_SELECTOR, "#id_server_key_form button").click()
        code = self.wait_until(lambda: self.browser.find_element(By.ID, "id_new_key"))
        secret = code.get_attribute("textContent").strip()
        self.assertTrue(secret.startswith("asak_"))
        section = self.browser.find_element(By.ID, "server-keys")
        self.assertIn("1 of 2", section.text)
        self.assertIn("can't be shown again", section.text)

        # The copy control beside it copies exactly that key.
        self.browser.execute_script(CLIPBOARD_STUB)
        section.find_element(By.CSS_SELECTOR, "button.copy").click()
        self.assertEqual(
            [secret], self.browser.execute_script("return window.__copied;")
        )

        # The key works on the API.
        self.assertEqual(200, self._settings(secret).status_code)

        # Opened again, the page lists the key but no longer shows it.
        section = self._open()
        self.assertNotIn(secret, self.browser.page_source)
        listed = section.find_element(By.ID, "id_server_keys")
        self.assertIn("price bot", listed.text)
        self.assertIn(secret[:12], listed.get_attribute("textContent"))

        # She revokes it, and the API refuses it at once.
        listed.find_element(By.CSS_SELECTOR, "form button").click()
        self.wait_until(
            lambda: "Server key revoked" in self.browser.page_source
        )
        self.assertFalse(self.browser.find_elements(By.ID, "id_server_keys"))
        self.assertEqual(401, self._settings(secret).status_code)

    def test_an_asastatser_reader_is_pointed_to_the_subscriptions(self):
        self.create_cookie_and_go_to_index_page_tier(
            "nokeys@example.com", permission=ASASTATSER
        )

        section = self._open()

        self.assertFalse(section.find_elements(By.ID, "id_server_key_form"))
        link = section.find_element(By.CSS_SELECTOR, "a.link")
        self.assertIn("/subscriptions/", link.get_attribute("href"))
