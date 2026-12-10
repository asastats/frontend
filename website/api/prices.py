"""Price history endpoints over the engine's candles.

Design and the reasons for the limits: docs/logbook.md, api/prices.py.
"""

import logging

from django.core.cache import cache
from django.utils.translation import gettext
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api import client
from api.permissions import CanAccessApiPermission
from api.schema import responses
from api.serializers import PriceCandlesSerializer
from api.tiers import PRICE_DEFAULT_BAND, price_band_for
from api.views import _etag_for
from api.vestige import RateLimitHeadersMixin, VestigeRateThrottle
from utils.constants.apiv2 import (
    PRICES_CANDLES_DESCRIPTION,
    PRICES_CANDLES_PARAMETERS,
    PRICES_CHART_RANGES,
    PRICES_CLOSED_CACHE_SECONDS,
    PRICES_DAILY_DESCRIPTION,
    PRICES_DAILY_PARAMETERS,
    PRICES_DEFAULT_CANDLES,
    PRICES_FREE_DAYS,
    PRICES_INTERVALS,
    PRICES_MAX_ASSET_ID,
    PRICES_MAX_CANDLES,
    PRICES_OPEN_CACHE_SECONDS,
    PRICES_QUOTES,
    PRICES_TAG,
    PRICES_UNAVAILABLE_TEXT,
)

logger = logging.getLogger(__name__)

#: Engine parameters in cache key order.
_CACHE_KEY_PARAMS = ("interval", "quote", "start", "end", "limit", "fill")


# # THROTTLES
class PriceTierThrottle(SimpleRateThrottle):
    """Per-user throttle of the keyed price endpoints, at the caller's band rate.

    :var PriceTierThrottle.scope: throttle scope key
    :type PriceTierThrottle.scope: str
    """

    scope = "prices"

    def get_rate(self):
        """Return the rate used before the caller is known.

        :return: str
        """
        return PRICE_DEFAULT_BAND["rate"]

    def allow_request(self, request, view):
        """Set the caller's band rate, then count the request.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param view: view being throttled
        :type view: :class:`rest_framework.views.APIView`
        :var profile: caller's profile, None for a broken account
        :type profile: :class:`core.models.Profile`
        :return: Boolean
        """
        profile = getattr(request.user, "profile", None)
        self.rate = price_band_for(getattr(profile, "permission", 0) or 0)["rate"]
        self.num_requests, self.duration = self.parse_rate(self.rate)
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        """Return the cache key of the caller's account.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param view: view being throttled
        :type view: :class:`rest_framework.views.APIView`
        :return: str
        """
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class FreePricesRateThrottle(VestigeRateThrottle):
    """Per-IP throttle of the keyless daily candles, apart from Vestige's."""

    scope = "prices-free"


class PriceChartRateThrottle(VestigeRateThrottle):
    """Per-IP throttle of the asset-row chart's candles."""

    scope = "prices-chart"


# # PARAMETERS
def _whole_number(params, name, low, high):
    """Return query parameter `name` as an integer from `low` to `high`, or None.

    :param params: request's query parameters
    :type params: :class:`django.http.QueryDict`
    :param name: parameter's name
    :type name: str
    :param low: smallest value accepted
    :type low: int
    :param high: largest value accepted
    :type high: int
    :var raw: parameter as sent
    :type raw: str
    :return: int or None
    """
    raw = (params.get(name) or "").strip()
    if not raw:
        return None

    # isdecimal alone accepts digits of other scripts
    if not (raw.isascii() and raw.isdecimal() and len(raw) <= 20):
        raise ValidationError({"detail": gettext("%(name)s must be a whole number.") % {"name": name}})

    if not low <= int(raw) <= high:
        raise ValidationError({"detail": gettext("%(name)s must be from %(low)s to %(high)s.")
            % {"name": name, "low": low, "high": high}})

    return int(raw)


