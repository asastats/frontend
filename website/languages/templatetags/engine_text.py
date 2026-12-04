"""Filters translating the engine's English through languages/engine_msgids.py (D3)."""

from django import template
from django.utils.translation import gettext, ngettext

register = template.Library()


@register.filter
def engine_text(value):
    """Return `value` in the reader's language when it is a marked engine phrase.

    :param value: engine's English text
    :type value: str
    :return: str
    """
    return gettext(value) if isinstance(value, str) and value else value


@register.filter
def engine_field(item, field):
    """Return `item[field]` translated, through `item[field + "_phrase"]` when present.

    A filter argument must exist, so the phrase is read here, not passed in.

    :param item: engine object such as a program, linked data or link
    :type item: dict
    :param field: name of the text field, e.g. "name"
    :type field: str
    :return: str
    """
    if not isinstance(item, dict) or not item.get(field):
        return ""
    return engine_phrase(item[field], item.get(f"{field}_phrase"))


def engine_phrase(value, phrase):
    """Return `phrase` translated and filled, else `value` through `engine_text`.

    :param value: engine's English text, the fallback
    :type value: str
    :param phrase: engine's `*_phrase` object (msgid, args, plural, count)
    :type phrase: dict
    :var text: translated phrase with `{0}`-style placeholders
    :type text: str
    :return: str
    """
    if not isinstance(phrase, dict) or not phrase.get("msgid"):
        return engine_text(value)

    if phrase.get("plural") and isinstance(phrase.get("count"), int):
        text = ngettext(phrase["msgid"], phrase["plural"], phrase["count"])
    else:
        text = gettext(phrase["msgid"])
    try:
        return text.format(*(phrase.get("args") or ()))
    except (IndexError, KeyError, ValueError):
        return value
