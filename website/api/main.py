"""Module containing public functions for API v2 package."""

from django.conf import settings
from django.utils.translation import gettext
from rest_framework.exceptions import ValidationError

from api import live
from api.client import fetch_serialized_account
from api.helpers import (
    convert_account_values_to_usd,
    convert_asaitems_values_to_usd,
    convert_items_values_to_usd,
    convert_nftcollections_values_to_usd,
    extract_account_entities,
    extract_account_headers,
    extract_asaitem,
    extract_asaitems_headers,
    extract_asaitems_program,
    extract_asaitems_program_type,
    extract_asaitems_provider,
    extract_nftcollection,
    extract_nftcollections_headers,
    extract_nftcollections_market,
    extract_nftcollections_sale_type,
    extract_nftitem,
    extract_nftitems_from_nftcollections,
    extract_nftitems_headers,
    extract_nftitems_market,
    extract_nftitems_sale_type,
    extract_top_account_items,
    validate_limit,
)
from api.position_id import annotate_positions
from utils.constants.core import DEFAULT_EXPLORER
from utils.explorers import marker_link
from utils.fiat import latest_rates
from utils.helpers import bundle_from_addresses



def fiat_choices_text():
    """Return the refusal of an unknown `fiat`, in the active language."""
    return gettext("One of %(choices)s.") % {"choices": list(settings.FIAT_CURRENCIES)}


def values_price(query_params, serialized_data):
    """Return the currency `query_params` ask values in and ALGO's price in it.

    ``fiat`` names a configured currency; ``usd=true`` is the older spelling of
    ``fiat=USD``. None leaves the values in ALGO.

    :param query_params: request's query parameters
    :type query_params: :class:`QueryDict`
    :param serialized_data: serialized account's data, holding ALGO's USDC price
    :type serialized_data: dict
    :var code: requested fiat code
    :type code: str
    :var rate: `code` per USD
    :type rate: float
    :return: two-tuple or None
    """
    code = str(query_params.get("fiat") or "").upper()
    if not code:
        if query_params.get("usd") not in ("true", True):
            return None

        code = "USD"

    if code not in settings.FIAT_CURRENCIES:
        raise ValidationError({"fiat": fiat_choices_text()})

    pricealgo = serialized_data.get("total").get("pricealgo")
    if code == "USD":
        return code, pricealgo

    rate = latest_rates().get(code)
    if not rate:
        raise ValidationError({
                "fiat": gettext("No %(code)s rate is available right now.")
                % {"code": code}
            })

    return code, str(float(pricealgo) * rate)

def account_entities(serialized_data):
    """Return all programs, providers and NFT markets instances found in account's data.

    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :return: list
    """
    return extract_account_entities(serialized_data)


def _resolved_nft(nft):
    """Return a copy of `nft` whose market and purchase links are full URLs.

    :param nft: serialized NFT
    :type nft: dict
    :return: dict
    """
    resolved = dict(nft)
    for key in ("listings", "floor"):
        if nft.get(key):
            resolved[key] = [
                {**entry, "link": marker_link(DEFAULT_EXPLORER, entry.get("link"))}
                for entry in nft[key]
            ]
    for key in ("last_purchase", "max_purchase"):
        if nft.get(key):
            resolved[key] = {
                **nft[key],
                "link": marker_link(DEFAULT_EXPLORER, nft[key].get("link")),
            }
    return resolved


def resolved_nft_links(serialized_data):
    """Return `serialized_data` with NFT explorer markers resolved to URLs.

    The address page resolves them per viewer; API callers get the default
    explorer. Copies what it changes, as the payload may be a shared cache.

    :param serialized_data: the engine's payload
    :type serialized_data: dict
    :return: dict
    """
    if not serialized_data.get("nftcollections"):
        return serialized_data

    return {
        **serialized_data,
        "nftcollections": [
            {
                **collection,
                "nfts": [
                    {**row, "nft": _resolved_nft(row["nft"])} if row.get("nft") else row
                    for row in collection.get("nfts") or []
                ],
            }
            for collection in serialized_data["nftcollections"]
        ],
    }


