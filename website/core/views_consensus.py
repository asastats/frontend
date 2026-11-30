"""Consensus participation of a page's addresses, for the ALGO row (#32).

`static/js/consensus.js` asks on the row's first open. Status, key and stake
share are for everyone; blocks proposed only for signed-in readers, so the
answer depends on the reader and is never put in the page cache. See
docs/logbook.md (2026-11-30).
"""

import hashlib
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

#: A bundle's first addresses, as "By wallet"; the engine refuses more.
MAX_ADDRESSES = 50
#: Seconds the engine's answer is kept per page and per signed-in state.
CONSENSUS_CACHE_SECONDS = 60


class ConsensusRateThrottle(UserRateThrottle):
    """Per-user (else per-IP) throttle of the consensus look-ups."""

    scope = "consensus"


def _addresses(request, value):
    """Return `value`'s addresses as a list, or None when there are none to show.

    :param value: a public Algorand address or a bundle hash
    :type value: str
    :return: list or None
    """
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
    return addresses.split(" ")[:MAX_ADDRESSES]


@method_decorator(never_cache, name="dispatch")
class ConsensusView(View):
    """GET ``{"accounts": [...], "signed_in": bool}`` for an address or a bundle hash."""

    http_method_names = ["get"]

    def get(self, request, value):
        """Return the consensus participation of `value`'s addresses.

        :param value: a public Algorand address or a bundle hash
        :type value: str
        :return: :class:`django.http.JsonResponse`
        """
        addresses = _addresses(request, value)
        if addresses is None:
            return JsonResponse({"error": "unknown"}, status=404)

        if not ConsensusRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        signed_in = bool(getattr(request.user, "is_authenticated", False))
        digest = hashlib.sha256(" ".join(addresses).encode()).hexdigest()[:32]
        key = f"consensus:{digest}:{int(signed_in)}"
        accounts = cache.get(key)
        if accounts is None:
            try:
                accounts = client.account_consensus(addresses, proposals=signed_in)[
                    "accounts"
                ]
            except (client.BackendError, KeyError, TypeError) as error:
                logger.error("Consensus: the engine refused or failed: %s", error)
                return JsonResponse({"error": "unavailable"}, status=503)
            cache.set(key, accounts, CONSENSUS_CACHE_SECONDS)

        return JsonResponse({"accounts": accounts, "signed_in": signed_in})
