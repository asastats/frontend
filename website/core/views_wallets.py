"""One bundle address's own total, for the "By wallet" chart (Asastatser and up).

`static/js/bywallet.js` asks for the addresses one index at a time. The page is
cached and shared, so this endpoint is where the tier is checked. See
docs/logbook.md (2026-11-30) for why each address is evaluated on its own.
"""

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from rest_framework.throttling import UserRateThrottle

from api.client import BackendError
from api.main import fetch_and_serialize_account
from core.helpers import check_forbidden_addresses, may_view_bundle
from utils.helpers import check_bundle_addresses

#: Addresses charted per bundle; `bywallet.js` says when there are more.
BY_WALLET_MAX_ADDRESSES = 50


class ByWalletRateThrottle(UserRateThrottle):
    """Per-user throttle; every request may be a full engine evaluation."""

    scope = "bywallet"


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


def wallet_assets(serialized):
    """Return ``[{id, unit, name, decimals, amount, value}]`` of `serialized`'s assets.

    :param serialized: one address's serialized account
    :type serialized: dict or None
    :return: list
    """
    assets = []
    for item in (serialized or {}).get("asaitems") or []:
        asset = item.get("asset") or {}
        assets.append(
            {
                "id": asset.get("id"),
                "unit": asset.get("unit") or "",
                "name": asset.get("name") or "",
                "decimals": asset.get("decimals") or 0,
                "amount": item.get("amount") or 0,
                "value": str(item.get("value") or 0),
            }
        )
    return assets


@method_decorator(never_cache, name="dispatch")
class BundleWalletView(View):
    """GET one address's total of a bundle, by its index in the bundle."""

    http_method_names = ["get"]

    def get(self, request, value, index):
        """Return ``{index, count, address, total}``, the total in ALGO.

        :param value: the bundle hash
        :type value: str
        :param index: address's position in the bundle
        :type index: str
        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None or not profile.can_view_wallet_totals():
            return JsonResponse({"error": "tier"}, status=403)

        addresses = check_bundle_addresses(value.upper())
        if not addresses:
            return JsonResponse({"error": "unknown"}, status=404)
        check_forbidden_addresses(addresses)
        if not may_view_bundle(request.user, addresses):
            return JsonResponse({"error": "unknown"}, status=404)

        address_list = addresses.split(" ")
        count = min(len(address_list), BY_WALLET_MAX_ADDRESSES)
        index = int(index)
        if index >= count:
            return JsonResponse({"error": "index"}, status=404)

        if not ByWalletRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        address = address_list[index]
        try:
            serialized = fetch_and_serialize_account(
                address,
                address,
                light=True,
                permission=profile.permission or 0,
                direct=profile.uses_direct_prices(),
            )
        except BackendError:
            return JsonResponse({"error": "backend"}, status=503)

        total = (serialized or {}).get("total") or {}
        answer = {
            "index": index,
            "count": count,
            "total_addresses": len(address_list),
            "address": address,
            "total": str(total.get("total") or 0),
        }
        if request.GET.get("assets") == "1":
            # the "By address" table (#19)
            answer["assets"] = wallet_assets(serialized)
            answer["nft"] = str(total.get("nft") or 0)
        return JsonResponse(answer)
