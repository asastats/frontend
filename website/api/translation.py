"""The engine's reader-facing text in the API caller's `?lang=` (D8); see docs/logbook.md."""

from collections.abc import Iterator

from django.conf import settings
from django.utils.translation import get_language

from languages.templatetags.engine_text import engine_phrase, engine_text


def _program(program):
    """Translate an engine program's `type` and `name` in place.

    :param program: copy of the engine's program object
    :type program: dict
    """
    if program.get("type"):
        program["type"] = engine_text(program["type"])
    if program.get("name"):
        program["name"] = engine_phrase(program["name"], program.get("name_phrase"))


def _linked(linked):
    """Translate an engine linked data's `text` and `info` in place.

    :param linked: copy of the engine's linked data object
    :type linked: dict
    """
    if linked.get("text"):
        linked["text"] = engine_text(linked["text"])
    if linked.get("info"):
        linked["info"] = engine_phrase(linked["info"], linked.get("info_phrase"))


def _link(link):
    """Translate an engine asset link's `title` in place.

    :param link: copy of the engine's asset link object
    :type link: dict
    """
    if link.get("title"):
        link["title"] = engine_phrase(link["title"], link.get("title_phrase"))


def _translated(node, key=None):
    """Return a translated copy of `node`, found under `key` in its parent.

    :param node: part of the API response
    :type node: dict or list or iterator or any
    :param key: the parent's key for `node` (a list passes its key to its items)
    :type key: str
    :var result: the copy
    :type result: dict
    :return: dict or list or any
    """
    # The helpers' filters return generators.
    if isinstance(node, (list, tuple, Iterator)):
        return [_translated(item, key) for item in node]
    if not isinstance(node, dict):
        return node

    result = {name: _translated(value, name) for name, value in node.items()}
    # "programs" holds positions ({program, linked...}) or, in entities, programs.
    if key == "program" or (key == "programs" and "program" not in result):
        _program(result)
    elif key == "linked":
        _linked(result)
    elif key == "links" and "title" in result:
        _link(result)
    return result


def translated_engine_text(data):
    """Return `data` with the engine's text in the active language.

    Copies, as the payload may be a shared cache; codes, numbers and the
    `*_phrase` objects stay as the engine sent them.

    :param data: an account API response body
    :type data: dict or list
    :return: dict or list
    """
    if get_language() in (None, settings.LANGUAGE_CODE):
        return data
    return _translated(data)