def fetch_and_serialize_account(
    value, addresses, light=False, permission=0, fresh=False, direct=False
):
    """Fetch and serialize an account for a single address or a bundle.

    ``value`` is the URL path segment as the visitor supplied it: a single
    address, or a bundle hash that may be a pre-sort bookmark. A bundle is
    re-hashed so the engine's ``bundle_from_addresses`` cross-check matches
    whichever historical hash it arrived with; a single address is passed
    through unchanged.

    **Every position is given its stable ``pid`` here**, because the engine does
    not emit one and the address page consumes the engine's payload directly
    without ever touching the serializer. ``AsaItemSerializer`` annotates too,
    so ``/api/v2/`` gets the same ids either way: the computation is pure and
    idempotent. See :mod:`api.position_id`.

    :param value: single address, or the bundle hash
    :type value: str
    :param addresses: space-joined addresses for a multi-address bundle
    :type addresses: str
    :param fresh: serve the live pass's block-time snapshot when one is
        published for this page. The API view sets it for a caller whose tier
        includes block-time data; the address page never does, because it has
        its own live path in the `liverefresh` widget. Falls back to the engine
        call whenever no snapshot is there, which is every first request of a
        subscription and every page the pass has not reached yet.
    :type fresh: bool
    :param light: ask for thinner NFT records; see
        :func:`api.client.fetch_serialized_account`. The address page does; this
        app's own JSON API does not, because that is the shared contract.
    :type light: bool
    :param direct: price from direct ALGO pools only; never from a snapshot
    :type direct: bool
    :var serialized: the engine's payload for ``value``
    :type serialized: dict
    """
    if " " in addresses:
        value = bundle_from_addresses(addresses)

    # **The snapshot goes through the same annotation as the engine call**,
    # which is the whole reason the choice is made here rather than in the view:
    # `pid` is the website's identifier for a position and the engine does not
    # emit it, so a path that skipped this would serve positions with no
    # identity - the failure recorded above, arriving by a new route.
    serialized = live.snapshot(value, addresses) if fresh and not direct else None
    if serialized is None:
        serialized = fetch_serialized_account(
            value, addresses, light=light, permission=permission, direct=direct
        )
    return annotated_account(serialized)


def annotated_account(serialized):
    """Return `serialized` with every position given its `pid`, in place.

    :param serialized: the engine's payload or a live snapshot
    :type serialized: dict
    :return: dict
    """
    for item in serialized.get("asaitems") or ():
        annotate_positions((item.get("asset") or {}).get("id"), item.get("programs"))
    return serialized


def filtered_asaitem(asset_id, serialized_data, query_params):
    """Return ASA item collection for provided `asset_id` from provided serialized data.

    :param asset_id: Algorand standard asset identifier
    :type asset_id: int
    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var asaitem: serialized ASA item collection
    :type asaitem: :class:`AsaItem`
    :return: dict
    """
    asaitem = extract_asaitem(asset_id, serialized_data.get("asaitems"))
    priced = values_price(query_params, serialized_data)
    return convert_asaitems_values_to_usd([asaitem], priced[1])[0] if priced else asaitem


def filtered_nftcollection(collection, serialized_data, query_params):
    """Return NFT icollection item for provided `collection` from provided data.

    :param collection: NFT collection name
    :type collection: str
    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var nftcollection: serialized NFT collection
    :type nftcollection: :class:`NftCollection`
    :return: dict
    """
    nftcollection = extract_nftcollection(
        collection, serialized_data.get("nftcollections")
    )
    priced = values_price(query_params, serialized_data)
    return (
        convert_nftcollections_values_to_usd([nftcollection], priced[1])[0]
        if priced
        else nftcollection
    )


def filtered_nftitem(nft_id, serialized_data, query_params):
    """Return NFT item for provided `nft_id` from provided serialized data.

    :param nft_id: Algorand standard asset identifier
    :type nft_id: int
    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var nftitem: serialized NFT item collection
    :type nftitem: :class:`NftItem`
    :return: dict
    """
    nftitem = extract_nftitem(nft_id, serialized_data.get("nftcollections"))
    priced = values_price(query_params, serialized_data)
    if not priced:
        return nftitem
    return convert_items_values_to_usd(
        [nftitem], priced[1], process_keys=["value", "price"]
    )[0]


