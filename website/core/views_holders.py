"""Top holders of an asset (#26, #28) and a bundle made from them (#20).

The page is the same for everyone; `static/js/holders.js` asks the JSON views,
which check the tier (Professional and Cluster). See docs/logbook.md
(core/views_holders.py, 2026-12-01).
"""

from datetime import UTC, datetime

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView
from rest_framework.throttling import UserRateThrottle

from api.client import BackendError, asset_holders, queue_asset_holders
from core.models import BundleName
from utils.clients import redis_instance
from utils.helpers import bundle_from_addresses
from utils.userhelpers import slugified_bundle_name

#: Redis key of a reader's runs of new assets on one UTC day.
QUOTA_KEY = "thq:{user}:{day}"
QUOTA_TTL = 2 * 24 * 3600


class HoldersRateThrottle(UserRateThrottle):
    """Per-user throttle of the top holders JSON views."""

    scope = "holders"


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


def _quota_key(user_id, now=None):
    day = (now or datetime.now(UTC)).strftime("%Y%m%d")
    return QUOTA_KEY.format(user=user_id, day=day)


def runs_left(profile, client=None):
    """Return how many new assets `profile` may still run today.

    :param profile: the reader's profile
    :type profile: :class:`core.models.Profile`
    :return: int
    """
    used = int((client or redis_instance()).get(_quota_key(profile.user_id)) or 0)
    return max(profile.top_holders_runs_limit() - used, 0)


class _HoldersJsonView(View):
    """Tier and throttle checks shared by the JSON views."""

    def denied(self, request, asset_id):
        """Return the refusal for this request, or None when it may go on."""
        profile = _profile(request)
        if profile is None:
            return JsonResponse({"signed_in": False})
        if profile.top_holders_runs_limit() <= 0:
            return JsonResponse({"error": "tier"}, status=403)
        if asset_id <= 0:
            return JsonResponse({"error": "unknown"}, status=404)
        if not HoldersRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)
        return None


@method_decorator(never_cache, name="dispatch")
class HoldersDataView(_HoldersJsonView):
    """GET the engine's run of an asset: ``state`` "ready", "running" or "none"."""

    http_method_names = ["get"]

    def get(self, request, asset_id):
        """Return the stored run with the reader's runs left today.

        :param asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`django.http.JsonResponse`
        """
        refused = self.denied(request, asset_id)
        if refused is not None:
            return refused

        try:
            result = asset_holders(asset_id)
        except BackendError:
            return JsonResponse({"error": "unavailable"}, status=503)
        return JsonResponse(
            {
                **result,
                "runs_left": runs_left(request.user.profile),
                "csrf": get_token(request),
            }
        )


@method_decorator(never_cache, name="dispatch")
class HoldersRunView(_HoldersJsonView):
    """POST: queue a run; only a new asset's run counts against the day's allowance."""

    http_method_names = ["post"]

    def post(self, request, asset_id):
        """Queue a run unless one is stored or running, within the allowance.

        :param asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`django.http.JsonResponse`
        """
        refused = self.denied(request, asset_id)
        if refused is not None:
            return refused

        profile = request.user.profile
        client = redis_instance()
        try:
            current = asset_holders(asset_id)
            if current.get("state") in ("ready", "running"):
                return JsonResponse(
                    {"state": current["state"], "runs_left": runs_left(profile, client)}
                )
            if runs_left(profile, client) <= 0:
                return JsonResponse({"error": "quota", "runs_left": 0}, status=429)
            queued = queue_asset_holders(asset_id)
        except BackendError:
            return JsonResponse({"error": "unavailable"}, status=503)

        if queued.get("state") == "queued":
            key = _quota_key(profile.user_id)
            client.incr(key)
            client.expire(key, QUOTA_TTL)
        return JsonResponse(
            {"state": queued.get("state"), "runs_left": runs_left(profile, client)}
        )


@method_decorator(never_cache, name="dispatch")
class HoldersBundleView(_HoldersJsonView):
    """POST: save the top holders as the reader's bundle, within their limits (#20)."""

    http_method_names = ["post"]

    def post(self, request, asset_id):
        """Create or refresh the bundle name ``top-holders-<asset id>``.

        :param asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`django.http.JsonResponse`
        """
        refused = self.denied(request, asset_id)
        if refused is not None:
            return refused

        try:
            result = asset_holders(asset_id)
        except BackendError:
            return JsonResponse({"error": "unavailable"}, status=503)
        holders = result.get("holders") or []
        if result.get("state") != "ready" or not holders:
            return JsonResponse({"error": "not-ready"}, status=409)

        profile = request.user.profile
        name = slugified_bundle_name(f"top-holders-{asset_id}")
        bundlename = (
            profile._query_bundle_names().filter(name__iexact=name, public=False).first()
        )
        if bundlename is None and not profile.can_add_bundle_name():
            return JsonResponse({"error": "slots"}, status=409)

        size = profile.bundle_size_limit(bundlename)
        addresses = " ".join(row["address"] for row in holders[:size])
        try:
            with transaction.atomic():
                if bundlename is None:
                    bundlename = BundleName.objects.create(
                        profile=profile, name=name, addresses=addresses
                    )
                else:
                    bundlename.addresses = addresses
                    bundlename.save()
        except IntegrityError:
            # the same addresses are already saved under another name
            bundlename = BundleName.objects.get(
                profile=profile, bundle=bundle_from_addresses(addresses)
            )
        return JsonResponse(
            {
                "url": reverse("bundle_name", args=[bundlename.name]),
                "name": bundlename.name,
                "size": len(addresses.split()),
            }
        )


class HoldersPageView(TemplateView):
    """The page, the same for every reader: `holders.js` fills it."""

    template_name = "holders.html"

    def get_context_data(self, **kwargs):
        """Add the asset id the page's script asks about.

        :return: dict
        """
        context = super().get_context_data(**kwargs)
        context["asset_id"] = self.kwargs["asset_id"]
        return context
