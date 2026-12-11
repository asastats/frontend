"""Testing the CSV reports page, its model and the download of a kept report."""

import uuid
from datetime import date

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from api.client import BackendError
from core.exportpermissions import largest_export
from core.helpers import own_export_status, start_export
from core.models import BundleName, ExportReport
from utils.constants.tax import TAX_REPORTS_KEPT
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
NAME = f"koinly_7_{ADDRESS}"
PAGE = "/profile/reports/"
READY = {
    "state": "ready",
    "report": NAME,
    "analysis": {"errors": 0, "locked": []},
    "rows": 3,
    "first": "2023-01-05",
    "last": "2024-03-02",
}


@pytest.fixture(autouse=True)
def engine(mocker):
    """Stand in for the engine; return its calls."""
    calls = mocker.Mock()
    calls.run.return_value = {"state": "processing"}
    calls.download.return_value = b"kept"
    mocker.patch("core.views_reports.client.export_run", calls.run)
    mocker.patch("core.signals.delete_export_run", calls.delete)
    mocker.patch("core.views.download_export_run", calls.download)
    mocker.patch("core.views.download_export", calls.newest)
    calls.status.return_value = {}
    mocker.patch("core.views_reports.check_export_status", calls.status)
    calls.start.return_value = {"run": str(uuid.uuid4())}
    mocker.patch("core.helpers._start_export", calls.start)
    return calls


def _user(name="reader"):
    return User.objects.create(username=name)


def _report(user, **kwargs):
    fields = {"run": uuid.uuid4(), "value": ADDRESS, "options": {"provider": "koinly"}}
    return ExportReport.objects.create(profile=user.profile, **{**fields, **kwargs})


@pytest.fixture
def reader(client, db):
    """Return the signed-in reader."""
    user = _user()
    client.force_login(user)
    return user


def _ready(user, **kwargs):
    return _report(user, state="ready", name=NAME, **kwargs)


class TestExportReport:
    """Testing class for :py:class:`core.models.ExportReport`."""

    def test_start_keeps_the_newest_only(self, reader, engine):
        other = _report(_user("other"))
        runs = [uuid.uuid4() for _ in range(TAX_REPORTS_KEPT + 2)]
        for run in runs:
            ExportReport.start(reader.profile, run, ADDRESS, {})
        kept = [r.run for r in reader.profile.exportreport_set.all()]
        assert kept == runs[:1:-1]
        assert [c.args for c in engine.delete.call_args_list] == [
            (ADDRESS, run) for run in runs[:2]
        ]
        assert ExportReport.objects.filter(pk=other.pk).exists()

    def test_update_from_a_ready_run(self, reader):
        report = _report(reader)
        report.update_from(READY)
        report.refresh_from_db()
        assert (report.state, report.name) == ("ready", NAME)
        assert (report.first, report.last) == (date(2023, 1, 5), date(2024, 3, 2))
        assert report.incomplete is False
        assert report.continues is False

    def test_update_from_a_run_that_can_be_continued(self, reader):
        report = _report(reader)
        report.update_from({**READY, "continues": True})
        report.refresh_from_db()
        assert report.continues is True

    @pytest.mark.parametrize("analysis", [{"errors": 2}, {"file_error": [ADDRESS]}])
    def test_update_from_a_run_with_errors(self, reader, analysis):
        report = _report(reader)
        report.update_from({**READY, "analysis": analysis})
        assert report.incomplete is True

    @pytest.mark.parametrize("answer", [{}, {"state": "x"}, {"state": "processing"}])
    def test_update_from_changes_nothing(self, reader, mocker, answer):
        report = _report(reader)
        save = mocker.patch.object(report, "save")
        report.update_from(answer)
        save.assert_not_called()

    def test_deleting_the_account_deletes_the_archives(self, reader, engine):
        report = _report(reader)
        reader.delete()
        engine.delete.assert_called_once_with(ADDRESS, report.run)

    def test_deleting_survives_an_engine_that_is_away(self, reader, engine):
        engine.delete.side_effect = BackendError("away")
        _report(reader).delete()
        assert not ExportReport.objects.exists()


