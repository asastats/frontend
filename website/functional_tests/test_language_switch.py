"""Functional tests for choosing the site's language."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from selenium.webdriver.common.by import By

from languages.models import TranslationReport

from .base import COOKIE_SEED_URL, FunctionalTest

USERNAME = "languages@example.com"


class LanguageSwitchTest(FunctionalTest):
    """The footer's languages, for a visitor and for a signed-in reader."""

    def setUp(self):
        super().setUp()
        cache.clear()
        patcher = mock.patch(
            "core.context_processors.fetch_capabilities", return_value={"permission": 0}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.record_javascript_errors()

    def open(self, path):
        self.browser.get(self.server_url + path)

    def sign_in(self):
        cookie = self.create_session_cookie(username=USERNAME, password="top_secret")
        self.open(COOKIE_SEED_URL)
        self.browser.add_cookie(cookie)

    def profile(self):
        return get_user_model().objects.get(username=USERNAME).profile

    def choose(self, code, suffix=""):
        button = self.find_elem_by_id(f"id-language{suffix}-{code}")
        # under the sticky parts of the page otherwise
        self.browser.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", button
        )
        button.click()
        self.wait_until(lambda: self.language() == code)

    def language(self):
        return self.browser.execute_script(
            "return document.documentElement.lang.toLowerCase();"
        )

    def path(self):
        return self.browser.execute_script("return location.pathname;")

    def test_a_visitor_changes_the_language_and_changes_it_back(self):
        self.open("/faq/")
        self.assertEqual(self.language(), "en")
        english = self.find_elem_by_tag("h1").text

        self.choose("hr")

        self.assertEqual(self.path(), "/faq/")
        self.assertNotEqual(self.find_elem_by_tag("h1").text, english)
        marked = self.browser.find_elements(
            By.CSS_SELECTOR, "#id-language-switch [aria-current]"
        )
        self.assertEqual(
            [each.get_attribute("id") for each in marked], ["id-language-hr"]
        )

        # it holds on the next page, scripts' own texts included
        self.open("/about/")
        self.assertEqual(self.language(), "hr")
        self.assertEqual(
            self.browser.execute_script("return gettext('Delete group');")
            != "Delete group",
            True,
        )

        self.choose("en")
        self.open("/faq/")
        self.assertEqual(self.find_elem_by_tag("h1").text, english)
        self.assertEqual(self.javascript_errors(), [])

    def test_every_language_can_be_chosen(self):
        self.open("/about/")
        codes = self.browser.execute_script(
            "return [].map.call(document.querySelectorAll("
            "  '#id-language-switch button'), function (b) { return b.value; });"
        )
        self.assertEqual(len(codes), 16)
        for code in codes:
            with self.subTest(language=code):
                self.choose(code)
                self.assertEqual(self.path(), "/about/")

    def test_one_readers_language_is_not_the_next_readers(self):
        """Pages are cached: an entry in Croatian must not reach an English reader."""
        self.open("/about/")
        self.choose("hr")
        self.browser.delete_all_cookies()

        self.open("/about/")

        self.assertEqual(self.language(), "en")

    def test_a_signed_in_readers_choice_is_kept_on_the_account(self):
        self.sign_in()
        self.open("/home/")
        self.choose("de")
        self.assertEqual(self.profile().language, "de")

        # another browser: the session, and no language cookie
        self.browser.delete_cookie("django_language")
        self.open("/home/")
        self.assertEqual(self.language(), "de")

    def test_the_language_is_chosen_in_the_settings_too(self):
        self.sign_in()
        self.open("/profile/settings/")
        self.choose("fr", suffix="-settings")

        self.assertEqual(self.path(), "/profile/settings/")
        self.assertEqual(self.profile().language, "fr")

    def test_a_reader_reports_a_wrong_translation(self):
        self.sign_in()
        self.open("/faq/")
        self.assertEqual(self.browser.find_elements(By.ID, "id-report-translation"), [])
        self.choose("hr")

        link = self.find_elem_by_id("id-report-translation")
        self.browser.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", link
        )
        link.click()
        self.find_elem_by_id("id_note").send_keys("The second heading.")
        self.find_elem_by_id("id-send-report").click()

        self.wait_until(lambda: self.path() == "/faq/")
        report = TranslationReport.objects.get()
        self.assertEqual(
            (report.page, report.language, report.note, report.reporter.username),
            ("/faq/", "hr", "The second heading.", USERNAME),
        )
