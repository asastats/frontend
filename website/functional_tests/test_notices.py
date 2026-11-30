"""Functional tests for staff notices in the bar under the header (#33, #34).

A notice shows on every page for its audience, as plain text, and a dismissed
notice stays gone on the next page.
"""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from selenium.webdriver.common.by import By

from core.models import Notice

from .base import COOKIE_SEED_URL, FunctionalTest

BAR = "#id-notices [data-notice-id]"


class NoticesTest(FunctionalTest):
    """The bar, by audience, and its dismiss button."""

    def setUp(self):
        super().setUp()
        self.record_javascript_errors()
        cache.clear()
        Notice.objects.create(text="Maintenance <b>tonight</b>", link="/faq/")
        Notice.objects.create(text="Governors: please vote", audience="governors")

    def _bars(self):
        return self.wait_until(
            lambda: self.browser.find_elements(By.CSS_SELECTOR, BAR), timeout=10
        )

    def test_a_signed_out_reader_sees_and_dismisses_the_public_notice(self):
        self.visit(self.server_url + reverse("about"))
        bars = self._bars()
        self.assertEqual(len(bars), 1)
        self.assertIn("Maintenance <b>tonight</b>", bars[0].text)
        self.assertEqual(
            bars[0].find_element(By.LINK_TEXT, "More").get_attribute("href"),
            self.server_url + "/faq/",
        )

        bars[0].find_element(By.CSS_SELECTOR, "button[aria-label='Dismiss notice']").click()
        self.assertTrue(self.browser.find_element(By.ID, "id-notices").get_attribute("hidden"))

        self.visit(self.server_url + reverse("faq"))
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-notices-bound');"
            )
        )
        self.sleep(1)
        self.assertEqual(self.browser.find_elements(By.CSS_SELECTOR, BAR), [])
        self.assertEqual(self.javascript_errors(), [])

    def test_a_governor_also_sees_the_governors_notice(self):
        email = "governor@example.com"
        cookie = self.create_session_cookie(username=email, password="x", permission=0)
        profile = get_user_model().objects.get(username=email).profile
        profile.votes = 3
        profile.save()
        self.browser.get(self.server_url + COOKIE_SEED_URL)
        self.browser.add_cookie(cookie)

        self.visit(self.server_url + reverse("about"))
        self.wait_until(lambda: len(self.browser.find_elements(By.CSS_SELECTOR, BAR)) == 2)
        texts = [bar.text for bar in self.browser.find_elements(By.CSS_SELECTOR, BAR)]
        self.assertTrue(any("Governors: please vote" in text for text in texts))
        self.assertEqual(self.javascript_errors(), [])