@pytest.mark.django_db
class TestStartExport:
    """Testing class for the row :py:func:`core.helpers.start_export` adds."""

    def _start(self, rf, user, mocker, answer):
        mocker.patch("core.helpers._start_export", return_value=answer)
        mocker.patch("core.helpers._send_enqueued_messages")
        request = rf.post("/")
        request.user = user
        return start_export(ADDRESS, ADDRESS, request, provider="koinly", use_mve=True)

    def test_a_started_export_is_listed(self, rf, mocker):
        user, run = _user(), str(uuid.uuid4())
        answer = {"processing_tax": True, "run": run}
        assert self._start(rf, user, mocker, answer) == answer
        report = user.profile.exportreport_set.get()
        assert (str(report.run), report.value) == (run, ADDRESS)
        assert report.options == {"provider": "koinly", "use_mve": True}

    def test_an_engine_without_runs_lists_nothing(self, rf, mocker):
        self._start(rf, _user(), mocker, {"processing_tax": True})
        assert not ExportReport.objects.exists()


class TestProfileReportsView:
    """Testing class for the reports page."""

    def test_url(self):
        assert reverse("profile_reports") == PAGE

    @pytest.mark.django_db
    @pytest.mark.parametrize("method", ["get", "post"])
    def test_a_signed_out_reader_is_sent_to_sign_in(self, client, method):
        response = getattr(client, method)(PAGE)
        assert response["Location"].startswith("/accounts/login/")

    def test_an_empty_list(self, client, reader):
        content = client.get(PAGE).content.decode()
        assert 'id="no-reports"' in content
        assert 'aria-current="page">CSV reports' in content

    def test_only_the_readers_own(self, client, reader):
        mine, theirs = _ready(reader), _ready(_user("other"))
        content = client.get(PAGE).content.decode()
        assert f'name="download" value="{mine.pk}"' in content
        assert f'value="{theirs.pk}"' not in content

    def test_a_finished_run_becomes_ready(self, client, reader, engine):
        report = _report(reader)
        engine.run.return_value = READY
        content = client.get(PAGE).content.decode()
        engine.run.assert_called_once_with(ADDRESS, report.run)
        assert "Transactions from 2023-01-05 to 2024-03-02" in content
        assert f'name="download" value="{report.pk}"' in content
        client.get(PAGE)
        engine.run.assert_called_once()

    def test_a_processing_run_has_no_buttons(self, client, reader):
        _report(reader)
        content = client.get(PAGE).content.decode()
        assert 'data-state="processing"' in content
        assert 'name="download"' not in content and 'name="delete"' not in content

    @pytest.mark.parametrize("state", ["failed", "cancelled"])
    def test_a_run_that_made_nothing_can_only_be_deleted(self, client, reader, state):
        _report(reader, state=state)
        content = client.get(PAGE).content.decode()
        assert 'name="download"' not in content and 'name="delete"' in content

    def test_an_engine_that_is_away_is_asked_once(self, client, reader, engine):
        for _ in range(3):
            _report(reader)
        engine.run.side_effect = BackendError("away")
        assert client.get(PAGE).status_code == 200
        engine.run.assert_called_once()

    def test_a_named_bundle_shows_its_name(self, client, reader):
        BundleName.objects.bulk_create(
            [BundleName(profile=reader.profile, name="Savings", bundle="B" * 40)]
        )
        _ready(reader, value="B" * 40)
        assert ">Savings</a>" in client.get(PAGE).content.decode()

    def test_delete(self, client, reader, engine):
        report = _ready(reader)
        response = client.post(PAGE, {"delete": report.pk})
        assert response["Location"] == PAGE
        assert not ExportReport.objects.exists()
        engine.delete.assert_called_once_with(ADDRESS, report.run)

    @pytest.mark.parametrize("what", ["delete", "download"])
    def test_anothers_report_is_not_found(self, client, reader, engine, what):
        report = _ready(_user("other"))
        response = client.post(PAGE, {what: report.pk, "agree": "on"})
        assert response.status_code == 404
        assert ExportReport.objects.exists()
        engine.delete.assert_not_called()

    @pytest.mark.parametrize("pk", ["", "x", "-1", "²", "9" * 30, "0"])
    def test_a_malformed_id_is_not_found(self, client, reader, pk):
        assert client.post(PAGE, {"delete": pk}).status_code == 404

    def test_download_needs_the_agreement(self, client, reader, engine):
        report = _ready(reader)
        response = client.post(PAGE, {"download": report.pk}, follow=True)
        assert b"Accept the agreement statement" in response.content
        engine.download.assert_not_called()

    def test_download_of_a_report_not_ready(self, client, reader):
        report = _report(reader)
        data = {"download": report.pk, "agree": "on"}
        assert client.post(PAGE, data).status_code == 404

    def test_download(self, client, reader, engine):
        report = _ready(reader)
        data = {"download": report.pk, "agree": "on"}
        response = client.post(PAGE, data, follow=True)
        assert response.content == b"kept"
        assert f'filename="{NAME}.zip"' in response["Content-Disposition"]
        engine.download.assert_called_once_with(ADDRESS, report.run)
        engine.newest.assert_not_called()


