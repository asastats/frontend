"""Functional tests for the top holders page (#26, #28) and its bundle button (#20).

The engine calls are mocked; the page's requests to `/holders/...` are real.
"""

from unittest import mock

from django.contrib.auth import get_user_model
from selenium.webdriver.common.by import By

from core.models import BundleName
from core.tests.test_views_holders import FakeRedis
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

from .base import FunctionalTest
from .test_address_dynamic_page import INTRO, MoneyPageMixin, _sample_payload

ASSET = 393537671
HOLDER1 = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
HOLDER2 = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
PROFESSIONAL = SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
VIEWS = "core.views_holders"
READY = {
    "state": "ready",
    "asset_id": ASSET,
    "unit": "ASASTATS",
    "name": "ASA Stats Token",
    "decimals": 0,
    "circulating": 1000,
    "resolved": 900,
    "candidates": 12,
    "unread": 0,
    "run_at": 1764547200,
    "reserve": None,
    "burned": 0,
    "holders": [
        {"address": HOLDER1, "amount": 600, "wallet": 100, "liquidity": 500, "other": 0},
        {"address": HOLDER2, "amount": 300, "wallet": 300, "liquidity": 0, "other": 0},
    ],
    "contracts": [],
}


#: One in-memory quota store per test, so a day's count never leaks between runs.
_QUOTA = {}


def _quota():
    return _QUOTA.setdefault("store", FakeRedis())