def processed_account(serialized_data, query_params):
    """Return processed account data based on values from `query_params`.

    :param serialized_data: serialized evaluated account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var limit: limit number of returned ASA items to this number
    :type limit: int
    :return: dict
    """

    limit = validate_limit(query_params)
    if limit is not None:
        serialized_data = extract_top_account_items(serialized_data, limit)

    if query_params.get("headers") in ("true", True):
        serialized_data = extract_account_headers(serialized_data)

    priced = values_price(query_params, serialized_data)
    if priced:
        serialized_data = convert_account_values_to_usd(serialized_data, *priced[::-1])

    return serialized_data


def processed_asaitems(serialized_data, query_params):
    """Return processed ASA items collection based on values from `query_params`.

    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var asaitems: serialized evaluated account's ASA items collection
    :type asaitems: dict
    :var provider: unique dApp provider slug
    :type provider: str
    :var program: unique dApp program slug
    :type program: str
    :var program_type: dApp program type
    :type program_type: str
    :var limit: limit number of returned ASA items to this number
    :type limit: int
    :return: dict
    """
    asaitems = serialized_data.get("asaitems")

    provider = query_params.get("provider")
    if provider:
        asaitems = extract_asaitems_provider(provider, asaitems)

    program = query_params.get("program")
    if program:
        asaitems = extract_asaitems_program(program, asaitems)

    program_type = query_params.get("type")
    if program_type:
        asaitems = extract_asaitems_program_type(program_type, asaitems)

    limit = validate_limit(query_params)
    if limit:
        asaitems = asaitems[:limit]

    if query_params.get("headers") in ("true", True):
        asaitems = extract_asaitems_headers(asaitems)

    priced = values_price(query_params, serialized_data)
    if priced:
        asaitems = convert_asaitems_values_to_usd(asaitems, priced[1])

    return asaitems


def processed_nftcollections(serialized_data, query_params):
    """Return processed NFT collections based on values from `query_params`.

    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var nftcollections: serialized evaluated account's NFT collections
    :type nftcollections: list
    :var market: unique NFT market slug
    :type market: str
    :var sale_type: NFT sale type
    :type sale_type: str
    :var limit: limit number of returned NFT collections to this number
    :type limit: str
    :return: list
    """

    nftcollections = serialized_data.get("nftcollections")

    market = query_params.get("market")
    if market:
        nftcollections = extract_nftcollections_market(market, nftcollections)

    sale_type = query_params.get("type")
    if sale_type:
        nftcollections = extract_nftcollections_sale_type(sale_type, nftcollections)

    limit = validate_limit(query_params)
    if limit:
        nftcollections = nftcollections[:limit]

    if query_params.get("headers") in ("true", True):
        nftcollections = extract_nftcollections_headers(nftcollections)

    priced = values_price(query_params, serialized_data)
    if priced:
        nftcollections = convert_nftcollections_values_to_usd(nftcollections, priced[1])

    return nftcollections


def processed_nftitems(serialized_data, query_params):
    """Return processed NFT items based on values from `query_params`.

    :param serialized_data: serialized account's data
    :type serialized_data: dict
    :param query_params: additional filtering conditions
    :type query_params: :class:`QueryDict`
    :var nftitems: serialized evaluated account's NFT items
    :type nftitems: dict
    :var market: unique NFT market slug
    :type market: str
    :var sale_type: NFT sale type
    :type sale_type: str
    :var limit: limit number of returned NFT collections to this number
    :type limit: str
    :return: dict
    """
    nftitems = extract_nftitems_from_nftcollections(serialized_data.get("nftcollections"))

    market = query_params.get("market")
    if market:
        nftitems = extract_nftitems_market(market, nftitems)

    sale_type = query_params.get("type")
    if sale_type:
        nftitems = extract_nftitems_sale_type(sale_type, nftitems)

    if query_params.get("headers") in ("true", True):
        nftitems = extract_nftitems_headers(nftitems)

    nftitems = sorted(nftitems, key=lambda x: float(x.get("value", 0)), reverse=True)

    limit = validate_limit(query_params)
    if limit:
        nftitems = nftitems[:limit]

    priced = values_price(query_params, serialized_data)
    if priced:
        nftitems = convert_items_values_to_usd(
            nftitems, priced[1], process_keys=["value", "price"]
        )

    return nftitems
