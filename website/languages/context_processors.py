"""Module containing the language context of every template."""

from django.utils import translation

from languages.services import offered


def languages(request):
    """Return the offered languages and the active one, for the language switch.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    return {"language_choices": offered(), "language_current": translation.get_language()}
