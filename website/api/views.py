"""Module containing core app's views."""

import hashlib
import json
import logging
from decimal import Decimal

from algosdk.constants import ADDRESS_LEN
from django.utils.decorators import method_decorator
from django.utils.functional import Promise
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api import live
from api.client import BackendError
from api.helpers import (
    validate_address,
    validate_bundle,
    validate_nfd_name,
    validate_raw_addresses,
)
from api.main import (
    account_entities,
    fetch_and_serialize_account,
    filtered_asaitem,
    filtered_nftcollection,
    filtered_nftitem,
    processed_account,
    processed_asaitems,
    processed_nftcollections,
    processed_nftitems,
    resolved_nft_links,
)
from api.permissions import CanAccessApiPermission
from api.schema import (
    ACCOUNT_STATUSES,
    ERROR_RESPONSES,
    ONE_ASA,
    ONE_NFT,
    ONE_NFT_COLLECTION,
    responses,
)
from api.serializers import (
    AsaItemSerializer,
    BundleHashFromAddressesSerializer,
    BundleHashSerializer,
    EntitiesSerializer,
    EvaluatedAccountSerializer,
    NfdNameSerializer,
    NftCollectionSerializer,
    NftItemSerializer,
    NftSaleTypeQuerySerializer,
)
from api.tiers import enforce_address_limit
from api.translation import translated_engine_text
from utils.constants.api import API_GLOBAL_SETTINGS, BUNDLE_NAME_NOT_AVAILABLE
from utils.constants.apiv2 import (
    ACCOUNT_ASAS_ASSET_PARAMETERS,
    ACCOUNT_ASAS_PARAMETERS,
    ACCOUNT_NFTS_ASSET_PARAMETERS,
    ACCOUNT_NFTS_PARAMETERS,
    ACCOUNT_PARAMETERS,
    ADDRESS_ASAS_ASSET_DESCRIPTION,
    ADDRESS_ASAS_DESCRIPTION,
    ADDRESS_DESCRIPTION,
    ADDRESS_ENTITIES_DESCRIPTION,
    ADDRESS_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
    ADDRESS_NFTCOLLECTIONS_DESCRIPTION,
    ADDRESS_NFTS_ASSET_DESCRIPTION,
    ADDRESS_NFTS_DESCRIPTION,
    BUNDLE_ASAS_ASSET_DESCRIPTION,
    BUNDLE_ASAS_DESCRIPTION,
    BUNDLE_DESCRIPTION,
    BUNDLE_ENTITIES_DESCRIPTION,
    BUNDLE_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
    BUNDLE_NFTCOLLECTIONS_DESCRIPTION,
    BUNDLE_NFTS_ASSET_DESCRIPTION,
    BUNDLE_NFTS_DESCRIPTION,
    LANG_PARAMETER,
    NFD_NAME_ASAS_ASSET_DESCRIPTION,
    NFD_NAME_ASAS_DESCRIPTION,
    NFD_NAME_DESCRIPTION,
    NFD_NAME_ENTITIES_DESCRIPTION,
    NFD_NAME_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
    NFD_NAME_NFTCOLLECTIONS_DESCRIPTION,
    NFD_NAME_NFTS_ASSET_DESCRIPTION,
    NFD_NAME_NFTS_DESCRIPTION,
    RAW_POST_DESCRIPTION,
    SETTINGS_DESCRIPTION,
    VALUE_UNAVAILABLE_TEXT,
)
from utils.helpers import check_bundle_addresses, create_bundle

logger = logging.getLogger(__name__)


def _etag_default(value):
    """Return `value` as text, refusing a type whose text is not its content.

    Never plain `str`: an iterator's text is its memory address.

    :param value: value json cannot encode
    :type value: object
    :return: str
    """
    if isinstance(value, (Decimal, Promise)):
        return str(value)

    raise TypeError(f"{type(value).__name__} has no stable text")


def _etag_for(serialized_data):
    """Return a strong ETag for this response body, or "" if it cannot be made.

    Hashed over the *data* rather than the rendered bytes: DRF renders lazily
    and the renderer is deterministic for a given structure, so the two are
    equivalent and this one exists before the response does.

    `sort_keys` because an ETag that changed with worker identity would never
    match. A body that cannot be serialized is one this offers no ETag for.

    :param serialized_data: the response body, before rendering
    :type serialized_data: dict or list
    :return: str
    """
    try:
        encoded = json.dumps(
            serialized_data, sort_keys=True, default=_etag_default, separators=(",", ":")
        ).encode()
    except (TypeError, ValueError) as error:  # noqa: BLE001 - see above
        logger.warning("api etag not computable: %s", error)
        return ""
    return f'"{hashlib.blake2b(encoded, digest_size=16).hexdigest()}"'