@mock.patch(f"{VIEWS}.redis_instance", side_effect=_quota)
@mock.patch("core.context_processors.fetch_capabilities", return_value={})
@mock.patch(f"{VIEWS}.queue_asset_holders", return_value={"state": "queued"})
@mock.patch(f"{VIEWS}.asset_holders")
class HoldersPageTest(MoneyPageMixin, FunctionalTest):
    """A Professional reader runs an asset's top holders and saves them as a bundle."""

    def setUp(self):
        super().setUp()
        _QUOTA.clear()

    def note(self):
        return self.browser.find_element(By.CSS_SELECTOR, "[data-holders-note]")

    def open_holders(self):
        self.browser.get(f"{self.server_url}/holders/{ASSET}/")
        self.wait_until(lambda: self.note().get_attribute("textContent") != "Loading…")

    def test_an_intro_reader_is_told_about_the_tiers(self, mocked_holders, *_):
        mocked_holders.return_value = READY
        self.sign_in("holly-intro@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_holders()
        self.assertIn(
            "Professional and Cluster", self.note().get_attribute("textContent")
        )
        mocked_holders.assert_not_called()
        self.assertEqual(self.javascript_errors(), [])

    @mock.patch("core.views.check_export_status", return_value={})
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_runs_the_holders_and_makes_a_bundle(
        self, mocked_fetch, _status, mocked_holders, mocked_queue, *_
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_holders.return_value = {"state": "none"}
        self.sign_in("holly-pro@example.com", PROFESSIONAL, "dynamic")
        self.record_javascript_errors()

        # Nobody has run this asset; the run button is offered with the day's allowance.
        self.open_holders()
        self.assertIn("this week", self.note().get_attribute("textContent"))
        runs = self.browser.find_element(By.CSS_SELECTOR, "[data-holders-runs-left]")
        self.assertEqual(runs.get_attribute("textContent"), "3 new assets left today")
        button = self.browser.find_element(By.CSS_SELECTOR, "[data-holders-run-button]")
        self.assertTrue(button.is_displayed())

        # She runs it; the page says it is working and one run is used.
        button.click()
        self.wait_until(lambda: "Finding" in self.note().get_attribute("textContent"))
        mocked_queue.assert_called_once_with(ASSET)
        self.assertEqual(runs.get_attribute("textContent"), "2 new assets left today")

        # Later the run is stored; on a reload the table is there.
        mocked_holders.return_value = READY
        self.open_holders()
        rows = self.browser.find_elements(By.CSS_SELECTOR, "[data-holders-rows] tr")
        self.assertEqual(len(rows), 2)
        self.assertIn(HOLDER1, rows[0].get_attribute("textContent"))
        self.assertIn("60.00%", rows[0].get_attribute("textContent"))
        heading = self.browser.find_element(By.CSS_SELECTOR, "[data-holders-asset]")
        self.assertEqual(heading.get_attribute("textContent"), f"ASASTATS #{ASSET}")

        # She saves the holders as a bundle and lands on it (a name redirects to its hash).
        self.browser.find_element(By.CSS_SELECTOR, "[data-holders-bundle-button]").click()
        profile = get_user_model().objects.get(username="holly-pro@example.com").profile
        self.wait_until(lambda: BundleName.objects.filter(profile=profile).exists(), 10)
        bundlename = BundleName.objects.get(profile=profile)
        self.assertEqual(bundlename.name, f"top-holders-{ASSET}")
        self.assertEqual(bundlename.addresses, f"{HOLDER1} {HOLDER2}")
        self.wait_until(
            lambda: self.browser.current_url.endswith(f"/{bundlename.bundle}"), 10
        )
        self.assertEqual(self.javascript_errors(), [])


COMETA = 1200689207
VAULT = 3656084807
ESCROW = 3700000001
STAKER = "DZJR7GV6Q74AFL4LOOL6ZCPH3DCHN23KY7K3ISWU2NDMYNNLOQ2D7QISZ4"
CONTRACTS = [
    # the engine's flag decides; runs stored before it carry none
    {
        "address": "C" * 58,
        "kind": "app",
        "app": COMETA,
        "provider": "cometa",
        "amount": 500,
        "stakers": True,
    },
    {
        "address": "V" * 58,
        "kind": "app",
        "app": VAULT,
        "provider": "pact vault",
        "amount": 400,
        "stakers": False,
    },
    {
        "address": "E" * 58,
        "kind": "app",
        "app": ESCROW,
        "provider": "pact escrow",
        "amount": 30,
    },
    {
        "address": "O" * 58,
        "kind": "app",
        "app": 751347943,
        "provider": "yieldly",
        "amount": 20,
    },
    {"address": "P" * 58, "kind": "pool", "lp_tokens": [3684485531], "amount": 10},
]
STAKERS = {
    **READY,
    "asset_id": ASSET,
    "circulating": 4291999,
    "resolved": 4291999,
    "candidates": 209,
    "app": {"id": COMETA, "provider": "cometa", "cut": False},
    "holders": [
        {
            "address": STAKER,
            "amount": 2085088,
            "wallet": 0,
            "liquidity": 0,
            "other": 2085088,
        }
    ],
}


@mock.patch(f"{VIEWS}.redis_instance", side_effect=_quota)
@mock.patch("core.context_processors.fetch_capabilities", return_value={})
@mock.patch(f"{VIEWS}.queue_asset_holders", return_value={"state": "queued"})
@mock.patch(f"{VIEWS}.asset_holders")
class HoldersStakersTest(MoneyPageMixin, FunctionalTest):
    """The contracts list links staking apps to their stakers, and an app's page ranks them (#1464, #1465)."""

    def setUp(self):
        super().setUp()
        _QUOTA.clear()

    def note(self):
        return self.browser.find_element(By.CSS_SELECTOR, "[data-holders-note]")

    def part(self, name):
        return self.browser.find_element(By.CSS_SELECTOR, f"[data-holders-{name}]")

    def test_a_reader_follows_a_stakers_link_to_the_app_s_stakers(
        self, mocked_holders, *_
    ):
        runs = {ASSET: {**READY, "contracts": CONTRACTS}, COMETA: STAKERS}
        mocked_holders.side_effect = lambda asset_id: runs[asset_id]
        self.sign_in("holly-pro@example.com", PROFESSIONAL, "dynamic")
        self.record_javascript_errors()

        # The asset's run lists five contracts; only the staking apps link to their stakers.
        self.browser.get(f"{self.server_url}/holders/{ASSET}/")
        self.wait_until(lambda: self.note().get_attribute("textContent") != "Loading…")
        self.assertEqual(self.part("contracts-count").get_attribute("textContent"), "(5)")
        self.part("contracts").find_element(By.TAG_NAME, "summary").click()
        links = {
            row.find_element(
                By.CSS_SELECTOR, "[data-contract-address]"
            ).text: row.find_element(By.CSS_SELECTOR, "[data-contract-stakers]")
            for row in self.browser.find_elements(
                By.CSS_SELECTOR, "[data-holders-contract-rows] li"
            )
        }
        shown = {address[0] for address, link in links.items() if link.is_displayed()}
        # Cometa by its flag, old Yieldly by the old rule; not the vault, the escrow or the pool
        self.assertEqual(shown, {"C", "O"})
        cometa = links["C" * 58]
        self.assertTrue(cometa.get_attribute("href").endswith(f"/holders/{COMETA}/"))

        # The Cometa link opens the app's stakers.
        cometa.click()
        self.wait_until(lambda: self.browser.current_url.endswith(f"/holders/{COMETA}/"))
        self.wait_until(lambda: self.note().get_attribute("textContent") != "Loading…")
        self.assertEqual(self.part("title").get_attribute("textContent"), "Top stakers")
        self.assertEqual(
            self.part("asset").get_attribute("textContent"),
            f"cometa app {COMETA} · ASASTATS",
        )
        self.assertEqual(
            self.part("circulating-label").get_attribute("textContent"), "Staked"
        )
        rows = self.browser.find_elements(By.CSS_SELECTOR, "[data-holders-rows] tr")
        self.assertEqual(len(rows), 1)
        self.assertIn(STAKER, rows[0].get_attribute("textContent"))
        self.assertIn("48.58%", rows[0].get_attribute("textContent"))
        self.assertTrue(self.part("contracts").get_attribute("hidden") is not None)
        self.assertEqual(self.javascript_errors(), [])

    def test_an_app_with_no_stakers_says_so(self, mocked_holders, *_):
        mocked_holders.return_value = {**STAKERS, "holders": [], "resolved": 0}
        self.sign_in("holly-pro@example.com", PROFESSIONAL, "dynamic")
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/holders/{COMETA}/")
        self.wait_until(lambda: self.note().get_attribute("textContent") != "Loading…")
        self.assertEqual(self.note().get_attribute("textContent"), "No stakers found.")
        self.assertFalse(self.part("bundle-button").is_displayed())
        self.assertEqual(self.javascript_errors(), [])
