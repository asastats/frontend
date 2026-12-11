"""Functional tests for a reader's own NFT groups on the address page."""

import json
import os
from unittest import mock

from django.core.cache import cache
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from widgets.inhouse.nftgroups.models import NftGroupSet

from .base import COOKIE_SEED_URL, TESTING_ADDRESS, FunctionalTest

SAMPLE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "utils",
    "tests",
    "sample_serialized_540A5.json",
)
INTRO = SUBSCRIPTION_TIER_PERMISSIONS["Intro"]
#: A collection of the sample with two NFTs, and one with a single NFT.
PAIR, SINGLE = "AlgoBloks", "Totally Average Cats"
CARD = 'details[data-collection-name="{}"]'
BLOCK = "[data-nftgroups]"
GROUP = '[data-nftgroups-group="{}"]'


def _sample_payload():
    """The captured payload, its collections numbered as the engine numbers them."""
    with open(SAMPLE_PATH) as sample_file:
        payload = json.load(sample_file)
    # first, so that neither is folded under "show more"
    payload["nftcollections"].sort(key=lambda each: each["name"] not in (PAIR, SINGLE))
    for index, collection in enumerate(payload["nftcollections"], start=1):
        collection["id"] = index
    return payload


class NftGroupsTest(FunctionalTest):
    """Making, opening, changing and deleting groups; where they are kept."""

    def setUp(self):
        super().setUp()
        cache.clear()
        self.collections = {
            each["name"]: each for each in _sample_payload()["nftcollections"]
        }
        for target, options in (
            ("core.context_processors.fetch_capabilities", {"return_value": {}}),
            ("core.views.check_export_status", {"return_value": {}}),
            ("core.views.fetch_and_serialize_account", {"side_effect": self._account}),
            ("core.views.fetch_collection_items", {"side_effect": self._items}),
            (
                "widgets.inhouse.nftgroups.views.fetch_collection_items",
                {"side_effect": self._items},
            ),
        ):
            patcher = mock.patch(target, **options)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.record_javascript_errors()

    def _account(self, *args, **kwargs):
        return _sample_payload()

    def _items(self, page, name, addresses):
        return self.collections[name]

    def sign_in(self, permission):
        cookie = self.create_session_cookie(
            username="groups@example.com", password="top_secret", permission=permission
        )
        self.browser.get(self.server_url + COOKIE_SEED_URL)
        self.browser.add_cookie(cookie)

    def open_page(self):
        self.browser.get(f"{self.server_url}/{TESTING_ADDRESS}")
        self.wait_until(
            lambda: self.browser.execute_script(
                "return !!(window.NftGroups && window.NftGroups.state());"
            )
        )

    def ids(self, collection):
        return [row["nft"]["id"] for row in self.collections[collection]["nfts"]]

    def chooser(self, collection, nft=None):
        """Open `collection` and return its "add to a group" choice, or one NFT's."""
        self.browser.execute_script(
            "document.querySelector(arguments[0]).open = true;", CARD.format(collection)
        )
        if nft is None:
            css = f"{CARD.format(collection)} > [data-nftgroups-all]"
        else:
            css = f'{CARD.format(collection)} [id="{nft}"] [data-nftgroups-add]'
        self.wait_until(lambda: self.browser.find_elements(By.CSS_SELECTOR, css))
        return css

    def add(self, group, collection, nft=None, new=False):
        css = self.chooser(collection, nft)

        def choose():
            choice = self.browser.find_element(By.CSS_SELECTOR, css)
            Select(choice).select_by_value("__new__" if new else group)
            return True

        # the choices are drawn again when a collection or the account answers
        self.wait_until(choose)
        if new:
            WebDriverWait(self.browser, 5).until(EC.alert_is_present())
            prompt = Alert(self.browser)
            prompt.send_keys(group)
            prompt.accept()

    def labels(self):
        return self.browser.execute_script(
            "return [].map.call(document.querySelectorAll("
            "  '[data-nftgroups-group] > summary'),"
            "  function (s) { return s.textContent; });"
        )

    def wait_labels(self, *labels):
        self.wait_until(lambda: self.labels() == list(labels))

    def open_group(self, name):
        self.browser.execute_script(
            "var g = document.querySelector(arguments[0]); g.open = true;"
            "g.scrollIntoView({block: 'center'});",
            GROUP.format(name),
        )

    def shown(self, name):
        """Return the ids of the NFTs an open group shows."""
        found = self.browser.find_elements(
            By.CSS_SELECTOR, f"{GROUP.format(name)} [data-nft-id]"
        )
        return [int(each.get_attribute("data-nft-id")) for each in found]

    def test_a_visitor_makes_a_group_and_it_is_there_after_a_reload(self):
        self.open_page()
        cat = self.ids(SINGLE)[0]

        self.add("Favourites", SINGLE, cat, new=True)
        self.wait_labels("Favourites (1)")
        self.add("Favourites", PAIR, self.ids(PAIR)[0])
        self.wait_labels("Favourites (2)")
        self.assertIn("kept in this browser", self.find_elem_by_css(f"{BLOCK} > p").text)

        self.open_page()

        self.wait_labels("Favourites (2)")
        self.open_group("Favourites")
        self.wait_until(lambda: self.shown("Favourites") == [cat, self.ids(PAIR)[0]])
        self.assertEqual(NftGroupSet.objects.count(), 0)
        self.assertEqual(self.javascript_errors(), [])

    def test_the_same_nft_is_added_once(self):
        self.open_page()
        cat = self.ids(SINGLE)[0]
        self.add("Favourites", SINGLE, cat, new=True)
        self.wait_labels("Favourites (1)")

        self.add("Favourites", SINGLE, cat)

        self.wait_labels("Favourites (1)")

    def test_a_whole_collection_then_one_nft_taken_out(self):
        self.open_page()
        first, second = self.ids(PAIR)

        self.add("Blocks", PAIR, new=True)
        self.wait_labels(f"Blocks (all of {PAIR})")
        self.open_group("Blocks")
        self.wait_until(lambda: self.shown("Blocks") == [first, second])

        self.find_elem_by_css(f'[data-nftgroups-remove="{first}"]').click()

        self.wait_labels("Blocks (1)")
        self.wait_until(lambda: self.shown("Blocks") == [second])

    def test_a_group_is_deleted_only_when_confirmed(self):
        self.open_page()
        self.add("Favourites", SINGLE, self.ids(SINGLE)[0], new=True)
        self.wait_labels("Favourites (1)")
        self.open_group("Favourites")

        for accept, left in ((False, ["Favourites (1)"]), (True, [])):
            self.find_elem_by_css('[data-nftgroups-delete="Favourites"]').click()
            WebDriverWait(self.browser, 5).until(EC.alert_is_present())
            alert = Alert(self.browser)
            alert.accept() if accept else alert.dismiss()
            self.wait_labels(*left)

        self.assertFalse(self.find_elem_by_css(BLOCK).is_displayed())
        self.open_page()
        self.wait_labels()

    def test_a_group_that_cannot_be_loaded_says_so(self):
        self.open_page()
        self.add("Favourites", SINGLE, self.ids(SINGLE)[0], new=True)
        self.wait_labels("Favourites (1)")
        self.browser.execute_script(
            "window.fetch = function () { return Promise.reject('down'); };"
        )

        self.open_group("Favourites")

        self.wait_until(
            lambda: "could not be loaded"
            in self.find_elem_by_css(GROUP.format("Favourites")).text
        )

    def test_the_lowest_tier_keeps_groups_on_the_account(self):
        self.sign_in(INTRO)
        self.open_page()
        cat = self.ids(SINGLE)[0]
        self.wait_until(
            lambda: self.browser.execute_script("return window.NftGroups.state().sync;")
        )
        self.add("Favourites", SINGLE, cat, new=True)
        self.wait_until(lambda: NftGroupSet.objects.count() == 1)
        saved = NftGroupSet.objects.get()
        self.assertEqual(saved.page, TESTING_ADDRESS)
        self.assertEqual(
            saved.groups,
            [{"name": "Favourites", "items": [{"c": SINGLE, "id": cat}]}],
        )

        # another browser: nothing stored in it
        self.browser.execute_script("window.localStorage.clear();")
        self.open_page()
        self.wait_labels("Favourites (1)")

    def test_below_the_lowest_tier_groups_stay_in_the_browser(self):
        self.sign_in(INTRO - 1)
        self.open_page()

        self.add("Favourites", SINGLE, self.ids(SINGLE)[0], new=True)

        self.wait_labels("Favourites (1)")
        self.assertEqual(NftGroupSet.objects.count(), 0)