@extend_schema_view(
    get=extend_schema(
        request=BundleHashSerializer,  # noqa: F821 (already imported in your file)
        responses=responses(EvaluatedAccountSerializer, *ACCOUNT_STATUSES),  # noqa: F821
        tags=["Account"],
    )
)
@method_decorator(csrf_protect, name="dispatch")
class BaseAddressView(APIView):
    """API view for presenting account data.

    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    """

    permission_classes = (IsAuthenticated, CanAccessApiPermission)  # noqa: F821

    def get(self, request, **kwargs):
        """Call rendering document routine using request's data.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from provided addresses or single address
        :type bundle: str
        :var addresses: space-joined addresses resolved for a multi-address bundle
        :type addresses: str
        :var asset_id: Algorand standard asset identifier
        :type asset_id: int
        :var nft_id: Algorand standard asset identifier
        :type nft_id: int
        :var collection: NFT collection name
        :type collection: str
        :var entities: should account entities be returned or not
        :type entities: Boolean
        :var serialized_data: serialized data ready to initialize response with
        :type serialized_data: dict
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        asset_id = kwargs.pop("asset_id", None)
        nft_id = kwargs.pop("nft_id", None)
        collection = kwargs.pop("collection", None)
        entities = kwargs.pop("entities", None)

        # Single address: the value is the address itself -> no lookup needed.
        # Bundle hash: resolve to the addresses the backend needs to fetch.
        addresses = "" if len(bundle) == ADDRESS_LEN else check_bundle_addresses(bundle)

        # Checked after the bundle resolves, because a 40-character hash says
        # nothing about its width until Redis has been asked - so the limit
        # cannot live in a URL validator.
        if addresses:
            enforce_address_limit(request, addresses)

        # **Asking is what makes the page fresh and is the same call that
        # bounds it.** Subscribing puts the page in front of the live pass and
        # charges it to this caller's warm set; over the cap `subscribe`
        # returns False and the answer comes off the cached path rather than
        # erroring. The snapshot lands one block later, so a caller's first
        # request is always the cached one.
        # `request.user` is absent on a bare WSGIRequest, and reaching for it
        # directly is how a subscription becomes a 500. Absent reads as no
        # entitlement, which is the cached path.
        user = getattr(request, "user", None)
        permission = getattr(getattr(user, "profile", None), "permission", 0)
        fresh = live.subscribe(bundle, addresses, getattr(user, "pk", None), permission)

        try:
            serialized_data = resolved_nft_links(
                fetch_and_serialize_account(bundle, addresses, fresh=fresh)
            )
        except BackendError as error:
            if error.status_code in (400, 404) and isinstance(error.detail, str):
                return Response({"detail": error.detail}, status=error.status_code)

            logger.error("Account: the engine refused or failed: %s", error)
            return Response(
                {"detail": VALUE_UNAVAILABLE_TEXT},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if asset_id is True:
            serialized_data = processed_asaitems(
                serialized_data, request.GET
            )  # noqa: F821
        elif asset_id is not None:
            serialized_data = filtered_asaitem(
                asset_id, serialized_data, request.GET
            )  # noqa: F821
        elif nft_id is True:
            serialized_data = processed_nftitems(
                serialized_data, request.GET
            )  # noqa: F821
        elif nft_id is not None:
            serialized_data = filtered_nftitem(
                nft_id, serialized_data, request.GET
            )  # noqa: F821
        elif collection is True:
            serialized_data = processed_nftcollections(
                serialized_data, request.GET
            )  # noqa: F821
        elif collection is not None:
            serialized_data = filtered_nftcollection(
                collection, serialized_data, request.GET  # noqa: F821
            )
        elif entities is not None:
            # Before: entities drop `name_phrase`.
            serialized_data = account_entities(translated_engine_text(serialized_data))
        else:
            serialized_data = processed_account(
                serialized_data, request.GET
            )  # noqa: F821

        # After the filters, which match the English `program` and `type`.
        if entities is None:
            serialized_data = translated_engine_text(serialized_data)

        # **A bound on the caller who polls faster than blocks**, not a
        # compression scheme: a re-price moves some figure most blocks, so what
        # this collapses is the request made twice between re-prices.
        #
        # Keyed on the body and not on the round. The round advances every
        # block whether or not this page changed, so a round ETag would report
        # a change for a page that is byte-identical.
        etag = _etag_for(serialized_data)
        if etag and request.headers.get("If-None-Match") == etag:
            response = Response(status=status.HTTP_304_NOT_MODIFIED)
        else:
            response = Response(serialized_data, status=status.HTTP_200_OK)
        if etag:
            response["ETag"] = etag
        # **Says what the cap decided, without refusing anybody.** Downgrading
        # freshness is the degradation that matches what was oversubscribed;
        # refusing an entitled caller who merely asked for more breadth than
        # their plan keeps warm would turn a working integration into an
        # outage.
        #
        # Only for tiers that were sold freshness, or the header is noise. It
        # reports the *subscription* rather than this response's provenance, so
        # the first request after subscribing is cached with `warm=1` - a
        # transient that resolves itself, unlike being over the cap.
        #
        # Set on a 304 as well as a 200: the caller polling with
        # `If-None-Match` is the one who wants to know.
        if live.wants_block_time(permission):
            response["X-ASAStats-Warm"] = "1" if fresh else "0"
        return response


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddress",
        description=ADDRESS_DESCRIPTION,
        summary="Evaluate public Algorand address",
        request=BundleHashSerializer,
        responses=responses(EvaluatedAccountSerializer, *ACCOUNT_STATUSES),
        parameters=ACCOUNT_PARAMETERS,
        tags=["Account"],
    )
)
class AddressView(BaseAddressView):
    """API view used to evaluate single public Algorand address."""

    def get(self, request, **kwargs):
        """Call rendering document routine using request's data.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var address: public Algorand address
        :type address: str
        :return: :class:`Response`
        """
        address = kwargs.pop("address", "")
        return super().get(request, bundle=validate_address(address), **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressAsas",
        description=ADDRESS_ASAS_DESCRIPTION,
        summary="Evaluate address' ASA items",
        request=BundleHashSerializer,
        responses=responses(AsaItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_ASAS_PARAMETERS,
        tags=["ASA"],
    ),
)
class AddressViewAsas(BaseAddressView):
    """API view used to evaluate address' ASA items."""

    def get(self, request, **kwargs):
        """Evaluate address and return ASA items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var address: public Algorand address
        :type address: str
        :var asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`Response`
        """
        address = kwargs.pop("address", "")
        asset_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_address(address), asset_id=asset_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressAsasAsset",
        description=ADDRESS_ASAS_ASSET_DESCRIPTION,
        summary="Address' single ASA item",
        request=BundleHashSerializer,
        responses=ONE_ASA,
        parameters=ACCOUNT_ASAS_ASSET_PARAMETERS,
        tags=["ASA"],
    ),
)
class AddressViewAsasAsset(AddressViewAsas):
    """API view used to evaluate address' single ASA item."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressNfts",
        description=ADDRESS_NFTS_DESCRIPTION,
        summary="Evaluate address' NFT items",
        request=BundleHashSerializer,
        responses=responses(NftItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class AddressViewNfts(BaseAddressView):
    """API view used to evaluate address' NFT items."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var address: public Algorand address
        :type address: str
        :var nft_id: Algorand standard asset identifier
        :type nft_id: int
        :return: :class:`Response`
        """
        address = kwargs.pop("address", "")
        nft_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_address(address), nft_id=nft_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressNftsAsset",
        description=ADDRESS_NFTS_ASSET_DESCRIPTION,
        summary="Address' single NFT item",
        request=BundleHashSerializer,
        responses=ONE_NFT,
        parameters=ACCOUNT_NFTS_ASSET_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class AddressViewNftsAsset(AddressViewNfts):
    """API view used to evaluate address' single NFT item."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressNftCollections",
        description=ADDRESS_NFTCOLLECTIONS_DESCRIPTION,
        summary="Evaluate address' NFT collections",
        request=BundleHashSerializer,
        responses=responses(NftCollectionSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class AddressViewNftCollections(BaseAddressView):
    """API view used to evaluate address' NFT collections."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var address: public Algorand address
        :type address: str
        :var collection: NFT collection name
        :type collection: str
        :return: :class:`Response`
        """
        address = kwargs.pop("address", "")
        collection = kwargs.pop("name")
        return super().get(
            request, bundle=validate_address(address), collection=collection, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateAddressNftCollectionsCollection",
        description=ADDRESS_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
        summary="Evaluate address' single NFT collection",
        request=BundleHashSerializer,
        responses=ONE_NFT_COLLECTION,
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class AddressViewNftCollectionsCollection(AddressViewNftCollections):
    """API view used to evaluate address' single NFT collection."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT collection response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="AddressEntities",
        description=ADDRESS_ENTITIES_DESCRIPTION,
        parameters=[LANG_PARAMETER],
        summary="Return all address' entities",
        request=BundleHashSerializer,
        responses=responses(EntitiesSerializer, *ACCOUNT_STATUSES),
        tags=["Account"],
    ),
)
class AddressEntities(BaseAddressView):
    """API view used to return all program entities found in account."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var address: public Algorand address
        :type address: str
        :return: :class:`Response`
        """
        address = kwargs.pop("address", "")
        return super().get(
            request, bundle=validate_address(address), entities=True, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleName",
        description="Evaluates bundle name (coming soon).",
        summary="Evaluate bundle name (coming soon)",
        request=BundleHashSerializer,
        responses={status: ERROR_RESPONSES[status] for status in (401, 404)},
        tags=["Account"],
    )
)
class BundleNameView(APIView):
    """API view that will be used to evaluate bundle name."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        """Answer 404 until bundle names are served here (it was a 500).

        :raises: :class:`rest_framework.exceptions.NotFound`
        """
        raise NotFound(BUNDLE_NAME_NOT_AVAILABLE)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleHash",
        description=BUNDLE_DESCRIPTION,
        summary="Evaluate bundle hash",
        request=BundleHashSerializer,
        responses=responses(EvaluatedAccountSerializer, *ACCOUNT_STATUSES),
        parameters=ACCOUNT_PARAMETERS,
        tags=["Account"],
    )
)
class BundleView(BaseAddressView):
    """API view used to evaluate collection of Algorand addresses and/or .algo names."""

    def get(self, request, **kwargs):
        """Evaluate bundle hash and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from addresses
        :type bundle: str
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        return super().get(request, bundle=validate_bundle(bundle), **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleAsas",
        description=BUNDLE_ASAS_DESCRIPTION,
        summary="Evaluate bundle's ASA items",
        request=BundleHashSerializer,
        responses=responses(AsaItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_ASAS_PARAMETERS,
        tags=["ASA"],
    ),
)
class BundleViewAsas(BaseAddressView):
    """API view used to evaluate bundle's ASA items."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return ASA items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from addresses
        :type bundle: str
        :var asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        asset_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_bundle(bundle), asset_id=asset_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleAsasAsset",
        description=BUNDLE_ASAS_ASSET_DESCRIPTION,
        summary="Evaluate bundle's single ASA item",
        request=BundleHashSerializer,
        responses=ONE_ASA,
        parameters=ACCOUNT_ASAS_ASSET_PARAMETERS,
        tags=["ASA"],
    ),
)
class BundleViewAsasAsset(BundleViewAsas):
    """API view used to evaluate bundle's single ASA item."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleNfts",
        description=BUNDLE_NFTS_DESCRIPTION,
        summary="Evaluate bundle's NFT items",
        request=BundleHashSerializer,
        responses=responses(NftItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class BundleViewNfts(BaseAddressView):
    """API view used to evaluate bundle's NFT items."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return NFT items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from addresses
        :type bundle: str
        :var nft_id: Algorand standard asset identifier
        :type nft_id: int
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        nft_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_bundle(bundle), nft_id=nft_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleNftsAsset",
        description=BUNDLE_NFTS_ASSET_DESCRIPTION,
        summary="Evaluate bundle's single NFT item",
        request=BundleHashSerializer,
        responses=ONE_NFT,
        parameters=ACCOUNT_NFTS_ASSET_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class BundleViewNftsAsset(BundleViewNfts):
    """API view used to evaluate bundle's single NFT item."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleNftCollections",
        description=BUNDLE_NFTCOLLECTIONS_DESCRIPTION,
        summary="Evaluate bundle's NFT collections",
        request=BundleHashSerializer,
        responses=responses(NftCollectionSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class BundleViewNftCollections(BaseAddressView):
    """API view used to evaluate bundle's NFT collections."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from addresses
        :type bundle: str
        :var collection: NFT collection name
        :type collection: str
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        collection = kwargs.pop("name")
        return super().get(
            request, bundle=validate_bundle(bundle), collection=collection, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateBundleNftCollectionsCollection",
        description=BUNDLE_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
        summary="Evaluate bundle's single NFT collection",
        request=BundleHashSerializer,
        responses=ONE_NFT_COLLECTION,
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class BundleViewNftCollectionsCollection(BundleViewNftCollections):
    """API view used to evaluate bundle's single NFT collection."""

    def get(self, request, **kwargs):
        """Evaluate bundle and return NFT collection response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="BundleEntities",
        description=BUNDLE_ENTITIES_DESCRIPTION,
        parameters=[LANG_PARAMETER],
        summary="Return all bundle's entities",
        request=BundleHashSerializer,
        responses=responses(EntitiesSerializer, *ACCOUNT_STATUSES),
        tags=["Account"],
    ),
)
class BundleEntities(BaseAddressView):
    """API view used to return all program entities found in account."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var bundle: hash made from addresses
        :type bundle: str
        :return: :class:`Response`
        """
        bundle = kwargs.pop("bundle", "")
        return super().get(
            request, bundle=validate_bundle(bundle), entities=True, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdName",
        description=NFD_NAME_DESCRIPTION,
        summary="Evaluate .algo name",
        request=NfdNameSerializer,
        responses=responses(EvaluatedAccountSerializer, *ACCOUNT_STATUSES),
        parameters=ACCOUNT_PARAMETERS,
        tags=["Account"],
    )
)
class NfdNameView(BaseAddressView):
    """API view used to evaluate NFD .algo name."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var nfd_name: NFDomains .algo name
        :type nfd_name: str
        :return: :class:`Response`
        """
        nfd_name = kwargs.pop("nfd_name", "")
        return super().get(request, bundle=validate_nfd_name(nfd_name), **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameAsas",
        description=NFD_NAME_ASAS_DESCRIPTION,
        summary="Evaluate .algo name's ASA items",
        request=BundleHashSerializer,
        responses=responses(AsaItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_ASAS_PARAMETERS,
        tags=["ASA"],
    ),
)
class NfdNameViewAsas(BaseAddressView):
    """API view used to evaluate NFD .algo name's ASA items."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return ASA items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var nfd_name: NFDomains .algo name
        :type nfd_name: str
        :var asset_id: Algorand standard asset identifier
        :type asset_id: int
        :return: :class:`Response`
        """
        nfd_name = kwargs.pop("nfd_name", "")
        asset_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_nfd_name(nfd_name), asset_id=asset_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameAsasAsset",
        description=NFD_NAME_ASAS_ASSET_DESCRIPTION,
        summary="Evaluate .algo name's single ASA item",
        request=BundleHashSerializer,
        responses=ONE_ASA,
        parameters=ACCOUNT_ASAS_ASSET_PARAMETERS,
        tags=["ASA"],
    ),
)
class NfdNameViewAsasAsset(NfdNameViewAsas):
    """API view used to evaluate NFD .algo name's single ASA item."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameNfts",
        description=NFD_NAME_NFTS_DESCRIPTION,
        summary="Evaluate .algo name's NFT items",
        request=BundleHashSerializer,
        responses=responses(NftItemSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class NfdNameViewNfts(BaseAddressView):
    """API view used to evaluate NFD .algo name's NFT items."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return NFT items response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var nfd_name: NFDomains .algo name
        :type nfd_name: str
        :var nft_id: Algorand standard asset identifier
        :type nft_id: int
        :return: :class:`Response`
        """
        nfd_name = kwargs.pop("nfd_name", "")
        nft_id = kwargs.pop("id")
        return super().get(
            request, bundle=validate_nfd_name(nfd_name), nft_id=nft_id, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameNftsAsset",
        description=NFD_NAME_NFTS_ASSET_DESCRIPTION,
        summary="Evaluate .algo name's single NFT item",
        request=BundleHashSerializer,
        responses=ONE_NFT,
        parameters=ACCOUNT_NFTS_ASSET_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class NfdNameViewNftsAsset(NfdNameViewNfts):
    """API view used to evaluate NFD .algo name's single NFT item."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameNftCollections",
        description=NFD_NAME_NFTCOLLECTIONS_DESCRIPTION,
        summary="Evaluate .algo name's NFT collections",
        request=BundleHashSerializer,
        responses=responses(NftCollectionSerializer(many=True), *ACCOUNT_STATUSES),
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class NfdNameViewNftCollections(BaseAddressView):
    """API view used to evaluate NFD .algo name's NFT collections."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var nfd_name: NFDomains .algo name
        :type nfd_name: str
        :var collection: NFT collection name
        :type collection: str
        :return: :class:`Response`
        """
        nfd_name = kwargs.pop("nfd_name", "")
        collection = kwargs.pop("name")
        return super().get(
            request, bundle=validate_nfd_name(nfd_name), collection=collection, **kwargs
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="EvaluateNfdNameNftCollectionsCollection",
        description=NFD_NAME_NFTCOLLECTIONS_COLLECTION_DESCRIPTION,
        summary="Evaluate .algo name's single NFT collection",
        request=BundleHashSerializer,
        responses=ONE_NFT_COLLECTION,
        parameters=ACCOUNT_NFTS_PARAMETERS + [NftSaleTypeQuerySerializer],
        tags=["NFT"],
    ),
)
class NfdNameViewNftCollectionsCollection(NfdNameViewNftCollections):
    """API view used to evaluate NFD .algo name's single NFT collection."""

    def get(self, request, **kwargs):
        """Evaluate NFD name and return NFT collection response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return super().get(request, **kwargs)


@extend_schema_view(
    get=extend_schema(
        operation_id="NfdNameEntities",
        description=NFD_NAME_ENTITIES_DESCRIPTION,
        parameters=[LANG_PARAMETER],
        summary="Return all .algo name entities",
        request=BundleHashSerializer,
        responses=responses(EntitiesSerializer, *ACCOUNT_STATUSES),
        tags=["Account"],
    ),
)
class NfdNameEntities(BaseAddressView):
    """API view used to return all program entities found in account."""

    def get(self, request, **kwargs):
        """Evaluate address and return NFT collections response object.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var nfd_name: NFDomains .algo name
        :type nfd_name: str
        :return: :class:`Response`
        """
        nfd_name = kwargs.pop("nfd_name", "")
        return super().get(
            request, bundle=validate_nfd_name(nfd_name), entities=True, **kwargs
        )


@extend_schema_view(
    post=extend_schema(
        operation_id="RetrieveBundleHash",
        description=RAW_POST_DESCRIPTION,
        summary="Return bundle hash",
        request=BundleHashFromAddressesSerializer,
        responses=responses(BundleHashSerializer, 400, 401, 403, 404),
        tags=["Account"],
    )
)
class RawPostView(APIView):
    """API view used to return bundle hash created from provided addresses.

    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    """

    permission_classes = (IsAuthenticated, CanAccessApiPermission)

    def post(self, request, **kwargs):
        """Check and return address or bundle from request's data.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var addresses: collection of addresses and .algo names
        :type addresses: str
        :var serialized_bundle: serialized evaluated bundle
        :type serialized_bundle: :class:`BundleHashSerializer`
        :return: :class:`Response`
        """
        data = request.data if isinstance(request.data, dict) else {}
        addresses = validate_raw_addresses(data.get("addresses"))
        serialized_bundle = BundleHashSerializer(
            {"bundle": create_bundle(addresses) if " " in addresses else addresses}
        )
        return Response(serialized_bundle.data, status=status.HTTP_200_OK)


@extend_schema_view(
    get=extend_schema(
        operation_id="RetrieveSettings",
        description=SETTINGS_DESCRIPTION,
        summary="Return global settings",
        responses=responses(OpenApiTypes.OBJECT, 401, 403, 404),
        tags=["Account"],
    )
)
@method_decorator(csrf_protect, name="dispatch")
class SettingsView(APIView):
    """API view used to return global settings data.

    Returns the same ``API_GLOBAL_SETTINGS`` payload the v1 ``ApiSettingsView``
    served, kept identical so the mobile-app migration to v2 is a pure URL
    swap on the settings call. **Never ``cache_page``**: it keys on the URL
    alone and served one caller's 200 to everyone (see docs/logbook.md).

    :var permission_classes: collection of DRF permission classes
    :type permission_classes: tuple
    """

    permission_classes = (IsAuthenticated, CanAccessApiPermission)

    def get(self, request, *args, **kwargs):
        """Return global settings data.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`Response`
        """
        return Response(API_GLOBAL_SETTINGS, status=status.HTTP_200_OK)
