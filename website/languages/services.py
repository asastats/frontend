"""Module containing the languages the site offers."""

from django.conf import settings
from django.utils.translation import get_language_info, get_supported_language_variant
from django.utils.translation.trans_real import parse_accept_lang_header

#: Paths always served in the default language; see docs/logbook.md.
ENGLISH_ONLY_PREFIXES = ("/api/",)
#: The site's own wallet sign-in endpoints: they follow the reader like pages do.
READER_LANGUAGE_PREFIXES = ("/api/v2/wallet/",)
#: API paths that ignore `?lang=` (the OpenAPI schema and its docs stay English).
SCHEMA_PREFIXES = ("/api/v2/schema/",)


def language_info(code):
    """Return a language's code, own name and English name.

    :param code: a language code from ``settings.LANGUAGES``
    :type code: str
    :var info: Django's information about the language
    :type info: dict
    :return: dict
    """
    try:
        info = get_language_info(code)
    except KeyError:
        info = {"name_local": code, "name": code}
    return {"code": code, "name_local": info["name_local"], "name": info["name"]}


def offered():
    """Return every language the site offers, sorted by its own name.

    :var code: a language code
    :type code: str
    :return: list
    """
    return sorted(
        (language_info(code) for code, _ in settings.LANGUAGES),
        key=lambda info: info["name_local"].casefold(),
    )


def offered_codes():
    """Return the codes of the languages the site offers.

    :var code: a language code
    :type code: str
    :return: set
    """
    return {code for code, _ in settings.LANGUAGES}


def set_language_cookie(response, code):
    """Set the language cookie nginx reads to pick an error page.

    :param response: the response that sets the cookie
    :type response: :class:`django.http.HttpResponse`
    :param code: the language
    :type code: str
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


def is_english_only(path):
    """Return True if `path` is always served in the default language.

    :param path: the request's path
    :type path: str
    :return: bool
    """
    return path.startswith(ENGLISH_ONLY_PREFIXES) and not path.startswith(
        READER_LANGUAGE_PREFIXES
    )


def api_language(path, lang):
    """Return the language of an API response: `lang` when offered, else English.

    :param path: the request's path
    :type path: str
    :param lang: the `lang` query parameter, or None
    :type lang: str or None
    :var code: `lang` in the form ``settings.LANGUAGES`` uses
    :type code: str
    :return: str
    """
    if not lang or path.startswith(SCHEMA_PREFIXES):
        return settings.LANGUAGE_CODE
    code = lang.strip().lower().replace("_", "-")
    return code if code in offered_codes() else settings.LANGUAGE_CODE


def _supported(code):
    """Return the offered variant of `code`, or None."""
    try:
        return get_supported_language_variant(code)
    except LookupError:
        return None


def language_from_scope(scope):
    """Return a websocket reader's language, in the middlewares' order.

    The saved profile language, then the language cookie, then Accept-Language, then the default.
    Touches the profile row, so call it from a sync context.

    :param scope: a Channels connection scope (after AuthMiddlewareStack)
    :type scope: dict
    :var user: the scope's user
    :type user: :class:`django.contrib.auth.models.User`
    :var saved: the profile's language
    :type saved: str
    :var cookie: the language cookie's value
    :type cookie: str
    :var header: the Accept-Language header
    :type header: str
    :return: str
    """
    user = scope.get("user")
    if user is not None and user.is_authenticated:
        saved = getattr(getattr(user, "profile", None), "language", "")
        if saved in offered_codes():
            return saved
    cookie = (scope.get("cookies") or {}).get(settings.LANGUAGE_COOKIE_NAME, "")
    if cookie and _supported(cookie):
        return _supported(cookie)
    header = dict(scope.get("headers") or []).get(b"accept-language", b"").decode("latin-1")
    for code, _ in parse_accept_lang_header(header):
        if code != "*" and _supported(code):
            return _supported(code)
    return settings.LANGUAGE_CODE
