"""Open staking pools of an asset (request #25), over the engine's hourly index.

Providers, rules and reasons: docs/logbook.md, api/staking.py.
"""

import logging

from django.core.cache import cache
from django.utils.translation import gettext
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.response import Response

from api import client
from api.prices import KeylessPricesView
from api.schema import responses
from api.serializers import AssetStakingSerializer
from api.vestige import VestigeRateThrottle
from utils.constants.apiv2 import (
    ASSETS_TAG,
    PRICES_MAX_ASSET_ID,
    STAKING_CACHE_SECONDS,
    STAKING_DESCRIPTION,
    STAKING_PARAMETERS,
    STAKING_UNAVAILABLE_TEXT,
)

logger = logging.getLogger(__name__)

#: What a reader sees of an option; the engine's `asset_id` is the path's.
OPTION_FIELDS = ("provider", "name", "kind", "app_id", "url")


class AssetStakingRateThrottle(VestigeRateThrottle):
    """Per-IP throttle of the keyless staking endpoint."""

    scope = "asset-staking"


def public_staking(body):
    """Return the engine's answer with only the public fields of each option.

    :param body: engine's answer
    :type body: dict
    :return: dict
    """
    return {
        "asset_id": body.get("asset_id"),
        "options": [
            {field: option.get(field) for field in OPTION_FIELDS}
            for option in body.get("options") or []
        ],
    }


def cached_staking(asset_id):
    """Return `asset_id`'s staking options, cached for `STAKING_CACHE_SECONDS`.

    :param asset_id: Algorand standard asset identifier, 0 for ALGO
    :type asset_id: int
    :var key: cache key of the asset
    :type key: str
    :return: dict
    """
    key = f"staking:{asset_id}"
    body = cache.get(key)
    if body is None:
        body = public_staking(client.asset_staking(asset_id))
        cache.set(key, body, STAKING_CACHE_SECONDS)

    return body


@extend_schema_view(
    get=extend_schema(
        operation_id="AssetStaking",
        summary="Open staking pools and farms of an asset",
        description=STAKING_DESCRIPTION,
        parameters=STAKING_PARAMETERS,
        responses=responses(AssetStakingSerializer, 404, 429, 503),
        auth=[],
        tags=[ASSETS_TAG],
    )
)
class AssetStakingView(KeylessPricesView):
    """An asset's open staking pools, no token, any origin.

    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    throttle_classes = (AssetStakingRateThrottle,)

    def get(self, request, asset_id):
        """Return `asset_id`'s open staking pools.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param asset_id: Algorand standard asset identifier, 0 for ALGO
        :type asset_id: int
        :return: :class:`rest_framework.response.Response`
        """
        if not 0 <= asset_id <= PRICES_MAX_ASSET_ID:
            return Response(
                {"detail": gettext("No asset %(asset_id)s.") % {"asset_id": asset_id}}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            return Response(cached_staking(asset_id))

        except client.BackendError as error:
            logger.error("Asset staking: the engine refused or failed: %s", error)
            return Response(
                {"detail": STAKING_UNAVAILABLE_TEXT},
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
