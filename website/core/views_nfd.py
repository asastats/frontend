"""Primary NFD names of a page's addresses (#14, Asastatser and up).

`static/js/nfdnames.js` asks after the page loads. The page is cached and
shared, so the tier is checked here. See docs/logbook.md (2026-11-30).
"""

from algosdk.encoding import is_valid_address
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from rest_framework.throttling import UserRateThrottle

from core.helpers import check_forbidden_addresses, may_view_bundle
from nameservice.nfd import primary_names
from utils.helpers import check_bundle_addresses


class NfdNamesRateThrottle(UserRateThrottle):
    """Per-user throttle of the NFD names look-ups."""

    scope = "nfdnames"


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


@method_decorator(never_cache, name="dispatch")
class NfdNamesView(View):
    """GET ``{"names": {address: name}}`` for an address or a bundle hash."""

    http_method_names = ["get"]

    def get(self, request, value):
        """Return the primary NFD names of `value`'s addresses.

        :param value: a public Algorand address or a bundle hash
        :type value: str
        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None or not profile.can_view_nfd_names():
            return JsonResponse({"error": "tier"}, status=403)

        value = value.upper()
        if len(value) > 50:
            if not is_valid_address(value):
                return JsonResponse({"error": "unknown"}, status=404)
            addresses = value
        else:
            addresses = check_bundle_addresses(value)
            if not addresses:
                return JsonResponse({"error": "unknown"}, status=404)
        check_forbidden_addresses(addresses)
        if " " in addresses and not may_view_bundle(request.user, addresses):
            return JsonResponse({"error": "unknown"}, status=404)

        if not NfdNamesRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        return JsonResponse({"names": primary_names(addresses.split(" "))})
