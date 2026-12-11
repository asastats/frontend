"""Functional tests for the tax-export form's currency and format.

The engine is patched: the page asks it for the export's status, and the form
starts the export through it (the real calls are in
`integration_tests/test_export_integration.py`).
"""

import time
import uuid
from unittest import mock

from django.contrib.auth import get_user_model
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from core.models import ExportReport

from .base import COOKIE_SEED_URL, FunctionalTest

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"


class ExportPageMixin:
    """Patched engine calls and the form helpers both export tests use."""

    def setUp(self):
        super().setUp()
        patches = [
            mock.patch("core.context_processors.fetch_capabilities"),
            mock.patch("core.views.check_export_status"),
            mock.patch("core.helpers._start_export"),
        ]
        capabilities, self.status, self.start = [patch.start() for patch in patches]
        for patch in patches:
            self.addCleanup(patch.stop)
        capabilities.return_value = {"permission": 100}
        self.status.return_value = {}

    def _log_in(self, fiat):
        cookie = self.create_session_cookie(
            username="export@example.com", password="top_secret", permission=100
        )
        user = get_user_model().objects.get(username="export@example.com")
        user.profile.fiat = fiat
        user.profile.save()
        self.browser.get(self.server_url + COOKIE_SEED_URL)
        self.browser.add_cookie(cookie)

    def _open(self):
        self.browser.get(f"{self.server_url}/export/{ADDRESS}/")
        return self.find_elem_by_id("process_form")

    def _submit(self):
        """Press Process and wait for the export to be started, at most ten seconds."""
        self.find_elem_by_id("process").click()
        deadline = time.time() + 10
        while not self.start.called and time.time() < deadline:
            time.sleep(0.1)
        self.start.assert_called_once()
        return self.start.call_args.args[2]


class ExportPageCurrencyTest(ExportPageMixin, FunctionalTest):
    """The CSV's currency and format: said on the form, sent with the export."""

    def test_a_signed_out_reader_is_asked_to_sign_in(self):
        self.browser.get(f"{self.server_url}/export/{ADDRESS}/")
        self.wait_until(lambda: "/accounts/login/" in self.browser.current_url, 10)
        self.assertEqual(self.browser.find_elements(By.ID, "process_form"), [])

    def test_a_dollar_reader_is_told_usd(self):
        self._log_in("USD")
        form = self._open()
        self.assertIn("Worth amounts in USD.", form.text)

    def test_a_euro_reader_is_told_eur(self):
        self._log_in("EUR")
        form = self._open()
        self.assertIn("Worth amounts in EUR, converted from USD", form.text)

    def test_a_euro_reader_starts_the_export_in_eur(self):
        self._log_in("EUR")
        self._open()
        self.assertEqual(self._submit().get("fiat"), "EUR")

    def test_a_dollar_reader_starts_the_export_as_before(self):
        self._log_in("USD")
        self._open()
        self.assertNotIn("fiat", self._submit())

    def test_a_reader_starts_a_cointracking_export(self):
        self._log_in("USD")
        form = self._open()
        self.assertIn("choose UTC as the time zone", form.text)
        form.find_element(By.CSS_SELECTOR, 'input[value="cointracking"]').click()
        self.assertEqual(self._submit().get("provider"), "cointracking")

    def test_a_reader_groups_small_rows_per_month(self):
        self._log_in("USD")
        form = self._open()
        self.assertIn("Group small rows", form.text)
        Select(self.find_elem_by_id("id_group")).select_by_value("month")
        self.assertEqual(self._submit().get("group"), "month")

    def test_no_grouping_is_the_default(self):
        self._log_in("USD")
        self._open()
        self.assertEqual(self._submit().get("group"), "none")


class ExportPageCancelTest(ExportPageMixin, FunctionalTest):
    """The processing screen shows the chosen options and cancels the export (#1063)."""

    PROCESSING = {
        "processing_tax": True,
        "options": {
            "provider": "koinly",
            "use_mve": True,
            "non_zero": False,
            "group": "month",
        },
    }

    def setUp(self):
        super().setUp()
        patch = mock.patch("core.views.cancel_export")
        self.cancel = patch.start()
        self.addCleanup(patch.stop)
        self.status.return_value = self.PROCESSING
        self._log_in("USD")

    def _open_processing(self):
        self.browser.get(f"{self.server_url}/export/{ADDRESS}/")
        return self.find_elem_by_id("cancel")

    def test_a_reader_sees_the_options_while_it_is_processing(self):
        self._open_processing()
        options = self.find_elem_by_id("export-options").text
        self.assertIn("Group small rows: Per month", options)
        self.assertIn("Format: Koinly", options)

    def _after_cancel(self, status, cancelled):
        """The engine's answer to Cancel; the status changes only once it is asked."""

        def cancel(url_value):
            self.status.return_value = status
            return cancelled

        self.cancel.side_effect = cancel

    def test_a_reader_cancels_and_gets_the_form_back(self):
        self._after_cancel({}, True)
        button = self._open_processing()
        button.click()
        self.find_elem_by_id("process_form")
        self.cancel.assert_called_once_with(ADDRESS)
        self.assertNotIn("could not be cancelled", self.browser.page_source)

    def test_a_cancel_that_comes_too_late_is_explained(self):
        self._after_cancel({"tax_report": "report.csv"}, False)
        button = self._open_processing()
        button.click()
        self.wait_until(lambda: "could not be cancelled" in self.browser.page_source, 10)
        self.cancel.assert_called_once_with(ADDRESS)


