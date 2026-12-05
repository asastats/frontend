"""Module containing the language context of every template."""

from django.utils import translation

from languages.services import offered


def languages(request):
    """Return the offered languages and the active one, for the language switch.

    `language_rows` is the same list in two halves, for the footer's two rows.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    choices = offered()
    half = (len(choices) + 1) // 2
    return {
        "language_choices": choices,
        "language_rows": [choices[:half], choices[half:]],
        "language_current": translation.get_language(),
    }
