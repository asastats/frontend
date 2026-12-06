"""Plural time units glued to "ago" / "in" in address.js need the right case (FLUENCY-PLAN.md A1)."""

import gettext
from pathlib import Path

import pytest

UNITS = {
    "second": ("%s second", "%s seconds"),
    "minute": ("%s minute", "%s minutes"),
    "hour": ("%s hour", "%s hours"),
}


def js_catalogue(language):
    path = Path(__file__).resolve().parents[2] / "locale" / language / "LC_MESSAGES" / "djangojs.mo"
    with open(path, "rb") as handle:
        return gettext.GNUTranslations(handle)


@pytest.mark.parametrize(
    "count, unit, expected",
    [
        (1, "minute", "1 хвилину"),
        (21, "minute", "21 хвилину"),
        (2, "minute", "2 хвилини"),
        (5, "minute", "5 хвилин"),
        (1, "hour", "1 годину"),
        (21, "hour", "21 годину"),
        (2, "hour", "2 години"),
        (5, "hour", "5 годин"),
        (1, "second", "1 секунду"),
        (21, "second", "21 секунду"),
        (2, "second", "2 секунди"),
        (5, "second", "5 секунд"),
    ],
)
def test_ukrainian_units_are_accusative_for_one_and_twenty_one(count, unit, expected):
    singular, plural = UNITS[unit]
    assert js_catalogue("uk").ngettext(singular, plural, count) % count == expected
