"""Integration tests for the CSV export flow.

**The two classes marked ``HEAVY`` run only with ``HEAVY_EXPORTS=1``**: they process a
report, so they need a huey process. The rest only reads. How to run them without the
tasks waiting in the user's own queue: docs/logbook.md (2026-12-11).

Why the flow is worth covering at all: it is the only stateful conversation the
website has with the backend, and it spans four endpoints that no test touches
today --

* ``POST   /api/v2/exports/``                 via :func:`api.client.start_export`
* ``GET    /api/v2/exports/<bundle>/status/`` via :func:`api.client.export_status`
* ``GET    /api/v2/exports/<bundle>/download/`` via :func:`api.client.download_export`
* ``DELETE /api/v2/exports/<bundle>/``        via :func:`api.client.reset_export`

-- and the backend runs the work through huey, so a huey process must be up or
the status never leaves ``processing_tax``. That is a real prerequisite, not an
incidental one: without it these tests fail by timing out, which looks like
slowness rather than a missing service.

The lifecycle test mutates backend state, so it resets the export in
``tearDown`` whether or not it passed. A left-behind archive would make the
next run start from the finished state and skip the part being tested.
"""

import csv
import os
import time
import uuid
import zipfile
from io import BytesIO

import pytest
from django.contrib.auth.models import User
from django.test import TestCase

from api.client import (
    BackendError,
    delete_export_run,
    download_export,
    download_export_run,
    export_run,
    export_status,
    reset_export,
    start_export,
)
from core.models import ExportReport

HEAVY = pytest.mark.skipif(
    not os.environ.get("HEAVY_EXPORTS"),
    reason="processes a report: needs Huey, set HEAVY_EXPORTS=1",
)

#: An address with almost no transaction history -- the cheapest thing that
#: still produces a real report. Tax processing walks the whole history, so
#: the addresses used elsewhere in these tests are far too expensive here.
TINY_ADDRESS = "STATSEJBVP7OTEF6R3XKSXEXGFXC62USSJQ6BQKILMHLX4GBDB2C5SNVBM"

#: How long to wait for huey to finish before giving up, in seconds.
EXPORT_DEADLINE = 600

#: Gap between status polls. Long enough not to hammer the backend while it is
#: doing the actual work.
POLL_INTERVAL = 5


def _wait_for_report(address, deadline=EXPORT_DEADLINE):
    """Poll until a report exists, and return the final status.

    :param address: address the export was started for
    :type address: str
    :param deadline: seconds to wait before giving up
    :type deadline: int
    :return: dict
    """
    started = time.time()
    status = export_status(address)
    while time.time() - started < deadline:
        if status.get("tax_report"):
            return status
        time.sleep(POLL_INTERVAL)
        status = export_status(address)
    return status


def _sign_in(client):
    """Sign `client` in as a reader without a tier, whom one address is open to."""
    client.force_login(User.objects.create(username="export"))


