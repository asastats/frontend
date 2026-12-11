"""Functional tests for the watchlist (#21, #22): profile page and address page.

The engine calls are mocked; the page's requests to `/watchlist/...` are real.
"""

from unittest import mock

from django.contrib.auth import get_user_model
from selenium.webdriver.common.by import By

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    INTRO,
    MoneyPageMixin,
    _sample_payload,
)

USDC = {"id": 31566704, "unit": "USDC", "name": "USDC", "verified": True}
VIEWS = "core.views_watchlist"


def _latest(ids, quote):
    return [{"asset_id": asset_id, "price": 4.25} for asset_id in ids]


def _candles(asset_id, params):
    return {"candles": [], "as_of": 1_800_000_000}


@mock.patch(f"{VIEWS}.cached_candles", side_effect=_candles)
@mock.patch(f"{VIEWS}.client.prices_latest", side_effect=_latest)
@mock.patch(f"{VIEWS}.client.fetch_asset_matches", return_value=[USDC])
class WatchlistTest(MoneyPageMixin, FunctionalTest):
    """A reader adds an asset on the profile page and finds it on an address page."""

    def rows(self):
        return self.browser.find_elements(By.CSS_SELECTOR, "#watchlist details.witem")

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_watches_an_asset_they_do_not_hold(
        self, mocked_fetch, mocked_status, mocked_capabilities, *_engine
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("wally-watch@example.com", INTRO, "dynamic")
        self.record_javascript_errors()

        # The profile section has a Watchlist tab, empty at first.
        self.browser.get(f"{self.server_url}/profile/watchlist/")
        section = self.wait_until(
            lambda: self.browser.find_element(By.ID, "watchlist").is_displayed()
            and self.browser.find_element(By.ID, "watchlist")
        )
        self.assertIn("Nothing watched yet", section.text)
        self.assertIn("(0 of 25)", section.text)

        # She searches by unit and picks USDC.
        query = section.find_element(By.CSS_SELECTOR, "[data-watchlist-query]")
        query.send_keys("usd")

        def pick():
            # slow typing searches more than once, and each search redraws the matches
            match = section.find_element(By.CSS_SELECTOR, "[data-watch-add]")
            if not match.is_displayed() or "USDC #31566704" not in match.text:
                return False
            match.click()
            return True

        self.wait_until(pick)
        self.wait_until(lambda: len(self.rows()) == 1)
        row = self.rows()[0]
        self.assertIn("USDC", row.text)
        self.assertIn("4.25 ALGO", row.text)
        self.assertIn("(1 of 25)", section.text)
        profile = get_user_model().objects.get(username="wally-watch@example.com").profile
        self.assertEqual(profile.watchlist[0]["id"], USDC["id"])

        # Her address page shows the same list under its assets.
        self.open_address()
        self.wait_until(
            lambda: self.browser.find_element(By.ID, "watchlist").is_displayed()
        )
        self.wait_until(lambda: len(self.rows()) == 1)
        self.assertIn("4.25 ALGO", self.rows()[0].text)

        # She removes it again.
        self.browser.execute_script(
            "document.querySelector('#watchlist details.witem').open = true;"
        )
        self.rows()[0].find_element(By.CSS_SELECTOR, "[data-watch-remove]").click()
        self.wait_until(lambda: len(self.rows()) == 0)
        profile.refresh_from_db()
        self.assertEqual(profile.watchlist, [])
        self.assertEqual(self.javascript_errors(), [])

    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_an_anonymous_reader_sees_no_watchlist(
        self, mocked_fetch, mocked_status, mocked_capabilities, *_engine
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        # Wait for the answer, not only the binding: the section could show after.
        self.wait_until(
            lambda: self.browser.execute_script(
                "return performance.getEntriesByType('resource').some(function (e) {"
                "  return e.name.indexOf('/watchlist/assets/') > 0 && e.responseEnd > 0;"
                "});"
            ),
            timeout=30,
        )
        section = self.browser.find_element(By.ID, "watchlist")
        self.assertFalse(section.is_displayed())
        self.assertEqual(self.javascript_errors(), [])