class ReportsPageTest(ExportPageMixin, FunctionalTest):
    """The reader's list of started exports, downloaded and deleted there."""

    def setUp(self):
        super().setUp()
        patches = [
            mock.patch("core.exportreports.client.export_run"),
            mock.patch("core.signals.delete_export_run"),
        ]
        self.run_state, self.delete = [patch.start() for patch in patches]
        for patch in patches:
            self.addCleanup(patch.stop)
        self.run_state.return_value = {"state": "processing"}

    def _ready(self):
        self.run_state.return_value = {
            "state": "ready",
            "report": f"koinly_7_{ADDRESS}",
            "first": "2023-01-05",
            "last": "2024-03-02",
        }
        self.browser.get(f"{self.server_url}/export/{ADDRESS}/")

    def test_a_started_export_is_listed_then_ready_then_deleted(self):
        self.start.return_value = {"processing_tax": True, "run": str(uuid.uuid4())}
        self._log_in("USD")
        self._open()
        self._submit()
        self.browser.get(f"{self.server_url}/export/{ADDRESS}/")
        row = self.browser.find_element(By.CSS_SELECTOR, "li.report")
        self.assertIn("Being processed", row.text)
        self.assertEqual(row.find_elements(By.TAG_NAME, "button"), [])

        self._ready()
        row = self.browser.find_element(By.CSS_SELECTOR, "li.report")
        self.assertIn("Transactions from 2023-01-05 to 2024-03-02", row.text)
        # the statement first: the browser stops a download without it
        row.find_element(By.NAME, "download").click()
        self.assertTrue(self.browser.find_elements(By.CSS_SELECTOR, "input:invalid"))

        self.browser.find_element(By.NAME, "delete").click()
        self.wait_until(lambda: not self.browser.find_elements(By.ID, "reports"), 10)
        self.find_elem_by_id("process_form")
        self.delete.assert_called_once()

    def test_a_reader_starts_a_report_of_only_the_new_transactions(self):
        earlier = str(uuid.uuid4())
        self.start.return_value = {"processing_tax": True, "run": earlier}
        self._log_in("USD")
        self._open()
        self._submit()
        self._ready()
        self.assertEqual(self.browser.find_elements(By.NAME, "continue"), [])

        # the engine says whether a report can be continued when it becomes ready
        ExportReport.objects.update(continues=True)
        self.browser.refresh()
        self.start.return_value = {"processing_tax": True, "run": str(uuid.uuid4())}
        self.run_state.return_value = {"state": "processing"}
        # without the agreement, which only a download needs
        self.browser.find_element(By.NAME, "continue").click()
        self.wait_until(
            lambda: len(self.browser.find_elements(By.CSS_SELECTOR, "li.report")) == 2, 10
        )
        self.assertEqual(self.start.call_args.kwargs["since"], earlier)
        row = self.browser.find_element(By.CSS_SELECTOR, "li.report")
        self.assertIn("Only new transactions: Yes", row.text)

    def test_the_list_fits_a_phone(self):
        self.start.return_value = {"processing_tax": True, "run": str(uuid.uuid4())}
        self._log_in("USD")
        self._open()
        self._submit()
        ExportReport.objects.update(continues=True)
        try:
            for width in (360, 1280):
                self.browser.set_window_size(width, 900)
                self._ready()
                ExportReport.objects.update(continues=True)
                self.browser.refresh()
                inner, whole = self.browser.execute_script(
                    "return [window.innerWidth, document.documentElement.scrollWidth]"
                )
                self.assertLessEqual(whole, inner)
                for name in ("download", "continue", "delete"):
                    box = self.browser.find_element(By.NAME, name).rect
                    self.assertGreaterEqual(box["x"], 0)
                    self.assertLessEqual(box["x"] + box["width"], inner)
        finally:
            self.browser.set_window_size(1280, 1024)
