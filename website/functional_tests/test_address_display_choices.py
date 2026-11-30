"""Functional tests for the reader's display choices, both designs (Group A).

Hidden assets, hide below a value, masked figures, short totals and the total
in the tab title live in the browser; an Intro reader's are also saved to the
account through `/profile/display-choices/`.
"""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from selenium.webdriver.common.by import By

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    INTRO,
    MoneyPageMixin,
    _sample_payload,
)

#: Every standalone figure left in the page's text or figure attributes.
UNMASKED_FIGURES = r"""
var number = /(^|[^\w#\/.])([+-]?\d(?:[\d,]*\d)?(?:\.\d+)?[KMBT]?)(?![\w\/]|\.\d)/;
var found = [];
var main = document.querySelector('main');
var walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
var node;
while ((node = walker.nextNode())) {
  if (node.parentElement.closest('script, style, textarea, input, select')) continue;
  if (number.test(node.nodeValue)) found.push(node.nodeValue.trim());
}
main.querySelectorAll('[data-tip], [title], [aria-label]').forEach(function (el) {
  ['data-tip', 'title', 'aria-label'].forEach(function (name) {
    var value = el.getAttribute(name);
    if (value && number.test(value)) found.push(name + '=' + value);
  });
});
if (number.test(document.title)) found.push('title=' + document.title);
return found;
"""


class DisplayChoicesMixin:
    """The checks both designs share."""

    def wait_for_display(self):
        self.wait_until(
            lambda: self.browser.execute_script("return !!window.asastatsDisplay;"),
            timeout=30,
        )

    def first_asset_id(self):
        return self.browser.execute_script(
            "return document.querySelector('.asasec details.fitem[id^=\"f\"]').id.slice(1);"
        )

    def hide_first_asset(self):
        """Open the first row and press its Hide button; return the asset id."""
        asset_id = self.first_asset_id()
        self.browser.execute_script(
            "var row = document.getElementById('f' + arguments[0]);"
            "row.classList.remove('folded'); row.open = true;"
            "row.querySelector('[data-hide-asset]').click();",
            asset_id,
        )
        return asset_id

    def row_hidden(self, asset_id):
        return self.browser.execute_script(
            "return document.getElementById('f' + arguments[0]).hidden;", asset_id
        )

    def press(self, control_id):
        self.browser.find_element(By.ID, control_id).click()

    def check_hiding(self, reload):
        asset_id = self.hide_first_asset()
        self.assertTrue(self.row_hidden(asset_id))
        note = self.browser.find_element(By.CSS_SELECTOR, ".hidden-note")
        self.assertTrue(note.is_displayed())
        self.assertIn("1 asset hidden", note.text)

        # Global, by asset id, and remembered.
        reload()
        self.wait_for_display()
        self.assertTrue(self.row_hidden(asset_id))

        # "Show" brings it back to unhide it.
        self.browser.find_element(By.CSS_SELECTOR, ".hidden-reveal").click()
        self.assertFalse(self.row_hidden(asset_id))
        self.browser.execute_script(
            "document.querySelector('#f' + arguments[0] + ' [data-hide-asset]').click();",
            asset_id,
        )
        self.assertFalse(self.row_hidden(asset_id))
        self.assertFalse(
            self.browser.find_element(By.CSS_SELECTOR, ".hidden-note").is_displayed()
        )

        # "Unhide all" in the note, without opening the row; it lasts.
        self.hide_first_asset()
        self.browser.find_element(By.CSS_SELECTOR, ".hidden-unhide").click()
        self.assertFalse(self.row_hidden(asset_id))
        reload()
        self.wait_for_display()
        self.assertFalse(self.row_hidden(asset_id))

    def check_threshold(self):
        field = self.browser.find_element(By.ID, "dc-below")
        field.clear()
        field.send_keys("1000000000")
        self.browser.execute_script(
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", field
        )
        self.assertTrue(
            self.browser.execute_script(
                "return Array.prototype.every.call("
                "document.querySelectorAll('.asasec details.fitem[id^=\"f\"]'),"
                "function (row) { return row.hidden; });"
            )
        )
        # The note names the limit and clears it, since no row button can.
        note = self.browser.find_element(By.CSS_SELECTOR, ".hidden-note")
        self.assertIn("under 1000000000 ALGO", note.text)
        self.browser.find_element(By.CSS_SELECTOR, ".hidden-below-clear").click()
        self.assertEqual(field.get_attribute("value"), "")
        self.assertFalse(note.is_displayed())

    def check_flash(self, reload):
        """The live refresh flash threshold (#45): 2% by default, kept on reload."""
        root = "return document.documentElement.getAttribute('data-flash-move');"
        field = self.browser.find_element(By.ID, "dc-flash")
        self.assertEqual(field.get_attribute("value"), "2")
        self.assertEqual(self.browser.execute_script(root), "2")
        field.clear()
        field.send_keys("0")
        self.browser.execute_script(
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", field
        )
        self.assertEqual(self.browser.execute_script(root), "0")
        reload()
        self.wait_for_display()
        self.assertEqual(self.browser.find_element(By.ID, "dc-flash").get_attribute("value"), "0")
        field = self.browser.find_element(By.ID, "dc-flash")
        field.clear()
        self.browser.execute_script(
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", field
        )
        self.assertEqual(self.browser.execute_script(root), "2")

    def check_masking(self, reload):
        self.press("dc-title")
        self.press("dc-mask")
        self.assertEqual(self.browser.execute_script(UNMASKED_FIGURES), [])
        self.assertIn("••••", self.browser.find_element(By.CSS_SELECTOR, ".pricetip").text)
        self.assertTrue(self.browser.title.startswith("••••"))

        # Masked from the first paint after a reload too.
        reload()
        self.wait_for_display()
        self.assertEqual(self.browser.execute_script(UNMASKED_FIGURES), [])

        self.press("dc-mask")
        self.press("dc-title")
        self.assertNotIn("••••", self.browser.find_element(By.CSS_SELECTOR, ".pricetip").text)
        self.assertFalse(self.browser.title.startswith("••••"))

    def check_borrows(self, reload):
        """The total without borrows (#6): a second figure, masked with the rest."""
        note = self.browser.find_element(By.CSS_SELECTOR, ".borrow-note")
        self.assertFalse(note.is_displayed())
        self.press("dc-noborrow")
        self.assertTrue(note.is_displayed())
        self.assertRegex(note.text, r"^Without borrows: [\d,.]+ ALGO \([\d,.]+ ALGO borrowed\)$")

        reload()
        self.wait_for_display()
        note = self.browser.find_element(By.CSS_SELECTOR, ".borrow-note")
        self.assertTrue(note.is_displayed())
        self.press("dc-mask")
        self.assertEqual(self.browser.execute_script(UNMASKED_FIGURES), [])
        self.press("dc-mask")
        self.press("dc-noborrow")
        self.assertFalse(note.is_displayed())

    def check_short(self):
        exact = self.browser.find_element(By.CSS_SELECTOR, ".pricetip").text
        self.press("dc-short")
        expected = self.browser.execute_script(
            "return window.asastatsDisplay.shorten(arguments[0]);", exact
        )
        self.assertEqual(
            self.browser.find_element(By.CSS_SELECTOR, ".pricetip").text, expected
        )
        self.press("dc-short")
        self.assertEqual(self.browser.find_element(By.CSS_SELECTOR, ".pricetip").text, exact)


