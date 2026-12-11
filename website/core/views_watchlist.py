"""The reader's watchlist: assets they do not hold, priced (#21, #22).

Signed-in readers only, any tier; the tier sets the size. `static/js/watchlist.js`
reads and writes it from the profile page and the address pages, which are
cached and shared, so these endpoints are the only per-reader part. Design and
reasons: docs/logbook.md (2026-11-30).
"""

import json
import logging
import time

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView
from rest_framework.throttling import UserRateThrottle

from api import client
from api.prices import cached_candles
from utils.constants.apiv2 import (
    PRICES_CHART_RANGES,
    PRICES_MAX_ASSET_ID,
    PRICES_QUOTES,
)

logger = logging.getLogger(__name__)

#: The engine's `internal/prices/latest/` takes at most this many ids a call.
LATEST_BATCH = 100
#: Search results returned; the picker shows them all.
SEARCH_RESULTS = 10
#: Stored unit and name lengths; the engine's own are shorter.
MAX_UNIT = 16
MAX_NAME = 64
#: The engine scope `fetch_asset_matches` requires.
LOOKUP_SCOPES = ["assets:lookup"]
DAY = 86400


class WatchlistRateThrottle(UserRateThrottle):
    """Per-user throttle of the priced list and the search."""

    scope = "watchlist"


def _profile(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "profile", None)


def _asset_id(value):
    """Return `value` as a watchable asset id (not ALGO), or None.

    :param value: the posted id
    :return: int or None
    """
    text = str(value)
    if isinstance(value, bool) or not (
        text.isascii() and text.isdigit() and len(text) <= 20
    ):
        return None
    asset_id = int(text)
    return asset_id if 0 < asset_id <= PRICES_MAX_ASSET_ID else None


def _posted(request):
    """Return the posted JSON object, or None.

    :return: dict or None
    """
    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def change_since(candles, price, now):
    """Return the percentage move from the price in force a day before `now`.

    :param candles: hourly candles, ascending, gaps left out
    :type candles: list
    :param price: the price now
    :type price: float
    :param now: the engine's `as_of`
    :type now: int
    :return: float or None
    """
    if not candles or not price:
        return None
    then = now - DAY
    reference = candles[0]["o"]
    for candle in candles:
        if candle["t"] > then:
            break
        reference = candle["o"] if candle["t"] + 3600 > then else candle["c"]
    if not reference:
        return None
    return round((price / reference - 1) * 100, 2)


def _change(asset_id, quote, price):
    """Return `asset_id`'s 24h move in `quote` from the row chart's cached candles.

    :return: float or None
    """
    interval, limit = PRICES_CHART_RANGES["7d"]
    try:
        body = cached_candles(
            asset_id,
            {"interval": interval, "quote": quote, "limit": limit, "fill": "false"},
        )
    except client.BackendError:
        # no price history (404) or the engine is away: no move to show
        return None
    return change_since(
        body.get("candles") or [], price, body.get("as_of") or int(time.time())
    )


def priced(entries, quote):
    """Return `entries` with each asset's latest price and 24h move in `quote`.

    :param entries: stored watchlist entries
    :type entries: list
    :param quote: one of `PRICES_QUOTES`
    :type quote: str
    :return: list
    """
    prices = {}
    ids = [entry["id"] for entry in entries]
    for start in range(0, len(ids), LATEST_BATCH):
        for row in client.prices_latest(ids[start : start + LATEST_BATCH], quote):
            prices[row["asset_id"]] = row.get("price")
    return [
        {
            **entry,
            "price": prices.get(entry["id"]),
            "change": (
                _change(entry["id"], quote, prices[entry["id"]])
                if prices.get(entry["id"])
                else None
            ),
        }
        for entry in entries
    ]


def _lookup(asset_id):
    """Return the engine's metadata of exactly `asset_id`, or None.

    :return: dict or None
    """
    for match in client.fetch_asset_matches(str(asset_id), LOOKUP_SCOPES):
        if match.get("id") == asset_id:
            return {
                "id": asset_id,
                "unit": str(match.get("unit") or "")[:MAX_UNIT],
                "name": str(match.get("name") or "")[:MAX_NAME],
            }
    return None


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileWatchlistView(TemplateView):
    """The watchlist page in the profile section; `watchlist.js` fills it."""

    template_name = "profile_watchlist.html"


