"""The reader's CSV reports on the export page: every export they started, kept by run.

asastats/channel#1479. Reasons and the engine's side: docs/logbook.md (2026-12-11).
"""

import logging
from urllib.parse import urlencode

from django.contrib import messages
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse
from django.utils.translation import gettext

from api import client
from core.exportpermissions import largest_export
from core.forms import ExportForm
from core.helpers import continue_export
from core.models import BundleName, ExportReport
from utils.constants.tax import (
    TAX_REPORTS_AGREE_ERROR,
    TAX_REPORTS_KEPT,
    TAX_REPORTS_PROCESSING_ERROR,
    TAX_REPORTS_START_ERROR,
)

logger = logging.getLogger(__name__)

#: The page's buttons; the value of each is the report's id.
ACTIONS = ("delete", "download", "continue")
#: The id of the report made before reports were listed.
EARLIER = "earlier"


def export_url(value):
    """Return the URL of the export page of `value`.

    :param value: address or bundle hash
    :type value: str
    :return: str
    """
    name = "export_bundle" if len(value) < 51 else "export_address"
    return reverse(name, args=[value])


def _download_url(**query):
    return reverse("export_download") + "?" + urlencode(query)


def refresh(reports):
    """Ask the engine about each of `reports` still processing and save its answer.

    :param reports: the reader's reports
    :type reports: list
    """
    for report in reports:
        if report.state != ExportReport.PROCESSING:
            continue
        try:
            report.update_from(client.export_run(report.value, report.run))
        except client.BackendError as error:
            # one wait for an engine that is away, not one per report
            logger.warning("CSV reports: the engine refused or failed: %s", error)
            return


def earlier_report(status, profile):
    """Return the file name of a finished report that is in no reader's list, or None.

    Reports made before 2026-12-11 are in none. One of another reader's is not shown:
    its LP token names are theirs (docs/logbook.md).

    :param status: the engine's status of the export
    :type status: dict
    :param profile: the reader's profile
    :type profile: :class:`core.models.Profile`
    :return: str or None
    """
    report = status.get("tax_report")
    if not report or status.get("personal") is True:
        return None
    run = str(status.get("task_id"))
    listed = profile.exportreport_set.values_list("run", flat=True)
    return None if run in [str(own) for own in listed] else report


def _other_reports(profile, value):
    """Return the reader's other accounts with reports, as dicts of `url` and `name`.

    :param profile: the reader's profile
    :type profile: :class:`core.models.Profile`
    :param value: the page's own address or bundle hash
    :type value: str
    :return: list
    """
    reports = profile.exportreport_set.exclude(value=value).order_by("value")
    values = list(reports.values_list("value", flat=True).distinct())
    names = {}
    if values:
        names = dict(
            BundleName.objects.filter(profile=profile, bundle__in=values).values_list(
                "bundle", "name"
            )
        )
    return [
        {"url": export_url(value), "value": value, "name": names.get(value, "")}
        for value in values
    ]


def reports_context(profile, value, status):
    """Return the context of the export page's list of reports.

    :param profile: the reader's profile
    :type profile: :class:`core.models.Profile`
    :param value: address or bundle hash
    :type value: str
    :param status: the engine's status of the export
    :type status: dict
    :return: dict
    """
    reports = list(profile.exportreport_set.filter(value=value))
    refresh(reports)
    for report in reports:
        report.chosen_options = ExportForm.chosen_options(report.options)
    return {
        "reports": reports,
        "can_continue": any(
            report.state == ExportReport.READY and report.continues for report in reports
        ),
        "earlier_report": earlier_report(status, profile),
        "other_reports": _other_reports(profile, value),
        "reports_kept": TAX_REPORTS_KEPT,
        "largest_export": largest_export(profile.permission),
    }


def report_action(request, value, addresses, status):
    """Do what the pressed button of a report in the list says.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param value: address or bundle hash of the page
    :type value: str
    :param addresses: public Algorand addresses separated by spaces
    :type addresses: str
    :param status: the engine's status of the export
    :type status: dict
    :return: :class:`django.http.HttpResponseRedirect`
    """
    action = next(name for name in ACTIONS if request.POST.get(name))
    pk = request.POST[action]
    page = export_url(value)
    profile = request.user.profile
    earlier = earlier_report(status, profile) if pk == EARLIER else None
    report = None
    if not earlier:
        if not (pk.isascii() and pk.isdigit() and len(pk) < 19):
            raise Http404
        report = profile.exportreport_set.filter(pk=pk, value=value).first()
        if report is None:
            raise Http404

    if action == "download":
        if report and report.state != ExportReport.READY:
            raise Http404
        if not request.POST.get("agree"):
            messages.error(request, gettext(TAX_REPORTS_AGREE_ERROR))
            return HttpResponseRedirect(page)
        if earlier:
            return HttpResponseRedirect(_download_url(report=earlier))
        return HttpResponseRedirect(_download_url(report=report.name, run=report.run))

    if report is None:
        raise Http404

    if action == "delete":
        report.delete()
        return HttpResponseRedirect(page + "#reports")

    if report.state != ExportReport.READY or not report.continues:
        raise Http404
    _continue(request, report, addresses, status)
    return HttpResponseRedirect(page)


def _continue(request, report, addresses, status):
    """Start a report of the transactions after `report`.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param report: the reader's earlier report
    :type report: :class:`core.models.ExportReport`
    :param addresses: public Algorand addresses separated by spaces
    :type addresses: str
    :param status: the engine's status of the export
    :type status: dict
    """
    try:
        if status.get("processing_tax"):
            messages.warning(request, gettext(TAX_REPORTS_PROCESSING_ERROR))
        else:
            continue_export(report, addresses, request)
    except client.BackendError as error:
        logger.warning("CSV reports: %s not continued: %s", report.run, error)
        messages.error(request, gettext(TAX_REPORTS_START_ERROR))