def _choice(params, name, choices, default):
    """Return query parameter `name` if it is one of `choices`, else refuse.

    :param params: request's query parameters
    :type params: :class:`django.http.QueryDict`
    :param name: parameter's name
    :type name: str
    :param choices: accepted values
    :type choices: tuple
    :param default: value of an absent parameter
    :type default: str
    :var value: parameter as sent
    :type value: str
    :return: str
    """
    value = (params.get(name) or default).strip()
    if name == "quote":
        value = value.lower()

    if value not in choices:
        raise ValidationError(
            {
                "detail": gettext("%(name)s must be one of: %(choices)s.")
                % {"name": name, "choices": ", ".join(choices)}
            }
        )

    return value


def _fill(params):
    """Return query parameter `fill` as "true" or "false".

    :param params: request's query parameters
    :type params: :class:`django.http.QueryDict`
    :var raw: parameter as sent, lower case
    :type raw: str
    :return: str
    """
    raw = (params.get("fill") or "false").strip().lower()
    if raw not in ("true", "false", "1", "0"):
        raise ValidationError({"detail": gettext("fill must be true or false.")})

    return "true" if raw in ("true", "1") else "false"


def candle_params(params):
    """Return the engine parameters of a keyed candles request, checked.

    :param params: request's query parameters
    :type params: :class:`django.http.QueryDict`
    :var limit: buckets asked for
    :type limit: int or None
    :return: dict
    """
    limit = _whole_number(params, "limit", 1, PRICES_MAX_CANDLES)
    engine = {
        "interval": _choice(params, "interval", PRICES_INTERVALS, "1d"),
        "quote": _choice(params, "quote", PRICES_QUOTES, "usd"),
        "limit": PRICES_DEFAULT_CANDLES if limit is None else limit,
        "fill": _fill(params),
    }
    # bounds are the engine's to check: it knows `as_of` and the clock
    for name in ("start", "end"):
        value = _whole_number(params, name, 0, 2**63 - 1)
        if value is not None:
            engine[name] = value

    return engine


# # ENGINE CALL
def cached_candles(asset_id, params):
    """Return the engine's page of candles for `params`, cached unless refused.

    :param asset_id: Algorand standard asset identifier, 0 for ALGO
    :type asset_id: int
    :param params: checked engine parameters
    :type params: dict
    :var key: cache key of this exact request
    :type key: str
    :var body: engine's answer
    :type body: dict
    :var closed: can no later price change this answer
    :type closed: Boolean
    :return: dict
    """
    key = f"prices:candles:{asset_id}:" + ":".join(
        str(params.get(name, "")) for name in _CACHE_KEY_PARAMS
    )
    body = cache.get(key)
    if body is None:
        body = client.price_candles(asset_id, params)
        closed = "end" in params and params["end"] <= (body.get("as_of") or 0)
        cache.set(
            key,
            body,
            PRICES_CLOSED_CACHE_SECONDS if closed else PRICES_OPEN_CACHE_SECONDS,
        )

    return body


