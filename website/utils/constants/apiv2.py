"""Module containing API v2 constants."""

from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiTypes,
)

BASE_API_URL = "https://www.asastats.com/api/v2/"

INVALID_RAW_TEXT = _(
    "Collection of public Algorand addresses and/or NFD .algo names is required!"
)
INVALID_ADDRESS_INPUT_TEXT = _("Address is required!")
INVALID_INPUT_TEXT = _("Bundle or address is required!")
INVALID_NFD_NAME_TEXT = _("NFD .algo name is required!")

LANG_PARAMETER = OpenApiParameter(
    name="lang",
    description=(
        "Language of the program types and names, linked data texts and info, "
        "link titles and error messages: one of en, hr, de, es, fr, zh-hans, uk, "
        "nl, pl, it, pt-br, ja, ko, id, tr, ru. Any other value means English. "
        "Codes, field names, numbers and the *_phrase objects never change."
    ),
    location=OpenApiParameter.QUERY,
    type=OpenApiTypes.STR,
    required=False,
)

ACCOUNT_PARAMETERS = [
    LANG_PARAMETER,
    # * values in USD
    OpenApiParameter(
        name="usd",
        description="All values in USD.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
    # * values in another fiat
    OpenApiParameter(
        name="fiat",
        description=(
            "All values in this fiat currency (USD or EUR); EUR uses the latest "
            "European Central Bank rate. Takes precedence over usd."
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
    ),
    # * top valued items only
    OpenApiParameter(
        name="limit",
        description=(
            "Return only this number of ASA items and NFT collections "
            "(enter 0 to return only account info and total objects)"
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.INT,
        required=False,
    ),
    # * Headers only
    OpenApiParameter(
        name="headers",
        description="Return only headers.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
]

ACCOUNT_ASAS_PARAMETERS = [
    LANG_PARAMETER,
    # * dApp provider
    OpenApiParameter(
        name="provider",
        description="Filter by dApp provider.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
        examples=[
            OpenApiExample(
                name="-",
                description="Return all providers",
                value="",
            ),
            OpenApiExample(
                name="Cometa",
                description="Return only Cometa's staking and farm programs",
                value="cometa",
            ),
            OpenApiExample(
                name="Pact",
                description="Return only Pact's farm and LP contributions",
                value="pact",
            ),
        ],
    ),
    # * dApp provider's program
    OpenApiParameter(
        name="program",
        description="Filter by dApp program.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
        examples=[
            OpenApiExample(
                name="-",
                description="Return all programs",
                value="",
            ),
            OpenApiExample(
                name="Cometa stake",
                description="Return only Cometa's staking programs",
                value="cometa-stake",
            ),
            OpenApiExample(
                name="Pact farm",
                description="Return only Pact's farms",
                value="pact-farm",
            ),
            OpenApiExample(
                name="Tinyman2 LP",
                description="Return only Tinyman's v2 LP contributions",
                value="tinyman2-lp",
            ),
        ],
    ),
    # * DeFi type (balance/staking/farming/...)
    OpenApiParameter(
        name="type",
        description="Filter by DeFi type.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
        examples=[
            OpenApiExample(
                name="-",
                description="Return all programs",
                value="",
            ),
            OpenApiExample(
                name="Balance",
                description="Return only ASA balances",
                value="balance",
            ),
            OpenApiExample(
                name="Staking",
                description="Return only staking programs",
                value="staking",
            ),
            OpenApiExample(
                name="Farm",
                description="Return only liquidity pool token farming programs",
                value="farm",
            ),
        ],
    ),
    # * values in USD
    OpenApiParameter(
        name="usd",
        description="All values in USD.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
    # * values in another fiat
    OpenApiParameter(
        name="fiat",
        description=(
            "All values in this fiat currency (USD or EUR); EUR uses the latest "
            "European Central Bank rate. Takes precedence over usd."
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
    ),
    # * ASA items headers only
    OpenApiParameter(
        name="headers",
        description="Return only ASA item headers.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
    # * top valued items only
    OpenApiParameter(
        name="limit",
        description=(
            "Maximum number of ASA items to return "
            "(leave empty or enter 0 for all records)."
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.INT,
        required=False,
    ),
]

ACCOUNT_ASAS_ASSET_PARAMETERS = ACCOUNT_ASAS_PARAMETERS[:-1]

ACCOUNT_NFTS_PARAMETERS = [
    LANG_PARAMETER,
    # * NFT market
    OpenApiParameter(
        name="market",
        description="Filter by NFT market.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
        examples=[
            OpenApiExample(
                name="-",
                description="Return all NFT markets/galleries",
                value="",
            ),
            OpenApiExample(
                name="EXA Market 1",
                description="Return only NFTs listed or purchased on EXA Market",
                value="exa-market",
            ),
            OpenApiExample(
                name="EXA Market 2",
                description="Return only NFTs listed or purchased on EXA Market",
                value="exa",
            ),
            OpenApiExample(
                name="Rand Gallery",
                description="Return only NFTs listed or purchased on Rand Gallery",
                value="rand",
            ),
        ],
    ),
    # * values in USD
    OpenApiParameter(
        name="usd",
        description="All values in USD.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
    # * values in another fiat
    OpenApiParameter(
        name="fiat",
        description=(
            "All values in this fiat currency (USD or EUR); EUR uses the latest "
            "European Central Bank rate. Takes precedence over usd."
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.STR,
        required=False,
    ),
    # * NFT collections headers only
    OpenApiParameter(
        name="headers",
        description="Return only NFT collection headers.",
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.BOOL,
        required=False,
    ),
    # * top valued items only
    OpenApiParameter(
        name="limit",
        description=(
            "Maximum number of NFT entries to return "
            "(leave empty or enter 0 for all records)."
        ),
        location=OpenApiParameter.QUERY,
        type=OpenApiTypes.INT,
        required=False,
    ),
]

ACCOUNT_NFTS_ASSET_PARAMETERS = ACCOUNT_NFTS_PARAMETERS[:-1]

ADDRESS_DESCRIPTION = (
    "Evaluates provided public Algorand address and returns a collection of "
    "all the ASAs and NFTs owned by the address."
)
BUNDLE_DESCRIPTION = (
    "Evaluates provided bundle hash (collection of public Algorand addresses "
    "and/or NFD .algo names) and returns a collection of all the ASAs and NFTs "
    "owned by addresses in the bundle."
)
NFD_NAME_DESCRIPTION = (
    "Evaluates provided .algo name and returns a collection of "
    "all the ASAs and NFTs owned by the addresses connected to the NFD."
)

_ASAS_DESCRIPTION = "Return provided {0} ASA items."
ADDRESS_ASAS_DESCRIPTION = _ASAS_DESCRIPTION.format("address'")
BUNDLE_ASAS_DESCRIPTION = _ASAS_DESCRIPTION.format("bundle's")
NFD_NAME_ASAS_DESCRIPTION = _ASAS_DESCRIPTION.format(".algo name's")

_ASAS_ASSET_DESCRIPTION = "Return single ASA item for provided {0}."
ADDRESS_ASAS_ASSET_DESCRIPTION = _ASAS_ASSET_DESCRIPTION.format("address")
BUNDLE_ASAS_ASSET_DESCRIPTION = _ASAS_ASSET_DESCRIPTION.format("bundle")
NFD_NAME_ASAS_ASSET_DESCRIPTION = _ASAS_ASSET_DESCRIPTION.format(".algo name")

_NFTS_DESCRIPTION = "Return provided {0} NFT items."
ADDRESS_NFTS_DESCRIPTION = _NFTS_DESCRIPTION.format("address'")
BUNDLE_NFTS_DESCRIPTION = _NFTS_DESCRIPTION.format("bundle's")
NFD_NAME_NFTS_DESCRIPTION = _NFTS_DESCRIPTION.format(".algo name's'")

_NFTS_ASSET_DESCRIPTION = "Return single NFT item for provided {0}."
ADDRESS_NFTS_ASSET_DESCRIPTION = _NFTS_ASSET_DESCRIPTION.format("address")
BUNDLE_NFTS_ASSET_DESCRIPTION = _NFTS_ASSET_DESCRIPTION.format("bundle")
NFD_NAME_NFTS_ASSET_DESCRIPTION = _NFTS_ASSET_DESCRIPTION.format(".algo name")

_NFTCOLLECTIONS_DESCRIPTION = "Return provided {0} NFT collections."
ADDRESS_NFTCOLLECTIONS_DESCRIPTION = _NFTCOLLECTIONS_DESCRIPTION.format("address'")
BUNDLE_NFTCOLLECTIONS_DESCRIPTION = _NFTCOLLECTIONS_DESCRIPTION.format("bundle's")
NFD_NAME_NFTCOLLECTIONS_DESCRIPTION = _NFTCOLLECTIONS_DESCRIPTION.format(".algo name's")

_NFTCOLLECTION_DESCRIPTION = "Return single NFT collection for provided {0}."
ADDRESS_NFTCOLLECTIONS_COLLECTION_DESCRIPTION = _NFTCOLLECTION_DESCRIPTION.format(
    "address"
)
BUNDLE_NFTCOLLECTIONS_COLLECTION_DESCRIPTION = _NFTCOLLECTION_DESCRIPTION.format("bundle")
NFD_NAME_NFTCOLLECTIONS_COLLECTION_DESCRIPTION = _NFTCOLLECTION_DESCRIPTION.format(
    ".algo name"
)

_ENTITIES_DESCRIPTION = (
    "Return all dApp program instances, dApp provider instances, "
    "and NFT market instances found in provided {0}."
)
ADDRESS_ENTITIES_DESCRIPTION = _ENTITIES_DESCRIPTION.format("address")
BUNDLE_ENTITIES_DESCRIPTION = _ENTITIES_DESCRIPTION.format("bundle")
NFD_NAME_ENTITIES_DESCRIPTION = _ENTITIES_DESCRIPTION.format(".algo name")

RAW_POST_DESCRIPTION = (
    "Returns a unique bundle hash created from provided addresses and/or NFD .algo "
    "names. Please use spaces, commas, semicolons, underscores or newline characters "
    "to separate addresses/names."
)

SETTINGS_DESCRIPTION = (
    "Return global settings data shared between the website and the mobile "
    "application: ASA and NFT color palettes, the provider-icon path "
    "prefix, and rotating slogans. Mirrors the v1 ``/api/settings/`` "
    "endpoint that this view supersedes; payload shape is identical."
)

VESTIGE_TAG = "Vestige compatibility"
#: Assets priced per request; more is refused with Vestige's 406.
VESTIGE_MAX_ASSETS = 100
VESTIGE_MAX_ASSET_ID = 2**64 - 1
#: About one Algorand block; docs/logbook.md, api/vestige.py.
VESTIGE_PRICE_CACHE_SECONDS = 3
VESTIGE_ASSET_PRICES_DESCRIPTION = (
    "**Moving from Vestige.** This is Vestige's `GET /assets/price` with the "
    "same parameters, the same response and the same status codes: replace "
    "`https://api.vestigelabs.org` with `https://www.asastats.com/api/vestige` "
    "and keep the rest of the URL.\n\n"
    "No token is needed. Calls are limited per IP address; the limit and what "
    "is left of it are in the `X-RateLimit-Limit` and `X-RateLimit-Remaining` "
    "response headers. Browsers may call it from any origin.\n\n"
    "What differs from Vestige:\n\n"
    "* `price` is ASA Stats' own current price: the ratio of the reserves in "
    "the asset's on-chain liquidity pools, before fees. It differs a little "
    "from the one Vestige gave, and an on-chain price can sit a fraction of a "
    "percent away from exchange prices, about as far as a pool fee.\n"
    "* `confidence` is 1.0 when the asset has a price and 0.0 when it has not.\n"
    "* `total_lockup` is the amount of the asset in the pools ASA Stats "
    "prices it from, which is fewer pools than Vestige counted.\n"
    "* `denominating_asset_id` is 0 (ALGO) or 31566704 (USDC), and "
    "`network_id` is 0 (Algorand mainnet).\n\n"
    "An asset that cannot be priced is not an error: it is returned with "
    "zeros, as Vestige returned it."
)
VESTIGE_ASSET_PRICES_PARAMETERS = [
    OpenApiParameter(
        name="asset_ids",
        description="Asset identifiers separated by commas, 0 for ALGO; at most 100.",
        required=True,
        type=OpenApiTypes.STR,
        examples=[OpenApiExample("goBTC, USDC and ALGO", value="386192725,31566704,0")],
    ),
    OpenApiParameter(
        name="network_id",
        description="Only 0, Algorand mainnet.",
        required=False,
        type=OpenApiTypes.INT,
        default=0,
    ),
    OpenApiParameter(
        name="denominating_asset_id",
        description="Asset the prices are in: 0 for ALGO or 31566704 for USDC.",
        required=False,
        type=OpenApiTypes.INT,
        default=0,
    ),
]

PRICES_TAG = "Prices"
PRICES_QUOTES = ("algo", "usd", "eur")
PRICES_INTERVALS = ("5m", "15m", "1h", "4h", "1d", "1w")
PRICES_MAX_CANDLES = 1000
PRICES_DEFAULT_CANDLES = 500
PRICES_MAX_ASSET_ID = 2**64 - 1
#: Daily candles the keyless endpoint returns (user, 2026-11-29).
PRICES_FREE_DAYS = 30
#: Asset-row chart ranges as (interval, candles) (user, 2026-11-29).
PRICES_CHART_RANGES = {"7d": ("1h", 168), "1y": ("1d", 365)}
#: A range ending at or before `as_of` cannot change; docs/logbook.md, api/prices.py.
PRICES_CLOSED_CACHE_SECONDS = 3600
PRICES_OPEN_CACHE_SECONDS = 60
PRICES_UNAVAILABLE_TEXT = _("Price service unavailable.")
_PRICES_CANDLE_RULES = (
    "Prices are per whole token. `quote` is `algo`, `usd` (USDC on Algorand) "
    "or `eur` (USD converted at that day's exchange rate). Timestamps are unix "
    "seconds, UTC.\n\n"
    "Each candle: `t` is the bucket start (buckets are aligned to the epoch; "
    "weeks start on Monday 00:00 UTC), `o` the price in force at the bucket "
    "start, `h` and `l` the highest and lowest price in the bucket, `c` the "
    "last one, and `n` the number of price changes in it. A price changes when "
    "an asset's pool reserves change, so `n` measures activity, not trades.\n\n"
    "A bucket with no price change is left out, unless `fill=true`: then it is "
    "returned with the previous close and `n` 0. Prices are never made up "
    "between changes. The last candle can still be open when "
    "`t + interval > as_of`; `as_of` is the second up to which prices are "
    "known.\n\n"
    "An asset without a price history is answered with 404. If it has a pool "
    "with ALGO or a stablecoin, pricing is scheduled and the message says so."
)
PRICES_CANDLES_DESCRIPTION = (
    "Return an asset's price candles (OHLC), one page of them. `next` is the "
    "`start` to send for the following page, or null on the last one.\n\n"
    + _PRICES_CANDLE_RULES
)
PRICES_DAILY_DESCRIPTION = (
    f"Return an asset's daily price candles for the last {PRICES_FREE_DAYS} "
    "days. No token is needed. Calls are limited per IP address; the limit and "
    "what is left of it are in the `X-RateLimit-Limit` and "
    "`X-RateLimit-Remaining` response headers. Browsers may call it from any "
    "origin. Other intervals and longer ranges are in `/api/v2/prices/{asset_id}"
    "/candles/`, with a token.\n\n" + _PRICES_CANDLE_RULES
)
_PRICES_ASSET_PARAMETER = OpenApiParameter(
    name="asset_id",
    location=OpenApiParameter.PATH,
    description="Asset identifier, 0 for ALGO.",
    type=OpenApiTypes.INT,
    examples=[OpenApiExample("goBTC", value=386192725)],
)
_PRICES_QUOTE_PARAMETER = OpenApiParameter(
    name="quote",
    description="Currency the prices are in.",
    required=False,
    type=OpenApiTypes.STR,
    enum=PRICES_QUOTES,
    default="usd",
)
_PRICES_FILL_PARAMETER = OpenApiParameter(
    name="fill",
    description="Return buckets without a price change too, with the previous close.",
    required=False,
    type=OpenApiTypes.BOOL,
    default=False,
)
PRICES_CANDLES_PARAMETERS = [
    _PRICES_ASSET_PARAMETER,
    OpenApiParameter(
        name="interval",
        description="Bucket length.",
        required=False,
        type=OpenApiTypes.STR,
        enum=PRICES_INTERVALS,
        default="1d",
    ),
    OpenApiParameter(
        name="start",
        description="First second, inclusive, floored to the interval. "
        "Default: `limit` buckets before `end`.",
        required=False,
        type=OpenApiTypes.INT,
    ),
    OpenApiParameter(
        name="end",
        description="Second the range stops before. Default: just after `as_of`.",
        required=False,
        type=OpenApiTypes.INT,
    ),
    _PRICES_QUOTE_PARAMETER,
    OpenApiParameter(
        name="limit",
        description=f"Buckets per page, 1 to {PRICES_MAX_CANDLES}.",
        required=False,
        type=OpenApiTypes.INT,
        default=PRICES_DEFAULT_CANDLES,
    ),
    _PRICES_FILL_PARAMETER,
]
PRICES_DAILY_PARAMETERS = [
    _PRICES_ASSET_PARAMETER,
    _PRICES_QUOTE_PARAMETER,
    _PRICES_FILL_PARAMETER,
]

ASSETS_TAG = "Assets"
#: The engine asks the node; supply moves slowly (docs/logbook.md, api/supply.py).
SUPPLY_CACHE_SECONDS = 3600
SUPPLY_UNAVAILABLE_TEXT = _("Supply service unavailable.")
SUPPLY_DESCRIPTION = (
    "Return an asset's total and circulating supply, in whole tokens, as "
    "decimal strings. No token is needed. Calls are limited per IP address; the "
    "limit and what is left of it are in the `X-RateLimit-Limit` and "
    "`X-RateLimit-Remaining` response headers. Browsers may call it from any "
    "origin.\n\n"
    "Circulating supply follows ARC-62. `method` is `arc62` when the asset is "
    "configured in the ARC-62 Circulating Supply app (mainnet app 3749374065), "
    "which then gives the figure. Otherwise `method` is `reserve`: the total "
    "minus the reserve address' balance (`reserve`) and, for an asset without a "
    "clawback address, minus the ARC-54 burn address' balance (`burned`). "
    "`circulating_share` is the circulating supply as a percentage of the "
    "total. Figures are up to an hour old."
)
SUPPLY_PARAMETERS = [
    OpenApiParameter(
        name="asset_id",
        location=OpenApiParameter.PATH,
        description="Asset identifier.",
        type=OpenApiTypes.INT,
    )
]

VALUE_CURRENCIES = ("algo", "usd")
VALUE_UNAVAILABLE_TEXT = _("Values are unavailable.")
VALUE_DESCRIPTION = (
    "Return what selling `amount` of an asset is worth now, through the Maximum "
    "Value Engine: the amount is split across the asset's pools so the total "
    "received is as high as it can be, and `venues` lists each pool's part. This "
    "is the rule ASA Stats values holdings with. It is not a swap quote: network "
    "fees, transaction limits and router discounts are left out. For the spot "
    "price of one unit use `/api/vestige/assets/price`.\n\n"
    "`amount` is in base units (the asset's smallest unit). `currency` is `algo` "
    "(default) or `usd`; USD uses ALGO's latest USD price. LP tokens are worth 0 "
    "here, as on the address page. Pools are read live, without caching."
)
VALUE_PARAMETERS = [
    OpenApiParameter(
        name="asset_id",
        location=OpenApiParameter.PATH,
        description="Asset identifier, not ALGO.",
        type=OpenApiTypes.INT,
    ),
    OpenApiParameter(
        name="amount",
        location=OpenApiParameter.QUERY,
        description="Amount to value, in base units.",
        type=OpenApiTypes.INT,
        required=True,
    ),
    OpenApiParameter(
        name="currency",
        location=OpenApiParameter.QUERY,
        description="`algo` (default) or `usd`.",
        type=OpenApiTypes.STR,
        required=False,
    ),
]

#: The engine rebuilds its index hourly (docs/logbook.md, api/staking.py).
STAKING_CACHE_SECONDS = 900
STAKING_UNAVAILABLE_TEXT = _("Staking options are unavailable.")
STAKING_DESCRIPTION = (
    "Return the open staking pools and farms that accept an asset; asset 0 is "
    "ALGO. No token is needed. Calls are limited per IP address; the limit and "
    "what is left of it are in the `X-RateLimit-Limit` and "
    "`X-RateLimit-Remaining` response headers. Browsers may call it from any "
    "origin.\n\n"
    "`kind` is `stake` (the asset itself), `farm` (a liquidity pool token) or "
    "`liquid` (ALGO for a liquid staking token). Pools that have ended are left "
    "out. The options come from the Algorand dApps ASA Stats reads, so a pool "
    "elsewhere may be missing. They are listed by provider, with no paid "
    "placement, and are up to an hour old."
)
STAKING_PARAMETERS = [
    OpenApiParameter(
        name="asset_id",
        location=OpenApiParameter.PATH,
        description="Asset identifier, 0 for ALGO.",
        type=OpenApiTypes.INT,
    )
]

SPECTACULAR_DESCRIPTION = (
    r"""By using the ASA Stats API, developers and enthusiasts can """
    r"""create apps and websites that take advantage of all the capabilities offered """
    r"""by the ASA Stats portfolio tracker website.

To whom we aim our services:

* existing projects that want to extend their websites/apps with the additional features
* existing projects that want to focus on new features instead """
    r"""of spending their time and resources on research and development of the new """
    r"""ecosystem providers and/or dApps
* new ecosystem's projects that want to extend their primary functionalities
* new projects that originates completely from the ASA Stats API offering
* companies and hobbists that want to automate their processes

You can get access to our API if you:

* <a href="https://www.asastats.com/subscriptions/">are subscribed</a> """
    r"""to any subscription tier starting from Asastatser
* are an existing <a href="https://github.com/asastats/channel/wiki/Governors">"""
    r"""ASA Stats governor</a>
* have joined our <a href="https://github.com/asastats/channel/discussions/998">"""
    r"""Governance staking program</a> before June, 2024
* <a href="https://github.com/asastats/channel/wiki/GovernorCandidates#description">"""
    r"""have contributed</a> to the ASA Stats project

The current prices under __Vestige compatibility__ and the daily candles of the
last 30 days under __Prices__ are the exception: they need no token.

On Professional and Cluster you can also create server keys on your profile's
API token page: Professional 2, Cluster 5. A server key does not expire; send it
as `Authorization: Api-Key <key>` instead of the `Bearer` token, and revoke it
there when you no longer need it.

__WebSocket API (Professional and Cluster):__

Connect to `wss://www.asastats.com/api/v2/live/` with the same
`Authorization` header as the REST API (`Bearer` token or `Api-Key`).
Professional may keep 3 connections open, Cluster 20. Each connection follows
one address or bundle at a time:

* send `{"action": "subscribe", "page": "<address or bundle hash>"}`, with
  `fiat`, `usd`, `headers` or `limit` as on the REST endpoint if you want them
* the first answer is `{"type": "snapshot", "data": {...}}`: the account as the
  REST endpoint returns it, except that `asaitems` is keyed by asset id and
  `nftcollections` by name
* after that, `{"type": "update", "patch": {...}}` arrives whenever a figure
  changes, as a JSON merge patch (RFC 7386) of that document
* `{"action": "unsubscribe"}` stops it and `{"action": "ping"}` answers
  `{"type": "pong"}`; a `heartbeat` frame comes after a minute of silence

A followed page counts against the addresses your tier keeps live, as a REST
call does. Errors arrive as `{"type": "error", "error": ..., "detail": ...}`.
Add `?lang=<code>` to the URL for the program texts and the `detail` messages
in another language, as `lang` does on the REST endpoints.
A refused connection is closed with 4401 (bad credentials), 4403 (tier),
4429 (too many connections) or 4503 (live data unavailable).
The credentials and the tier are checked again every few minutes. When either
ends, the open connection is closed with the same code.

__What your tier includes:__

| Tier | Addresses per request | Data freshness | Addresses kept live |
| --- | --- | --- | --- |
| Asastatser | 5 | up to 60 seconds old | &mdash; |
| Professional | 5 | block-time | 5 |
| Cluster | 20 | block-time | 20 |

A request naming more addresses than your tier allows is refused, and the
refusal names both numbers so you can act on it without opening a support
thread.

__Price calls per minute:__

| Tier | Price calls per minute |
| --- | --- |
| Asastatser | 30 |
| Professional | 120 |
| Cluster | 1000 |

Calls over the limit get `429` with a `Retry-After` header, and every price
response carries `X-RateLimit-Limit` and `X-RateLimit-Remaining`.

__How often to call us:__

**We recommend polling every 10 to 60 seconds.** Your data is equally fresh
whichever interval you choose, and it is worth explaining why that is not a
limitation.

The ASA Stats engine re-prices every subscribed portfolio as each Algorand
block arrives &mdash; roughly every 2.7 seconds &mdash; whether or not you
happen to be asking at that moment. The freshly valued answer is always
waiting for you. **Your polling interval decides how often you look at it, not
how current it is when you do.**

So on Professional or Cluster, a request made once a minute returns a portfolio
that was *computed at block time* and is at most a minute old. On Asastatser,
the same request returns an answer that may itself have been computed up to a
minute ago. That is the difference between the tiers, and it holds at every
polling interval.

A portfolio value is a level rather than an event: you cannot miss it, you can
only learn it late. Polling every block costs around twenty times the bandwidth
of polling every minute, and buys you a figure that has typically moved by
about 0.0003% in the meantime.

__Conditional requests:__

Every response carries an `ETag`. Send it back in an `If-None-Match` header and
any request whose answer has not changed is met with `304 Not Modified` and no
body, which is the cheapest thing either of us can do. This is most useful if
you poll faster than we suggest above.

__Knowing whether you are live:__

Professional and Cluster responses carry an `X-ASAStats-Warm` header: `1` means
the portfolio you asked for is being kept block-fresh for you, and `0` means it
is not &mdash; which happens when you have asked us to keep more addresses live
than your tier allows.

**A `0` is not an error.** You still receive a complete and correct portfolio,
served from the 60-second cached path, exactly as an Asastatser request would
be. It is telling you that the block-time part of your subscription is not
being applied to this request, so that you can reduce how many distinct
addresses you are asking about if you want it back.

The first request for a portfolio is always served from cache, because we
cannot have it block-fresh until a block has passed over it. Every request
after that one is live.

The following functions and features are included in the API:

__Evaluate any:__

* public Algorand address
* NFD .algo name
* bundle hash (collection of Algorand addresses or .algo names)
* bundle name (coming soon)

__Filter ASA results by:__

* asset identifier
* dApp provider
* dApp provider's program
* DeFi type (balance/staking/farming/...)
* ASA items headers only
* top valued items only

__Filter NFT results by:__

* asset identifier
* NFT collection
* NFT market provider
* NFT market type (listing/purchase/...)
* NFT collections headers only
* top valued items only

__Available formats:__

* JSON
* XML
* YAML

Since we are essentially representing a fully-fledged Algorand portfolio tracker in """
    r"""this stage of the ASA Stats project, all of the API endpoints come from a """
    r"""public Algorand address or a collection of them. Following the deployment """
    r"""of the ASA Stats user widgets system, this API will begin to incorporate """
    r"""additional endpoint types to meet the demands of the ecosystem's users.

Please use our <a href="https://github.com/asastats/channel/issues/new/choose" """
    r"""rel="noopener" title="Go to ASA Stats Channel on GitHub">official channel """
    r"""on GitHub</a> or our community channels to report any errors you've """
    r"""encountered, to suggest additional API endpoints, as well as to provide """
    r"""general feedback.

<a href="/api/v2/schema/swagger-ui/" rel="noopener" """
    r"""title="Swagger UI documentation">Swagger UI documentation</a>&emsp;
<a href="/api/v2/schema/redoc/" rel="noopener" """
    r"""title="Redoc documentation">Redoc documentation</a>

<div><p>Base endpoint: <strong>https://www.asastats.com</strong></p></div>

<div><p><strong>NOTE:</strong> If you haven't already, please create an account """
    r"""and <a href="/profile/api/" rel="noopener" title="Refresh your API token">"""
    r"""refresh your token</a>.</p></div>
"""
)
