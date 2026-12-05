"""Module containing the middleware that applies the reader's saved language."""

from django.conf import settings
from django.utils import translation

from languages.services import (
    api_language,
    is_english_only,
    offered_codes,
    set_language_cookie,
)


class UserLanguageMiddleware:
    """``?lang=`` or English on the API, else ``Profile.language`` over the browser's choice.

    Copies the saved language into the cookie, which nginx reads; see docs/logbook.md.
    Must come after LocaleMiddleware and AuthenticationMiddleware.
    """

    def __init__(self, get_response):
        """Keep the next handler.

        :param get_response: the next middleware or view
        :type get_response: callable
        """
        self.get_response = get_response

    def __call__(self, request):
        """Activate the language for this request, then return the response.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var code: the language to activate, or None to keep LocaleMiddleware's
        :type code: str or None
        :var saved: the signed-in reader's saved language, or None
        :type saved: str or None
        :var response: the next handler's response
        :type response: :class:`django.http.HttpResponse`
        :return: :class:`django.http.HttpResponse`
        """
        code = saved = None
        if is_english_only(request.path_info):
            code = api_language(request.path_info, request.GET.get("lang"))
        elif settings.SESSION_COOKIE_NAME in request.COOKIES:
            code = saved = self._saved_language(request)
        if code:
            translation.activate(code)
            request.LANGUAGE_CODE = code
        response = self.get_response(request)
        if saved and request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME) != saved:
            set_language_cookie(response, saved)
        return response

    @staticmethod
    def _saved_language(request):
        """Return the signed-in reader's saved language, or None.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var user: the request's user
        :type user: :class:`django.contrib.auth.models.User`
        :var code: the saved language
        :type code: str
        :return: str or None
        """
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None
        code = getattr(getattr(user, "profile", None), "language", "")
        return code if code in offered_codes() else None
