"""Module containing the language choice and the wrong-translation report."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from languages.forms import LanguageForm, TranslationReportForm


def safe_next(request, target):
    """Return the target if it is a page of this site, else the home page's address.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param target: the address to go back to
    :type target: str
    :return: str
    """
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return "/"


def save_language(request, response, code):
    """Keep the chosen language in the cookie and, when signed in, on the profile.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param response: the response that sets the cookie
    :type response: :class:`django.http.HttpResponse`
    :param code: the chosen language
    :type code: str
    :var profile: the signed-in reader's profile
    :type profile: :class:`core.models.Profile`
    """
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        code,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    if request.user.is_authenticated:
        profile = request.user.profile
        profile.language = code
        profile.save(update_fields=["language"])


# The switch sits in cached pages, which cannot carry a CSRF token; see docs/logbook.md.
@csrf_exempt
@require_POST
def choose(request):
    """Save the chosen language and go back to the page it was chosen on.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :var form: the submitted choice
    :type form: :class:`languages.forms.LanguageForm`
    :var response: the redirect back
    :type response: :class:`django.http.HttpResponse`
    :return: :class:`django.http.HttpResponse`
    """
    form = LanguageForm(request.POST)
    response = redirect(safe_next(request, request.POST.get("next", "")))
    if form.is_valid():
        save_language(request, response, form.cleaned_data["language"])
    return response


@login_required
@require_http_methods(["GET", "POST"])
def report(request):
    """Return the report form for a page, or save a report and go back to the page.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :var form: the report form
    :type form: :class:`languages.forms.TranslationReportForm`
    :var saved: the new report
    :type saved: :class:`languages.models.TranslationReport`
    :return: :class:`django.http.HttpResponse`
    """
    form = TranslationReportForm(
        request.POST or None,
        initial={"page": safe_next(request, request.GET.get("page", ""))},
    )
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.reporter = request.user
        saved.language = translation.get_language()
        saved.page = safe_next(request, saved.page)
        saved.save()
        messages.success(request, _("Thank you. The report was sent."))
        return redirect(saved.page)
    return render(request, "languages/report.html", {"form": form})
