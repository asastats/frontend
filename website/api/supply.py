"""Circulating supply of an asset (request #13), over the engine's figures.

Rules and reasons: docs/logbook.md, api/supply.py.
"""

import logging
from decimal import Decimal

from django.core.cache import cache
from django.utils.translation import gettext
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.response import Response

from api import client
from api.prices import KeylessPricesView
from api.schema import responses
from api.serializers import AssetSupplySerializer
from api.vestige import VestigeRateThrottle
from utils.constants.apiv2 import (
    ASSETS_TAG,
    PRICES_MAX_ASSET_ID,
    SUPPLY_CACHE_SECONDS,
    SUPPLY_DESCRIPTION,
    SUPPLY_PARAMETERS,
    SUPPLY_UNAVAILABLE_TEXT,
)

logger = logging.getLogger(__name__)


class AssetSupplyRateThrottle(VestigeRateThrottle):
    """Per-IP throttle of the keyless supply endpoint."""

    scope = "asset-supply"


def _whole(amount, decimals):
    """Return base-unit `amount` as a decimal string of whole tokens, None kept.

    :param amount: amount in base units
    :type amount: int or None
    :param decimals: asset's decimals
    :type decimals: int
    :return: str or None
    """
    if amount is None:
        return None

    return f"{Decimal(int(amount)).scaleb(-decimals):.{decimals}f}"


def public_supply(body):
    """Return the engine's supply answer in whole tokens, with the share.

    :param body: engine's answer, base units
    :type body: dict
    :var decimals: asset's decimals
    :type decimals: int
    :var total: total supply in base units
    :type total: int
    :return: dict
    """
    decimals = int(body.get("decimals") or 0)
    total = int(body.get("total") or 0)
    circulating = int(body.get("circulating") or 0)
    return {
        "asset_id": body.get("asset_id"),
        "decimals": decimals,
        "total": _whole(total, decimals),
        "circulating": _whole(circulating, decimals),
        "circulating_share": round(100 * circulating / total, 2) if total else 0.0,
        "method": body.get("method"),
        "reserve": _whole(body.get("reserve"), decimals),
        "burned": _whole(body.get("burned"), decimals),
    }


def cached_supply(asset_id):
    """Return `asset_id`'s public supply figures, cached for `SUPPLY_CACHE_SECONDS`.

    :param asset_id: Algorand standard asset identifier
    :type asset_id: int
    :var key: cache key of the asset
    :type key: str
    :return: dict
    """
    key = f"supply:{asset_id}"
    body = cache.get(key)
    if body is None:
        body = public_supply(client.asset_supply(asset_id))
        cache.set(key, body, SUPPLY_CACHE_SECONDS)

    return body


@extend_schema_view(
    get=extend_schema(
        operation_id="AssetSupply",
        summary="Total and circulating supply of an asset",
        description=SUPPLY_DESCRIPTION,
        parameters=SUPPLY_PARAMETERS,
        responses=responses(AssetSupplySerializer, 404, 429, 503),
        auth=[],
        tags=[ASSETS_TAG],
    )
)
class AssetSupplyView(KeylessPricesView):
    """An asset's total and circulating supply, no token, any origin.

    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    throttle_classes = (AssetSupplyRateThrottle,)

    def get(self, request, asset_id):
        """Return `asset_id`'s supply figures.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`rest_framework.response.Response`
        """
        if not 0 < asset_id <= PRICES_MAX_ASSET_ID:
            return Response(
                {"detail": gettext("No asset %(asset_id)s.") % {"asset_id": asset_id}}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            return Response(cached_supply(asset_id))

        except client.BackendError as error:
            if error.status_code == 404:
                return Response(
                    {"detail": gettext("No asset %(asset_id)s.") % {"asset_id": asset_id}},
                    status=status.HTTP_404_NOT_FOUND,
                )

            logger.error("Asset supply: the engine refused or failed: %s", error)
            return Response(
                {"detail": SUPPLY_UNAVAILABLE_TEXT},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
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
