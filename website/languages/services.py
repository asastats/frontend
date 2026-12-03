"""Module containing the languages the site offers."""

from django.conf import settings
from django.utils.translation import get_language_info

#: Paths always served in the default language; see docs/logbook.md.
ENGLISH_ONLY_PREFIXES = ("/api/", "/widgets/")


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


def is_english_only(path):
    """Return True if `path` is always served in the default language.

    :param path: the request's path
    :type path: str
    :return: bool
    """
    return path.startswith(ENGLISH_ONLY_PREFIXES)
