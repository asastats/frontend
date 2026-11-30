"""Functional tests for the "Applications" section, both designs (#27, #15).

The engine call is mocked; the request from the page to `/optins/<value>/<i>/`
is real.
"""

from unittest import mock

from django.core.cache import cache
from selenium.webdriver.common.by import By

from .base import FunctionalTest
from .test_address_dynamic_page import (
    ADDRESS,
    INTRO,
    MoneyPageMixin,
    _sample_payload,
)

ENGINE_OPTINS = {
    "address": ADDRESS,
    "round": 70000000,
    "apps": [
        {
            "id": 233725850,
            "provider": "yieldly",
            "name": "Yieldly stake",
            "minimum": 728000,
            "deleted": False,
            "action": "close",
            "why": "nothing staked and no rewards left",
        },
        {
            "id": 12345,
            "provider": None,
            "name": None,
            "minimum": 150000,
            "deleted": False,
            "action": None,
            "why": "not an app ASA Stats knows",
        },
    ],
    "minimum": 878000,
    "recoverable": 728000,
}


class OptinsMixin:
    """Opening the "Applications" section and reading it."""

    def open_optins(self):
        self.wait_until(
            lambda: self.browser.execute_script(
                "return document.documentElement.hasAttribute('data-optins-bound');"
            ),
            timeout=30,
        )
        self.browser.execute_script(
            "var s = document.getElementById('optins');"
            "s.scrollIntoView(); s.querySelector('summary').click();"
        )
        self.wait_until(
            lambda: self.browser.find_element(By.ID, "optins").get_attribute(
                "data-optins-state"
            )
            == "done",
            timeout=10,
        )
        return self.browser.find_element(By.ID, "optins")


class ClassicOptinsTest(OptinsMixin, FunctionalTest):
    """Design 1, signed out: the section asks the reader to sign in."""

    def setUp(self):
        super().setUp()
        cache.clear()

    @mock.patch("api.client.account_optins", return_value=ENGINE_OPTINS)
    @mock.patch("api.staking.client.asset_staking", return_value={"options": []})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_reader_opens_applications_and_is_asked_to_sign_in(
        self, mocked_fetch, mocked_status, mocked_capabilities, _staking, mocked_optins
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": 0}
        self.record_javascript_errors()
        self.browser.get(f"{self.server_url}/{ADDRESS}")
        section = self.open_optins()
        self.assertIn("Sign in to see the apps", section.text)
        mocked_optins.assert_not_called()
        self.assertEqual(self.javascript_errors(), [])


class DynamicOptinsTest(MoneyPageMixin, OptinsMixin, FunctionalTest):
    """The dynamic design, signed in: the opt-ins and their totals."""

    @mock.patch("api.client.account_optins", return_value=ENGINE_OPTINS)
    @mock.patch("api.staking.client.asset_staking", return_value={"options": []})
    @mock.patch("core.context_processors.fetch_capabilities")
    @mock.patch("core.views.check_export_status")
    @mock.patch("core.views.fetch_and_serialize_account")
    def test_a_subscriber_opens_applications_and_sees_the_opt_ins(
        self, mocked_fetch, mocked_status, mocked_capabilities, _staking, mocked_optins
    ):
        mocked_fetch.return_value = _sample_payload()
        mocked_status.return_value = {}
        mocked_capabilities.return_value = {"permission": INTRO}
        self.sign_in("sam-optins@example.com", INTRO, "dynamic")
        self.record_javascript_errors()
        self.open_address()
        section = self.open_optins()
        text = section.text
        self.assertIn("Yieldly stake", text)
        self.assertIn("#233725850", text)
        self.assertIn("Unknown app", text)
        self.assertIn("can be left", text)
        self.assertIn("2 apps, 0.878 ALGO locked, 0.728 ALGO can be recovered", text)
        mocked_optins.assert_called_once_with(ADDRESS)
        self.assertEqual(self.javascript_errors(), [])
