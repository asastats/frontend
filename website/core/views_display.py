"""The address page's display choices, saved to the account (Intro and up).

`static/js/display.js` reads them on load and writes each change. The page
itself is cached and shared, so this endpoint is the only per-reader part.
"""

import json
import math

from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

#: Hidden asset ids one account may keep; more is not a display choice.
MAX_HIDDEN = 2000
#: A threshold above this many ALGO hides everything; refuse it as a typo.
MAX_BELOW = 1e12
#: The request body is a few kilobytes at most.
MAX_BODY = 64 * 1024
FLAGS = ("mask", "short", "title", "noborrow")
#: Live refresh flash threshold in percent (#45); `display.js` has the same pair.
DEFAULT_FLASH = 2
MAX_FLASH = 100


def clean_choices(data):
    """Return `data` as stored display choices, or raise ValueError.

    :param data: the decoded request body
    :type data: dict
    :return: dict with ``hidden``, ``below``, ``flash`` and every flag in ``FLAGS``
    """
    if not isinstance(data, dict):
        raise ValueError("not an object")
    hidden = data.get("hidden", [])
    if not isinstance(hidden, list) or len(hidden) > MAX_HIDDEN:
        raise ValueError("hidden")
    ids = []
    for value in hidden:
        text = str(value)
        if isinstance(value, bool) or not text.isdecimal() or len(text) > 20:
            raise ValueError("hidden id")
        if text not in ids:
            ids.append(text)
    below = data.get("below", 0)
    if (
        isinstance(below, bool)
        or not isinstance(below, (int, float))
        or not math.isfinite(below)
        or not 0 <= below <= MAX_BELOW
    ):
        raise ValueError("below")
    flash = data.get("flash", DEFAULT_FLASH)
    if (
        isinstance(flash, bool)
        or not isinstance(flash, (int, float))
        or not math.isfinite(flash)
        or not 0 <= flash <= MAX_FLASH
    ):
        raise ValueError("flash")
    cleaned = {"hidden": ids, "below": below, "flash": flash}
    for flag in FLAGS:
        value = data.get(flag, False)
        if not isinstance(value, bool):
            raise ValueError(flag)
        cleaned[flag] = value
    return cleaned


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


@method_decorator(never_cache, name="dispatch")
class DisplayChoicesView(View):
    """GET the saved choices, POST new ones; JSON both ways."""

    http_method_names = ["get", "post"]

    def get(self, request):
        """Say whether this reader syncs, and with what.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None or not profile.can_sync_display_choices():
            return JsonResponse({"sync": False})
        return JsonResponse(
            {
                "sync": True,
                "choices": profile.display_choices or None,
                "csrf": get_token(request),
            }
        )

    def post(self, request):
        """Store the reader's choices.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None or not profile.can_sync_display_choices():
            return JsonResponse({"sync": False}, status=403)
        if len(request.body) > MAX_BODY:
            return JsonResponse({"error": "too large"}, status=413)
        try:
            choices = clean_choices(json.loads(request.body))
        except ValueError:  # json.JSONDecodeError is a ValueError
            return JsonResponse({"error": "invalid"}, status=400)
        profile.display_choices = choices
        profile.save(update_fields=["display_choices"])
        return JsonResponse({"sync": True, "choices": choices})