class ClassicDisplayChoicesTest(DisplayChoicesMixin, FunctionalTest):
    """Design 1, for an anonymous reader: browser only."""

    def setUp(self):
        super().setUp()
        cache.clear()

    def open(self):
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        self.wait_for_display()

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_hides_masks_and_shortens(
        self, mocked_fetch, mocked_status, mocked_capabilities
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.open()

        self.check_hiding(self.open)
        self.check_threshold()
        self.check_masking(self.open)
        self.check_short()
        self.check_borrows(self.open)
        self.check_flash(self.open)
        self.assertEqual(self.javascript_errors(), [])


class DynamicDisplayChoicesTest(MoneyPageMixin, DisplayChoicesMixin, FunctionalTest):
    """The dynamic design, for an Intro reader whose choices follow the account."""

    def open(self):
        self.open_address()
        self.wait_for_display()

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_hides_masks_and_the_account_remembers(
        self, mocked_fetch, mocked_status, mocked_capabilities
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        email = "sam-display@example.com"
        self.sign_in(email, INTRO, "dynamic")
        self.record_javascript_errors()
        self.open()

        self.check_hiding(self.open)
        self.check_threshold()
        self.check_masking(self.open)
        self.check_short()
        self.check_borrows(self.open)
        self.check_flash(self.open)

        # Hidden on this device, saved to the account, back on a fresh browser.
        asset_id = self.hide_first_asset()
        profile = get_user_model().objects.get(username=email).profile
        self.wait_until(
            lambda: asset_id
            in (profile.__class__.objects.get(pk=profile.pk).display_choices or {}).get(
                "hidden", []
            ),
            timeout=10,
        )
        self.browser.execute_script("localStorage.removeItem('hiddenassets');")
        self.open()
        self.wait_until(lambda: self.row_hidden(asset_id), timeout=10)
        self.assertEqual(self.javascript_errors(), [])
