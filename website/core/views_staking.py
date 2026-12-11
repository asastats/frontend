"""Which LP tokens have an open farm, for the "idle" badge (#25, signed-in readers).

`static/js/staking.js` asks for an opened row's LP tokens held in the wallet.
The page is cached and shared, so the account is checked here. See
docs/logbook.md (2026-11-30).
"""

import logging

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from rest_framework.throttling import UserRateThrottle

from api import client
from api.staking import cached_staking
from utils.constants.apiv2 import PRICES_MAX_ASSET_ID

logger = logging.getLogger(__name__)

#: LP tokens one request may name; a row holds a handful at most.
MAX_LP_TOKENS = 20


class IdleFarmsRateThrottle(UserRateThrottle):
    """Per-user throttle of the idle-farm look-ups."""

    scope = "idlefarms"


def lp_ids(value):
    """Return the distinct asset ids of comma-separated `value`, in order.

    :param value: the `lp` query parameter
    :type value: str
    :return: list of int, or None when `value` is empty, malformed or too long
    """
    ids = []
    for part in value.split(","):
        if not part.isdecimal() or len(part) > 20 or not 0 < int(part) <= PRICES_MAX_ASSET_ID:
            return None
        if int(part) not in ids:
            ids.append(int(part))
    return ids if 0 < len(ids) <= MAX_LP_TOKENS else None


@method_decorator(never_cache, name="dispatch")
class IdleFarmsView(View):
    """GET ``{"farmable": [LP token id]}`` for ``?lp=<id>,<id>``."""

    http_method_names = ["get"]

    def get(self, request):
        """Return the ids among `lp` with at least one open farm.

        :return: :class:`django.http.JsonResponse`
        """
        if not getattr(request.user, "is_authenticated", False):
            return JsonResponse({"error": "account"}, status=403)

        ids = lp_ids(request.GET.get("lp", ""))
        if ids is None:
            return JsonResponse({"error": "lp"}, status=400)

        if not IdleFarmsRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        try:
            farmable = [lp for lp in ids if cached_staking(lp).get("options")]
        except client.BackendError as error:
            logger.error("Idle farms: the engine refused or failed: %s", error)
            return JsonResponse({"error": "unavailable"}, status=503)

        return JsonResponse({"farmable": farmable})
