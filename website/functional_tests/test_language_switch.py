"""Functional tests for choosing the site's language."""

import json
import uuid
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import translation
from django.utils.translation import gettext, pgettext
from selenium.webdriver.common.by import By

from core.models import ExportReport
from languages.models import TranslationReport

from .base import COOKIE_SEED_URL, FunctionalTest

USERNAME = "languages@example.com"
SAMPLE_PATH = (
    Path(__file__).parents[1] / "utils" / "tests" / "sample_serialized_540A5.json"
)
ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ADDRESSES = f"{ADDRESS} VW55KZ3NF4GDOWI7IPWLGZDFWNXWKSRD5PETRLDABZVU5XPKRJJRK3CBSU"
BUNDLE = "540A5D8CEC896E073F9170AF0A962503E69147CF"


class LanguagePages(FunctionalTest):
    """Opening pages and choosing their language in the footer."""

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


class LanguageSwitchTest(LanguagePages):
    """The footer's languages, for a visitor and for a signed-in reader."""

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


class TranslatedPagesTest(LanguagePages):
    """Texts that stayed English on a translated page until 2026-12-22."""

    def setUp(self):
        super().setUp()
        self.payload = json.loads(SAMPLE_PATH.read_text())
        self.payload["account_info"]["online"] = True
        for target, value in (
            ("core.views.check_export_status", {}),
            ("core.views.fetch_and_serialize_account", self.payload),
            ("core.views.check_pnl_state", {}),
            ("core.views.bundle_and_addresses_from_path", (BUNDLE, ADDRESSES)),
            ("core.views.check_bundle_addresses", ADDRESSES),
            ("core.views.check_forbidden_addresses", None),
        ):
            patcher = mock.patch(target, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def croatian(self, text, context=None):
        """Return the catalogue's Croatian for `text`, which has to differ from it."""
        with translation.override("hr"):
            translated = pgettext(context, text) if context else gettext(text)
        self.assertNotEqual(translated, text)
        return translated

    def values(self, selector, name):
        """Return property or attribute `name` of all elements `selector` finds."""
        return self.browser.execute_script(
            "var name = arguments[1];"
            "return [].map.call(document.querySelectorAll(arguments[0]), (each) =>"
            "  (name in each ? each[name] : each.getAttribute(name) || '').trim());",
            selector,
            name,
        )

    def test_the_plans(self):
        self.open("/subscriptions/")
        self.choose("hr")

        buttons = self.values("a.btn-primary", "textContent")
        subscribe = self.croatian("Subscribe", "subscription plan")
        self.assertEqual(buttons.count(subscribe), 4)
        self.assertIn(self.croatian("Start", "start using the site"), buttons)
        self.assertIn(self.croatian("Menu"), self.values("header nav", "ariaLabel"))

    def test_an_address_and_a_bundle(self):
        self.sign_in()
        for path, online in (
            (f"/{ADDRESS}", "This address takes part in Algorand consensus"),
            (f"/{BUNDLE}", "One or more addresses take part in Algorand consensus"),
        ):
            with self.subTest(path=path):
                self.open(path)
                self.choose("hr")

                titles = self.values("[title]", "title")
                self.assertIn(self.croatian(online), titles)
                self.assertIn(self.croatian("Create and download CSV file"), titles)
                link = self.croatian("%(market)s link to NFT") % {"market": "Shufl"}
                self.assertIn(link, titles)
                text = " ".join(self.values("body", "textContent")[0].split())
                self.assertIn(self.croatian("Listed on") + " Shufl", text)
                self.choose("en")

    def test_the_tax_reports(self):
        self.sign_in()
        ExportReport.objects.create(
            profile=self.profile(),
            run=uuid.uuid4(),
            value=ADDRESS,
            state=ExportReport.READY,
        )
        self.open(f"/export/{ADDRESS}/")
        self.choose("hr")

        text = self.find_elem_by_id("reports").text
        for wanted in (
            self.croatian(
                "If a report has an error, or your tax software will not import it,"
                " please tell us on GitHub or in our community channels. Suggested"
                " fixes and other feedback are welcome too."
            ),
            self.croatian("Open a GitHub issue"),
            self.croatian("%(channel)s on Discord") % {"channel": "#tax-report"},
        ):
            self.assertIn(wanted, text)
        self.assertIn(
            self.croatian("Not implemented yet"), self.values("[data-tip]", "data-tip")
        )