class TestContinue:
    """Testing class for the "Only new transactions" button."""

    OPTIONS = {"provider": "koinly", "fiat": "EUR", "group": "month"}

    def _earlier(self, user, **kwargs):
        options = {**self.OPTIONS, "since": str(uuid.uuid4())}
        return _ready(user, **{"continues": True, "options": options, **kwargs})

    def test_button(self, client, reader):
        report, old = self._earlier(reader), _ready(reader)
        content = client.get(PAGE).content.decode()
        assert f'name="continue" value="{report.pk}"' in content
        assert f'name="continue" value="{old.pk}"' not in content
        assert 'id="only-new"' in content

    def test_no_button_for_reports_made_before(self, client, reader):
        _ready(reader)
        content = client.get(PAGE).content.decode()
        assert 'name="continue"' not in content and 'id="only-new"' not in content

    def test_starts_with_the_earlier_reports_options(self, client, reader, engine):
        report = self._earlier(reader)
        response = client.post(PAGE, {"continue": report.pk})
        assert response["Location"] == PAGE
        engine.start.assert_called_once_with(
            ADDRESS,
            ADDRESS,
            self.OPTIONS,
            reader=reader.profile.pk,
            since=str(report.run),
        )
        new = reader.profile.exportreport_set.first()
        assert str(new.run) == engine.start.return_value["run"]
        assert new.options == {**self.OPTIONS, "since": str(report.run)}
        content = client.get(PAGE).content.decode()
        assert "Only new transactions: Yes" in content

    def test_of_a_bundle(self, client, reader, engine, mocker):
        mocker.patch(
            "core.views_reports.check_bundle_addresses", return_value=f"{ADDRESS} B"
        )
        mocker.patch("core.views_reports._export_refused", return_value=None)
        report = self._earlier(reader, value="B" * 40)
        client.post(PAGE, {"continue": report.pk})
        assert engine.start.call_args.args[:2] == ("B" * 40, f"{ADDRESS} B")

    @pytest.mark.parametrize(
        "kwargs", [{"continues": False}, {"state": "processing"}, {"state": "failed"}]
    )
    def test_a_report_that_cannot_be_continued(self, client, reader, engine, kwargs):
        report = _report(reader, **{"state": "ready", "continues": True, **kwargs})
        assert client.post(PAGE, {"continue": report.pk}).status_code == 404
        engine.start.assert_not_called()

    def test_anothers_report(self, client, reader, engine):
        report = self._earlier(_user("other"))
        assert client.post(PAGE, {"continue": report.pk}).status_code == 404
        engine.start.assert_not_called()

    def test_a_reader_who_may_not_export(self, client, reader, engine, settings):
        settings.EXPORT_TIERS_ADDRESSES_LIMIT = {"free": 0}
        report = self._earlier(reader)
        response = client.post(PAGE, {"continue": report.pk})
        assert response["Location"] == reverse("subscriptions")
        engine.start.assert_not_called()

    def test_not_while_another_is_processing(self, client, reader, engine):
        engine.status.return_value = {"processing_tax": True}
        report = self._earlier(reader)
        response = client.post(PAGE, {"continue": report.pk}, follow=True)
        assert b"already being processed" in response.content
        engine.start.assert_not_called()

    def test_an_engine_that_refuses(self, client, reader, engine):
        engine.start.side_effect = BackendError("400")
        report = self._earlier(reader)
        response = client.post(PAGE, {"continue": report.pk}, follow=True)
        assert b"could not be started" in response.content
        assert b"enqueued" not in response.content
        assert ExportReport.objects.count() == 1

    def test_nothing_new(self, client, reader):
        self._earlier(reader)
        assert "No new transactions since" in client.get(PAGE).content.decode()


