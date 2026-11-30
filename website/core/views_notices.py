"""Staff notices for the bar on every page (#33, #34).

`static/js/notices.js` asks on every page load, so the active notices are
cached and the commands clear the cache. See docs/logbook.md (2026-11-30).
"""

from django.core.cache import cache
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache

from core.models import Notice

#: The commands delete this key after every change.
CACHE_KEY = "notices:active"
CACHE_SECONDS = 60


def active_notices():
    """Return the notices running now, newest first, cached for a minute.

    :return: list of :class:`core.models.Notice`
    """
    notices = cache.get(CACHE_KEY)
    if notices is None:
        now = timezone.now()
        notices = list(
            Notice.objects.filter(starts__lte=now).filter(
                Q(ends__isnull=True) | Q(ends__gt=now)
            )
        )
        cache.set(CACHE_KEY, notices, CACHE_SECONDS)
    return notices


def clear_cache():
    """Forget the cached active notices."""
    cache.delete(CACHE_KEY)


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


@method_decorator(never_cache, name="dispatch")
class NoticesView(View):
    """GET ``{"notices": [{"id", "text", "link"}]}`` for the requesting reader."""

    http_method_names = ["get"]

    def get(self, request):
        """Return the active notices meant for this reader.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        now = timezone.now()
        return JsonResponse(
            {
                "notices": [
                    {"id": notice.pk, "text": notice.text, "link": notice.link}
                    for notice in active_notices()
                    if notice.reaches(profile)
                    and (notice.ends is None or notice.ends > now)
                ]
            }
        )