class ExportPageTest(TestCase):
    """Testing class for the export page itself.

    Reads export status and renders. No processing is started.
    """

    def setUp(self):
        _sign_in(self.client)

    def test_integration_export_page_renders_for_an_address(self):
        response = self.client.get(f"/export/{TINY_ADDRESS}/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "export.html")

    def test_integration_export_page_prepares_its_tax_context(self):
        """`prepare_tax_context` is what the template's URLs are built from."""
        response = self.client.get(f"/export/{TINY_ADDRESS}/")

        self.assertEqual(response.context["url_value"], TINY_ADDRESS)
        self.assertEqual(
            response.context["address"],
            [TINY_ADDRESS],
            "the page prepared a different address list than the url asked "
            "for, so the form would enqueue the wrong account",
        )

    def test_integration_export_page_names_the_csv_currency(self):
        response = self.client.get(f"/export/{TINY_ADDRESS}/")

        self.assertEqual(response.context["export_fiat"], "USD")
        self.assertContains(response, "Worth amounts in USD.")

    def test_integration_export_status_answers_for_an_unprocessed_address(self):
        """The status endpoint must answer even with nothing to report.

        A missing export is a normal state, not an error -- the page asks
        before anything has ever been started.
        """
        status = export_status(TINY_ADDRESS)

        self.assertIsInstance(
            status,
            dict,
            f"status endpoint returned {type(status).__name__}: {status!r}",
        )


    def test_integration_export_run_the_engine_does_not_know_failed(self):
        run = uuid.uuid4()
        self.assertEqual(export_run(TINY_ADDRESS, run), {"state": "failed"})
        self.assertEqual(delete_export_run(TINY_ADDRESS, run), {"deleted": True})

    def test_integration_export_refuses_a_bad_reader_or_earlier_run(self):
        """None of these may start a report."""
        unknown = str(uuid.uuid4())
        for extra in (
            {"reader": "../x"},
            {"reader": 1, "since": "x"},
            {"reader": 1, "since": unknown},
            {"since": unknown},
        ):
            with self.subTest(extra), self.assertRaises(BackendError) as caught:
                start_export(TINY_ADDRESS, TINY_ADDRESS, **extra)
            self.assertEqual(caught.exception.status_code, 400)


@HEAVY
class ExportInEurTest(TestCase):
    """The same export with ``fiat`` EUR: its worth amounts say EUR."""

    def tearDown(self):
        try:
            reset_export(TINY_ADDRESS)
        except Exception:  # noqa: BLE001 - teardown must not mask a failure
            pass

    def test_integration_export_in_eur(self):
        reset_export(TINY_ADDRESS)
        start_export(TINY_ADDRESS, TINY_ADDRESS, {"fiat": "EUR"})
        status = _wait_for_report(TINY_ADDRESS)
        self.assertTrue(status.get("tax_report"), f"no report: {status!r}")

        with zipfile.ZipFile(BytesIO(download_export(TINY_ADDRESS))) as archive:
            name = next(name for name in archive.namelist() if name.endswith(".csv"))
            rows = list(csv.DictReader(archive.read(name).decode().splitlines()))

        currencies = {row["Net Worth Currency"] for row in rows} - {""}
        self.assertIn("EUR", currencies, f"no EUR worth amount in {name}")


@HEAVY
class ExportLifecycleTest(TestCase):
    """Testing class for the full start -> finish -> download -> reset cycle.

    One ordered test rather than four, because each step depends on the state
    the previous one left behind; split across tests they would either repeat
    the expensive processing or depend on execution order.
    """

    def tearDown(self):
        # Always clean up: a finished archive left on the backend would make
        # the next run start from the download state and never exercise
        # processing at all.
        try:
            reset_export(TINY_ADDRESS)
        except Exception:  # noqa: BLE001 - teardown must not mask a failure
            pass

    def test_integration_export_runs_end_to_end(self):
        reset_export(TINY_ADDRESS)

        with self.subTest("start"):
            run = start_export(TINY_ADDRESS, TINY_ADDRESS)["run"]
            self.addCleanup(delete_export_run, TINY_ADDRESS, run)
            status = export_status(TINY_ADDRESS)
            self.assertTrue(
                status.get("processing_tax") or status.get("tax_report"),
                "the backend reported neither processing nor a finished "
                f"report just after the job was enqueued: {status!r}. If this "
                "stays empty, huey is probably not running.",
            )

        with self.subTest("finish"):
            status = _wait_for_report(TINY_ADDRESS)
            self.assertTrue(
                status.get("tax_report"),
                f"no report after {EXPORT_DEADLINE}s: {status!r}. Either the "
                "budget is too small for this hardware, or huey is not "
                "consuming the queue.",
            )

        report = export_status(TINY_ADDRESS)["tax_report"]

        with self.subTest("the run is kept for the reports page"):
            kept = export_run(TINY_ADDRESS, run)
            self.assertEqual((kept["state"], kept["report"]), ("ready", report))
            self.assertLessEqual(kept["first"], kept["last"])
            self.assertEqual(
                download_export_run(TINY_ADDRESS, run), download_export(TINY_ADDRESS)
            )

        with self.subTest("report name is addressable"):
            # export_download splits the name on "_" and expects three parts,
            # using the last as the bundle value. A name shaped otherwise
            # redirects the user to the index with no explanation.
            parts = report.split("_")
            self.assertEqual(
                len(parts),
                3,
                f"report name {report!r} does not split into three parts, so "
                "core.views.export_download would redirect to the index "
                "instead of serving it",
            )
            self.assertEqual(parts[-1], TINY_ADDRESS)

        with self.subTest("download"):
            content = download_export(TINY_ADDRESS)
            self.assertTrue(content, "the download returned no bytes")
            self.assertTrue(
                zipfile.is_zipfile(BytesIO(content)),
                "the download is not a zip archive, though the view serves it "
                "as application/zip",
            )
            with zipfile.ZipFile(BytesIO(content)) as archive:
                names = archive.namelist()
            self.assertTrue(names, "the archive is empty")
            self.assertTrue(
                any(name.endswith(".csv") for name in names),
                f"the archive holds no CSV file: {names}",
            )

        with self.subTest("page offers the download once ready"):
            _sign_in(self.client)
            response = self.client.get(f"/export/{TINY_ADDRESS}/")
            self.assertEqual(
                response.context.get("earlier_report"),
                report,
                "the page does not offer the finished report",
            )

        with self.subTest("reset"):
            reset_export(TINY_ADDRESS)
            status = export_status(TINY_ADDRESS)
            self.assertFalse(
                status.get("tax_report"),
                f"the report survived a reset: {status!r}. The refresh button "
                "on the page would then hand back the stale archive.",
            )


@HEAVY
class OnlyNewTransactionsTest(TestCase):
    """A full report started on the export page, then one of only what came after it."""

    PAGE = f"/export/{TINY_ADDRESS}/"

    def setUp(self):
        _sign_in(self.client)
        reset_export(TINY_ADDRESS)
        self.addCleanup(reset_export, TINY_ADDRESS)

    def _press(self, data):
        """Post `data` to the page and return the report it started, once finished."""
        known = list(ExportReport.objects.values_list("pk", flat=True))
        self.assertRedirects(
            self.client.post(self.PAGE, data), self.PAGE, fetch_redirect_response=False
        )
        report = ExportReport.objects.exclude(pk__in=known).get()
        self.addCleanup(delete_export_run, TINY_ADDRESS, report.run)
        deadline = time.time() + EXPORT_DEADLINE
        while time.time() < deadline:
            # the page asks the engine, as a reader's reload does
            response = self.client.get(self.PAGE)
            report.refresh_from_db()
            if report.state != ExportReport.PROCESSING:
                break
            time.sleep(POLL_INTERVAL)
        self.assertEqual(report.state, ExportReport.READY)
        return report, response

    def _rows(self, report):
        response = self.client.post(
            self.PAGE, {"download": report.pk, "agree": "on"}, follow=True
        )
        with zipfile.ZipFile(BytesIO(response.content)) as archive:
            name = next(name for name in archive.namelist() if name.endswith(".csv"))
            return list(csv.DictReader(archive.read(name).decode().splitlines()))

    def test_integration_only_new_transactions(self):
        full, response = self._press({"provider": "koinly", "group": "none"})
        self.assertTrue(full.continues, "the engine keeps no cutoffs: an old engine?")
        self.assertContains(response, f'name="continue" value="{full.pk}"')
        self.assertIs(export_status(TINY_ADDRESS).get("personal"), True)
        # the report is in the list, so it is not shown as an earlier one too
        self.assertIsNone(response.context["earlier_report"])
        rows = self._rows(full)
        self.assertTrue(rows)

        new, response = self._press({"continue": full.pk})
        self.assertEqual(new.options["since"], str(full.run))
        self.assertTrue(new.continues)
        self.assertContains(response, "Only new transactions: Yes")
        # the address is quiet, but may have had a transaction in between
        last = max(row["Date"] for row in rows)
        new_rows = self._rows(new)
        self.assertTrue(all(row["Date"] >= last for row in new_rows), new_rows)
        ids = {row["TxHash"] for row in rows}
        self.assertFalse(ids & {row["TxHash"] for row in new_rows})
        if not new_rows:
            self.assertContains(response, "No new transactions since")

        # a full report once more: every token keeps its name
        again, _ = self._press({"provider": "koinly", "group": "none"})
        self.assertEqual(self._rows(again)[: len(rows)], rows)
