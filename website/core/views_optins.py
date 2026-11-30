"""One address's application opt-ins, for the "Applications" section (#27, #15).

`static/js/optins.js` asks one index at a time, signed-in readers only. The page
is cached and shared, so the account is checked here. See docs/logbook.md
(2026-11-30).
"""

import logging

from algosdk.encoding import is_valid_address
from django.core.cache import cache
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from rest_framework.throttling import UserRateThrottle

from api import client
from core.helpers import check_forbidden_addresses, may_view_bundle
from utils.helpers import check_bundle_addresses

logger = logging.getLogger(__name__)

#: A bundle's first addresses, as "By wallet".
OPTINS_MAX_ADDRESSES = 50
#: Seconds the engine's answer is kept per address.
OPTINS_CACHE_SECONDS = 60
#: Fields of an engine row the page shows.
OPTIN_FIELDS = ("id", "provider", "name", "minimum", "deleted", "action", "why")


class OptinsRateThrottle(UserRateThrottle):
    """Per-user throttle; each request reads one account from the node."""

    scope = "optins"


def _addresses(request, value):
    """Return `value`'s addresses as a list, or None when there are none to show."""
    value = value.upper()
    if len(value) > 50:
        if not is_valid_address(value):
            return None
        addresses = value
    else:
        addresses = check_bundle_addresses(value)
        if not addresses:
            return None
    check_forbidden_addresses(addresses)
    if " " in addresses and not may_view_bundle(request.user, addresses):
        return None
    return addresses.split(" ")


def cached_optins(address):
    """Return the engine's opt-ins of `address`, cached briefly.

    :param address: public Algorand address
    :type address: str
    :return: dict
    """
    key = f"optins:{address}"
    answer = cache.get(key)
    if answer is None:
        answer = client.account_optins(address)
        cache.set(key, answer, OPTINS_CACHE_SECONDS)
    return answer


@method_decorator(never_cache, name="dispatch")
class OptinsView(View):
    """GET ``{signed_in, index, count, address, apps, minimum, recoverable}``."""

    http_method_names = ["get"]

    def get(self, request, value, index):
        """Return the opt-ins of the address at `index` of `value`.

        Anonymous readers get ``200 {"signed_in": false}``: cached pages ask for
        everyone, and a 403 per view would only fill the logs.

        :param value: a public Algorand address or a bundle hash
        :type value: str
        :param index: the address's position, 0 for a single address
        :type index: str
        :return: :class:`django.http.JsonResponse`
        """
        if not getattr(request.user, "is_authenticated", False):
            return JsonResponse({"signed_in": False})

        addresses = _addresses(request, value)
        if addresses is None:
            return JsonResponse({"error": "unknown"}, status=404)

        count = min(len(addresses), OPTINS_MAX_ADDRESSES)
        index = int(index)
        if index >= count:
            return JsonResponse({"error": "index"}, status=404)

        if not OptinsRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        address = addresses[index]
        try:
            answer = cached_optins(address)
            apps = [{field: one.get(field) for field in OPTIN_FIELDS} for one in answer["apps"]]
        except (client.BackendError, KeyError, TypeError, AttributeError) as error:
            logger.error("Opt-ins: the engine refused or failed: %s", error)
            return JsonResponse({"error": "unavailable"}, status=503)

        return JsonResponse(
            {
                "signed_in": True,
                "index": index,
                "count": count,
                "total_addresses": len(addresses),
                "address": address,
                "apps": apps,
                "minimum": answer.get("minimum", 0),
                "recoverable": answer.get("recoverable", 0),
            }
        )
