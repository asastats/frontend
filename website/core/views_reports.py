"""The reader's CSV reports: every export they started, kept by run (asastats/channel#1479).

Reasons and the engine's side: docs/logbook.md (2026-12-11).
"""

import logging
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from api import client
from core.exportpermissions import largest_export
from core.forms import ExportForm
from core.helpers import check_export_status, continue_export
from core.models import BundleName, ExportReport
from core.views import _export_refused
from utils.constants.tax import (
    TAX_REPORTS_AGREE_ERROR,
    TAX_REPORTS_KEPT,
    TAX_REPORTS_PROCESSING_ERROR,
    TAX_REPORTS_START_ERROR,
)
from utils.helpers import check_bundle_addresses

logger = logging.getLogger(__name__)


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


@method_decorator(never_cache, name="dispatch")
@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileReportsView(TemplateView):
    """The reports page in the profile section: list, download, delete, continue."""

    template_name = "profile_reports.html"
    http_method_names = ["get", "post"]

    def get_context_data(self, *args, **kwargs):
        """Update context with the reader's reports and the size they may export.

        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        profile = self.request.user.profile
        reports = list(profile.exportreport_set.all())
        refresh(reports)
        names = dict(
            BundleName.objects.filter(
                profile=profile, bundle__in=[report.value for report in reports]
            ).values_list("bundle", "name")
        )
        for report in reports:
            report.bundle_name = names.get(report.value, "")
            report.chosen_options = ExportForm.chosen_options(report.options)
        context["reports"] = reports
        context["can_continue"] = any(
            report.state == ExportReport.READY and report.continues for report in reports
        )
        context["reports_kept"] = TAX_REPORTS_KEPT
        context["largest_export"] = largest_export(profile.permission)
        return context

    def post(self, request):
        """Act on the reader's own report named by the pressed button.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`django.http.HttpResponseRedirect`
        """
        deleting = request.POST.get("delete", "")
        continuing = request.POST.get("continue", "")
        pk = deleting or continuing or request.POST.get("download", "")
        if not (pk.isascii() and pk.isdigit() and len(pk) < 19):
            raise Http404
        report = request.user.profile.exportreport_set.filter(pk=pk).first()
        if report is None:
            raise Http404

        if deleting:
            report.delete()
            return redirect("profile_reports")

        if continuing:
            return self._continue(request, report)

        if not request.POST.get("agree"):
            messages.error(request, gettext(TAX_REPORTS_AGREE_ERROR))
            return redirect("profile_reports")

        if report.state != ExportReport.READY:
            raise Http404

        query = urlencode({"report": report.name, "run": str(report.run)})
        return redirect(reverse("export_download") + "?" + query)

    def _continue(self, request, report):
        """Start a report of the transactions after `report`.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :param report: the reader's earlier report
        :type report: :class:`core.models.ExportReport`
        :return: :class:`django.http.HttpResponseRedirect`
        """
        if report.state != ExportReport.READY or not report.continues:
            raise Http404

        try:
            addresses = (
                check_bundle_addresses(report.value)
                if report.is_bundle
                else report.value
            )
            if not addresses:
                raise Http404
            refused = _export_refused(request, addresses)
            if refused:
                return refused
            if check_export_status(report.value).get("processing_tax"):
                messages.warning(request, gettext(TAX_REPORTS_PROCESSING_ERROR))
            else:
                continue_export(report, addresses, request)
        except client.BackendError as error:
            logger.warning("CSV reports: %s not continued: %s", report.run, error)
            messages.error(request, gettext(TAX_REPORTS_START_ERROR))

        return redirect("profile_reports")