def candles_response(request, asset_id, params):
    """Return the response to a candles request: the page, 304, or a refusal.

    :param request: incoming DRF request
    :type request: :class:`rest_framework.request.Request`
    :param asset_id: Algorand standard asset identifier, 0 for ALGO
    :type asset_id: int
    :param params: checked engine parameters
    :type params: dict
    :var body: page of candles
    :type body: dict
    :var etag: strong ETag of `body`
    :type etag: str
    :return: :class:`rest_framework.response.Response`
    """
    if asset_id > PRICES_MAX_ASSET_ID:
        return Response(
            {
                "detail": gettext("No market price history for asset %(asset_id)s.")
                % {"asset_id": asset_id}
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        body = cached_candles(asset_id, params)
    except client.BackendError as error:
        if error.status_code in (400, 404) and isinstance(error.detail, str):
            return Response({"detail": error.detail}, status=error.status_code)

        logger.error("Price candles: the engine refused or failed: %s", error)
        return Response(
            {"detail": PRICES_UNAVAILABLE_TEXT},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    etag = _etag_for(body)
    if etag and request.headers.get("If-None-Match") == etag:
        response = Response(status=status.HTTP_304_NOT_MODIFIED)
    else:
        response = Response(body)

    if etag:
        response["ETag"] = etag

    return response


# # VIEWS
@extend_schema_view(
    get=extend_schema(
        operation_id="PriceCandles",
        summary="Price candles of an asset",
        description=PRICES_CANDLES_DESCRIPTION,
        parameters=PRICES_CANDLES_PARAMETERS,
        responses=responses(
            PriceCandlesSerializer, 304, 400, 401, 403, 404, 429, 503
        ),
        tags=[PRICES_TAG],
    )
)
class PriceCandlesView(RateLimitHeadersMixin, APIView):
    """Any interval and range of an asset's candles, for a paid API tier.

    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    permission_classes = (IsAuthenticated, CanAccessApiPermission)
    throttle_classes = (PriceTierThrottle,)

    def get(self, request, asset_id):
        """Return one page of `asset_id`'s candles.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier, 0 for ALGO
        :type asset_id: int
        :return: :class:`rest_framework.response.Response`
        """
        return candles_response(request, asset_id, candle_params(request.query_params))


class KeylessPricesView(RateLimitHeadersMixin, APIView):
    """Base of the keyless price views: no token looked at, JSON only.

    :var authentication_classes: none, a token sent is not looked at
    :type authentication_classes: tuple
    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    :var renderer_classes: collection of DRF renderer classes
    :type renderer_classes: tuple
    """

    authentication_classes = ()
    permission_classes = (AllowAny,)
    renderer_classes = (JSONRenderer,)


@extend_schema_view(
    get=extend_schema(
        operation_id="PriceDaily",
        summary=f"Daily price candles of an asset, last {PRICES_FREE_DAYS} days",
        description=PRICES_DAILY_DESCRIPTION,
        parameters=PRICES_DAILY_PARAMETERS,
        responses=responses(PriceCandlesSerializer, 304, 400, 404, 429, 503),
        auth=[],
        tags=[PRICES_TAG],
    )
)
class PriceDailyView(KeylessPricesView):
    """Daily candles of the last `PRICES_FREE_DAYS` days, no token, any origin.

    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    throttle_classes = (FreePricesRateThrottle,)

    def get(self, request, asset_id):
        """Return `asset_id`'s daily candles of the last `PRICES_FREE_DAYS` days.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier, 0 for ALGO
        :type asset_id: int
        :return: :class:`rest_framework.response.Response`
        """
        params = request.query_params
        return candles_response(
            request,
            asset_id,
            {
                "interval": "1d",
                "quote": _choice(params, "quote", PRICES_QUOTES, "usd"),
                "limit": PRICES_FREE_DAYS,
                "fill": _fill(params),
            },
        )

    def finalize_response(self, request, response, *args, **kwargs):
        """Add the CORS header to `response`.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param response: view's response
        :type response: :class:`rest_framework.response.Response`
        :return: :class:`rest_framework.response.Response`
        """
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Access-Control-Allow-Origin"] = "*"
        return response


@extend_schema(exclude=True)
class PriceChartView(KeylessPricesView):
    """Candles for the address page's asset-row chart, same origin only.

    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    throttle_classes = (PriceChartRateThrottle,)

    def get(self, request, asset_id):
        """Return `asset_id`'s candles over the chart range asked for.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier, 0 for ALGO
        :type asset_id: int
        :var interval: bucket length of the range
        :type interval: str
        :var limit: candles in the range
        :type limit: int
        :return: :class:`rest_framework.response.Response`
        """
        params = request.query_params
        interval, limit = PRICES_CHART_RANGES[
            _choice(params, "range", tuple(PRICES_CHART_RANGES), "7d")
        ]
        return candles_response(
            request,
            asset_id,
            {
                "interval": interval,
                "quote": _choice(params, "quote", PRICES_QUOTES, "usd"),
                "limit": limit,
                "fill": "false",
            },
        )
