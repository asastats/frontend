"""Maximum Value Engine value of an asset amount (request #48).

Rules and reasons: docs/logbook.md, api/value.py.
"""

import logging

from django.utils.translation import gettext
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api import client
from api.permissions import CanAccessApiPermission
from api.schema import responses
from api.serializers import AssetValueSerializer
from utils.constants.apiv2 import (
    ASSETS_TAG,
    VALUE_CURRENCIES,
    VALUE_DESCRIPTION,
    VALUE_PARAMETERS,
    VALUE_UNAVAILABLE_TEXT,
)

logger = logging.getLogger(__name__)


def _algo_usd():
    """Return ALGO's latest USD price, or None."""
    prices = client.prices_latest([0], "usd")
    price = prices[0].get("price") if prices else None
    return float(price) if price else None


@extend_schema_view(
    get=extend_schema(
        operation_id="AssetValue",
        summary="Maximum Value Engine value of an asset amount",
        description=VALUE_DESCRIPTION,
        parameters=VALUE_PARAMETERS,
        responses=responses(AssetValueSerializer, 400, 401, 403, 404, 503),
        tags=[ASSETS_TAG],
    )
)
class AssetValueView(APIView):
    """What selling an amount is worth now, split across the asset's pools.

    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    """

    permission_classes = (IsAuthenticated, CanAccessApiPermission)

    def get(self, request, asset_id):
        """Return `amount` of `asset_id` valued in ALGO or USD.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`rest_framework.response.Response`
        """
        raw = request.query_params.get("amount", "")
        currency = request.query_params.get("currency", "algo")
        # isdecimal alone accepts digits of other scripts
        if not (
            raw.isascii()
            and raw.isdecimal()
            and len(raw) <= 20
            and 0 < int(raw) < 2**64
        ):
            return Response(
                {
                    "detail": gettext(
                        "amount must be a positive whole number of base units."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if currency not in VALUE_CURRENCIES:
            return Response(
                {"detail": gettext("currency must be algo or usd.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            body = client.asset_value(asset_id, int(raw))
            rate = 1.0 if currency == "algo" else _algo_usd()
        except client.BackendError as error:
            if error.status_code in (400, 404):
                return Response({"detail": error.detail}, status=error.status_code)
            logger.error("Asset value: the engine refused or failed: %s", error)
            return Response(
                {"detail": VALUE_UNAVAILABLE_TEXT},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if rate is None:
            return Response(
                {"detail": VALUE_UNAVAILABLE_TEXT},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "asset_id": body["asset_id"],
                "amount": body["amount"],
                "currency": currency,
                "value": body["value_algo"] * rate,
                "proxy": bool(body.get("proxy")),
                "venues": [
                    {
                        "name": venue.get("name", ""),
                        "amount": venue.get("amount", 0),
                        "value": venue.get("value_algo", 0.0) * rate,
                    }
                    for venue in body.get("venues") or ()
                ],
            }
        )