@pytest.mark.django_db
class TestOwnExportStatus:
    """Testing class for :py:func:`core.helpers.own_export_status`."""

    def _status(self, run, **kwargs):
        return {"personal": True, "tax_report": NAME, "task_id": str(run), **kwargs}

    def test_the_readers_own(self):
        user = _user()
        run = _ready(user).run
        returned = own_export_status(self._status(run), user)
        assert (returned["tax_report"], returned["own_run"]) == (NAME, str(run))

    def test_anothers_is_hidden(self):
        run = _ready(_user("other")).run
        status = self._status(run, analysis_tax={}, options={}, downloaded=True)
        returned = own_export_status(status, _user())
        assert returned == {"personal": True, "task_id": str(run)}

    @pytest.mark.parametrize(
        "status",
        [
            {},
            {"tax_report": NAME, "task_id": "x"},
            {"personal": False, "tax_report": NAME},
            {"personal": True, "processing_tax": True, "task_id": "cancelled:x"},
        ],
    )
    def test_anything_else_is_unchanged(self, status):
        assert own_export_status(status, _user()) == status

    def test_the_export_page_offers_its_form_instead(self, client, mocker):
        status = mocker.patch("core.views.check_export_status")
        user = _user()
        client.force_login(user)
        status.return_value = self._status(uuid.uuid4())
        page = client.get(f"/export/{ADDRESS}/").content.decode()
        assert 'id="process_form"' in page and 'id="download_form"' not in page

    @pytest.mark.parametrize("state", ["form", "processing", "finished"])
    def test_the_export_page_links_the_reports(self, client, mocker, state):
        status = mocker.patch("core.views.check_export_status")
        status.return_value = {
            "form": {},
            "processing": {"processing_tax": True},
            "finished": {"tax_report": NAME},
        }[state]
        client.force_login(_user())
        page = client.get(f"/export/{ADDRESS}/").content.decode()
        assert page.count(f'id="all-reports" href="{PAGE}"') == 1

    def test_the_export_page_downloads_the_readers_own_run(self, client, mocker):
        status = mocker.patch("core.views.check_export_status")
        user = _user()
        client.force_login(user)
        run = _ready(user).run
        status.return_value = self._status(run)
        data = {"download": "1", "agree": "on"}
        response = client.post(f"/export/{ADDRESS}/", data)
        assert response["Location"].endswith(f"?report={NAME}&run={run}")


class TestExportDownloadRun:
    """Testing class for :py:func:`core.views.export_download` with a run."""

    def _get(self, client, run, value=ADDRESS):
        query = {"report": f"koinly_7_{value}", "run": run}
        return client.get(reverse("export_download"), query)

    def test_anothers_run_is_not_found(self, client, reader, engine):
        report = _ready(_user("other"))
        assert self._get(client, report.run).status_code == 404
        engine.download.assert_not_called()

    def test_the_run_must_be_of_the_named_account(self, client, reader, engine):
        report = _ready(reader)
        assert self._get(client, report.run, "B" * 58).status_code == 404
        engine.download.assert_not_called()

    @pytest.mark.parametrize("run", ["", "x", "../x", "\0"])
    def test_a_malformed_run_is_not_found(self, client, reader, engine, run):
        assert self._get(client, run).status_code == 404
        engine.download.assert_not_called()

    def test_a_reader_who_may_not_export_is_turned_away(
        self, client, reader, engine, settings
    ):
        settings.EXPORT_TIERS_ADDRESSES_LIMIT = {"free": 0}
        report = _ready(reader)
        assert self._get(client, report.run)["Location"] == reverse("subscriptions")
        engine.download.assert_not_called()


class TestLargestExport:
    """Testing class for :py:func:`core.exportpermissions.largest_export`."""

    @pytest.mark.parametrize(
        "tier,size",
        [
            (None, 5),
            ("Intro", 6),
            ("Asastatser", 7),
            ("Professional", 8),
            ("Cluster", 10),
        ],
    )
    def test_by_tier(self, tier, size):
        permission = SUBSCRIPTION_TIER_PERMISSIONS[tier] if tier else 0
        assert largest_export(permission) == size

    def test_none(self, settings):
        settings.EXPORT_TIERS_ADDRESSES_LIMIT = {}
        assert largest_export(0) == 0