@method_decorator(never_cache, name="dispatch")
class WatchlistView(View):
    """GET the priced list, POST an asset to add; JSON both ways."""

    http_method_names = ["get", "post"]

    def get(self, request):
        """Return ``{signed_in, assets, size, quote, csrf}``.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None:
            # 200, not 403: every anonymous address page view asks
            return JsonResponse({"signed_in": False})

        quote = request.GET.get("quote", "algo")
        if quote not in PRICES_QUOTES:
            return JsonResponse({"error": "quote"}, status=400)

        if not WatchlistRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        try:
            assets = priced(list(profile.watchlist or []), quote)
        except (client.BackendError, KeyError, TypeError) as error:
            logger.error("Watchlist: the engine refused or failed: %s", error)
            return JsonResponse({"error": "unavailable"}, status=503)

        return JsonResponse(
            {
                "signed_in": True,
                "assets": assets,
                "size": profile.watchlist_size(),
                "quote": quote,
                "csrf": get_token(request),
            }
        )

    def post(self, request):
        """Add ``{"asset_id": <id>}``, its unit and name looked up here.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None:
            return JsonResponse({"error": "account"}, status=403)

        body = _posted(request)
        asset_id = _asset_id(body.get("asset_id")) if body is not None else None
        if asset_id is None:
            return JsonResponse({"error": "asset"}, status=400)

        entries = list(profile.watchlist or [])
        if any(entry["id"] == asset_id for entry in entries):
            return JsonResponse({"assets": entries, "size": profile.watchlist_size()})
        if len(entries) >= profile.watchlist_size():
            return JsonResponse(
                {"error": "limit", "size": profile.watchlist_size()}, status=409
            )

        try:
            entry = _lookup(asset_id)
        except client.BackendError as error:
            logger.error("Watchlist: the engine refused or failed: %s", error)
            return JsonResponse({"error": "unavailable"}, status=503)
        if entry is None:
            return JsonResponse({"error": "unknown"}, status=404)

        entries.append(entry)
        profile.watchlist = entries
        profile.save(update_fields=["watchlist"])
        return JsonResponse({"assets": entries, "size": profile.watchlist_size()})


@method_decorator(never_cache, name="dispatch")
class WatchlistRemoveView(View):
    """POST ``{"asset_id": <id>}`` to take an asset off the list."""

    http_method_names = ["post"]

    def post(self, request):
        """Remove the asset; an id not on the list is not an error.

        :return: :class:`django.http.JsonResponse`
        """
        profile = _profile(request)
        if profile is None:
            return JsonResponse({"error": "account"}, status=403)

        body = _posted(request)
        asset_id = _asset_id(body.get("asset_id")) if body is not None else None
        if asset_id is None:
            return JsonResponse({"error": "asset"}, status=400)

        entries = [entry for entry in profile.watchlist or [] if entry["id"] != asset_id]
        profile.watchlist = entries
        profile.save(update_fields=["watchlist"])
        return JsonResponse({"assets": entries, "size": profile.watchlist_size()})


@method_decorator(never_cache, name="dispatch")
class WatchlistSearchView(View):
    """GET ``?q=`` assets by name, unit or id, for the add box."""

    http_method_names = ["get"]

    def get(self, request):
        """Return ``{assets: [{id, unit, name, verified}]}``.

        :return: :class:`django.http.JsonResponse`
        """
        if _profile(request) is None:
            return JsonResponse({"error": "account"}, status=403)

        query = request.GET.get("q", "").strip()[:MAX_NAME]
        if not query:
            return JsonResponse({"assets": []})

        if not WatchlistRateThrottle().allow_request(request, self):
            return JsonResponse({"error": "throttled"}, status=429)

        try:
            matches = client.fetch_asset_matches(query, LOOKUP_SCOPES)
        except client.BackendError as error:
            logger.error("Watchlist search: the engine refused or failed: %s", error)
            return JsonResponse({"error": "unavailable"}, status=503)

        return JsonResponse(
            {
                "assets": [
                    {
                        "id": match["id"],
                        "unit": match.get("unit") or "",
                        "name": match.get("name") or "",
                        "verified": bool(match.get("verified")),
                    }
                    for match in matches
                    if _asset_id(match.get("id")) is not None
                ][:SEARCH_RESULTS]
            }
        )
