"""Module containing core app's constants."""

from http.client import RemoteDisconnected
from urllib.error import HTTPError, URLError

from algosdk.error import (
    AlgodHTTPError,
    AlgodResponseError,
    AtomicTransactionComposerError,
)
from django.utils.translation import gettext_lazy as _

ALGORAND_BLOCK_SPEED = 3.7

ACCOUNT_INFO_SIZE_LIMIT = 1000000
ACCOUNT_INFO_ASSETS_LIMIT = 100000
REDUCED_ACCOUNT_ASSETS_SIZE = 1000
REDUCED_ACCOUNT_WARNING_MESSAGE = "Reduced account data!"

CACHE_TTL_ADDRESS = 60  # cache address page for this much seconds
CACHE_TTL_CUSTOM_ADDRESS = 900
#: /nft/market/ follows the engine's hourly statistics file.
CACHE_TTL_NFT_MARKET = 900

ALGO_ID = 0
USDC_ID = 31566704
USDT_ID = 312769
ASASTATS_ID = 393537671
FAILBACK_USDC_PRICE = 10.363
FAILBACK_ASASTATS_PRICE = 0.00037
DEFAULT_SLEEP_INTERVAL = 1

ASASTATS_SLOGANS = (
    _("All your Algorand assets on one dashboard"),
    _("Your entire Algorand portfolio in one place"),
    _("The maximum value of your assets across all Algorand liquidity"),
    _("Real-time valuations for your ASAs, NFTs, and liquidity pool positions"),
    _("See what your Algorand holdings are worth across every protocol"),
    _("See any Algorand wallet without connecting a thing"),
    _("The community-built portfolio visualizer for Algorand"),
    _("Live asset prices from Algorand's decentralized exchanges"),
    _("Algorand analytics built by the community, for the community"),
    _("Keep an eye on your Algorand wealth"),
    _("Track multiple Algorand accounts as one portfolio"),
)

BANNERS = [
    # {
    #     "image": "img/xgov-rewards-suite-banner1.jpg",
    #     "url": (
    #         "https://forum.algorand.co/t/the-rewards-suite-all-in-one-"
    #         "infrastructure-for-transparent-contributor-rewards-"
    #         "by-asa-stats/15243"
    #     ),
    #     "alt": "Join the Rewards Suite xGov proposal discussion on Algorand Forum",
    #     "weight": 1,
    # },
    # {
    #     "image": "img/xgov-voting-rewards-suite-banner.jpg",
    #     "url": "https://xgov.algorand.co/proposal/3512192654",
    #     "alt": "Vote on the Rewards Suite xGov proposal on the xGov platform",
    #     "weight": 1,
    # },
]

ASASTATS_API_UNIT_PRICE_ENDPOINT = "https://www.asastats.com/api/unit-price/"

# # SETTINGS ERRORS
MISSING_ENVIRONMENT_VARIABLE_ERROR = "Environment variable is not set"

CONTENT_TYPES_FOR_EXTENSION = {
    ".zip": "application/x-zip-compressed",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
}

INVALID_ADDRESS_TEXT = _("Invalid Algorand address!")

#: Root addresses served from a template, one rendered copy per language for nginx.
TRANSLATED_FILES = {"auth_privacy.html": "legal/auth_privacy.html"}

BUNDLE_SEPARATION_CHARS = (" ", ",", ";", "_")
MAX_BUNDLE_SIZE = 5

MAX_VALUE_FRAGMENT_LIMIT = 2  # percentage
MAX_VALUE_FRAGMENT_BOUND = 2  # percentage
MAX_VALUE_CONCLUSION = 10  # percentage
MAX_VALUE_USE_HUNDREDTHS = True
MAX_VALUE_SKIP_POOL_PERCENTAGE = 0.1

ASC_DUST_LIMIT = 0.001

MISSING_RAW_TEXT = "'raw' object is missing!"
INVALID_BUNDLE_TEXT = _("Bundle doesn't exist!")
MISSING_ASSET_TEXT = "'asset' object is missing!"

ALGOD_EXCEPTIONS = (
    AlgodHTTPError,
    AlgodResponseError,
    AtomicTransactionComposerError,
    HTTPError,
    URLError,
    ConnectionResetError,
    RemoteDisconnected,
    TimeoutError,
)
ALGOD_ASSET_ERROR_TEXT = "asset does not exist"
ALGOD_APP_ERROR_TEXT = "application does not exist"
ALGOD_BOX_ERROR_TEXT = "box not found"

DISASSEMBLE_ENDPOINT = "/teal/disassemble"

EPOCH_IN_FUTURE = 2000000000
SECONDS_IN_YEAR = 365 * 24 * 60 * 60

TRANSMITTER_TIMEOUT = 60
UPDATERNFT_TIMEOUT = 1800
APIUPDATERNFT_TIMEOUT = 30
QUARTER = 0.72
PERMISSIONS_TTL = 40 * QUARTER

# FORBIDDEN_ADDRESSES = ["MVEKYHFLJ63UKDYGNKCJD7WO5KFJZFVFMJPSDAWLDIDP4LUP575YDOW6GI"]
FORBIDDEN_ADDRESSES = [
    "OMXLQTI5ZSMWTCIZA3O3YBW74BTCOI67SZTOEDHK3ZEDZ34Z3DEOQD4PW4",  # NFD escrow
]

BLANK_ADDRESS = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAY5HFKQ"

REQUESTS_USER_AGENTS = [
    "Mozilla/5.0 (X11; Linux x86_64; rv:98.0) Gecko/20100101 Firefox/98.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:108.0) Gecko/20100101 Firefox/108.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/109.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/109.0",
]

ELEMENTS_STYLING = {
    "login": {"icon": "account_circle"},
    "password": {"icon": "lock"},
    "email": {"icon": "mail"},
    "password1": {"icon": "lock"},
    "password2": {"icon": "lock"},
    "oldpassword": {"icon": "lock_open"},
    "help": {"icon": "help"},
    "home": {"icon": "home"},
    "auth_action": {"icon": "verified_user"},
    "auth_help": {"icon": "help_outline"},
    "cancel": {"icon": "highlight_off"},
    "add": {"icon": "library_add"},
    "save": {"icon": "save"},
    "menu": {"icon": "menu"},
    "logout": {"icon": "exit_to_app"},
    "edit": {"icon": "perm_identity"},
    "cta": {"icon": "call_to_action"},
    "close": {"icon": "close"},
    "editor": {"icon": "dashboard"},
    "template": {"icon": "library_books"},
    "reveal": {"icon": "more_vert"},
    "website": {"icon": "web"},
    "submit": {"icon": "send"},
    "add_circle": {"icon": "add_circle"},
    "remove": {"icon": "remove_circle"},
    "social": {"icon": "account_box"},
    "deactivate": {"icon": "do_not_disturb_alt"},
    "config": {"icon": "settings"},
    "history": {"icon": "history"},
    "upload": {"icon": "file_upload"},
    "import": {"icon": "cached"},
    "wizard": {"icon": "dynamic_feed"},
    "yes": {"icon": "check"},
    "first": {"icon": "first_page"},
    "prev": {"icon": "chevron_left"},
    "render": {"icon": "print"},
    "subscribe": {"icon": "account_balance_wallet"},
    "account": {"icon": "account_box"},
    "api": {"icon": "api"},
    "refresh": {"icon": "refresh"},
    "fingerprint": {"icon": "fingerprint"},
    "public": {"icon": "public"},
    "wallet": {"icon": "account_balance_wallet"},
    "swap": {"icon": "swap_vertical_circle"},
    "scroll_up": {"icon": "keyboard_arrow_up"},
}

DEPRECATED_LINK_PROVIDERS = ["cmc"]

# --- Wallet-connect address authorization ---------------------------------
ALGORAND_WALLETS = [
    {"id": "pera", "name": "Pera"},
    {"id": "defly", "name": "Defly"},
    {"id": "lute", "name": "Lute"},
    {"id": "kibisis", "name": "Kibisis"},
    {"id": "exodus", "name": "Exodus"},
]

# asastats engine authorizes on mainnet only.
WALLET_CONNECT_NETWORK_OPTIONS = ["mainnet"]

# Domain-scoped so a signature solicited elsewhere cannot be relayed here.
WALLET_CONNECT_NONCE_PREFIX = "asastats-auth:"

# Network pinning for the off-chain signature (defense in depth).
MAINNET_GENESIS_ID = "mainnet-v1.0"
MAINNET_GENESIS_HASH = "wGHE2Pwdvd7S12BL5FaOP20EGYesN73ktiC1qzkkit8="

DEFAULT_EXPLORER = "allo"
# `group` only where the page needs no block round; `{quoted}` is URL-encoded.
EXPLORERS = {
    "allo": {
        "name": "Allo",
        "base": "https://allo.info/",
        "address": "account/{value}",
        "asset": "asset/{value}",
        "transaction": "tx/{value}",
        "application": "application/{value}",
        "group": "tx/group/{quoted}",
    },
    "lora": {
        "name": "Lora",
        "base": "https://lora.algokit.io/mainnet/",
        "address": "account/{value}",
        "asset": "asset/{value}",
        "transaction": "transaction/{value}",
        "application": "application/{value}",
    },
    "pera": {
        "name": "Pera Explorer",
        "base": "https://explorer.perawallet.app/",
        "address": "address/{value}",
        "asset": "asset/{value}",
        "transaction": "tx/{value}",
        "application": "application/{value}",
        "group": "tx-group/{value}/",
    },
    "algosurf": {
        "name": "Algo Surf",
        "base": "https://algo.surf/",
        "address": "account/{value}",
        "asset": "asset/{value}",
        "transaction": "transaction/{value}",
        "application": "application/{value}",
    },
}

DEFAULT_ADDRESS_LAYOUT = "classic"
ADDRESS_LAYOUTS = {
    "classic": {
        "name": _("Classic"),
        "summary": _("One asset per row, breakdown beside the figure."),
        "template": "address.html",
        "compact": False,
        "tier": None,
    },
    "dynamic": {
        "name": _("Dynamic"),
        "summary": _("Grouped by where the money is, with charts and filters."),
        "template": "address_dynamic.html",
        "compact": False,
        "tier": "Intro",
    },
    "dynamic-compact": {
        "name": _("Dynamic compact"),
        "summary": _("The Dynamic layout as tiles, for narrow screens."),
        "template": "address_dynamic.html",
        "compact": True,
        "tier": "Asastatser",
    },
}
"""Address-page layouts the reader may choose between.

``template`` names the page the layout renders, and ``compact`` says whether it
renders in its dense form. The two axes are separate because they are not
one-to-one: the money column and its compact form are *one* template with a
flag, exactly as the prototype builds them (``.rows`` versus ``.rows.cards``).
Giving each layout its own template file instead would duplicate every asset
row, venue group and chart to change a handful of grid rules.

The layout key, not the template, is what the address page's cache entry is
keyed on -- two layouts sharing a template still differ in the markup they
produce, so they cannot share an entry. See ``core.views.BaseAddressView``.

``tier`` is the *minimum* subscription tier for that layout, or ``None`` for one
available to everybody. This is a per-entry gate rather than a single
permission check because the tiers cut through the list rather than around it:
the default layout is always available, Dynamic arrives with Intro, and Dynamic
compact arrives with Asastatser. Keys are persisted on ``Profile``, so treat
them as data: rename one and every reader who chose it silently falls back.
"""


#: Seconds between live-refresh polls. About one Algorand block (measured p50
#: 2.721s off the live node), because a block is what changes the figures - a
#: shorter interval asks the same question twice and a longer one is a page
#: that is visibly behind the explorer.
LIVEREFRESH_POLL_SECONDS = 3

#: How long the poll keeps running after the tab is hidden, in seconds.
#:
#: Not zero, so switching tabs for a moment does not cost a catch-up render on
#: the way back, and not forever, because every polling tab holds an `lvx`
#: subscription and the engine re-prices that page on every block for as long
#: as it does - about 27ms a block for a reader who may never return. The
#: heartbeat expires 90s after the last poll, so a tab that stops is dropped
#: from the engine's work without anything having to say so.
LIVEREFRESH_HIDDEN_GRACE_SECONDS = 300

#: Least time between two reloads the poll may order for one reader and page.
#:
#: **A page slower to render than its account is to transact never converges.**
#: The reload fires when the fingerprint the page was rendered with differs from
#: the one the engine has published, and the engine's counter steps on every
#: block that strikes the account. A bundle of five addresses with one busy
#: member is struck most blocks - so a page taking seven seconds to render is
#: already stale when it arrives, reloads, and is stale again on arrival. The
#: symptom is a page that reloads forever, every reload a cold render, and an
#: auto-refresh checkbox visibly flickering as each load re-reads localStorage.
#:
#: Sixty seconds is the cadence a non-subscriber's page already reloads at, so
#: the worst case degrades to exactly what everyone else gets. Values keep
#: arriving as fragments in between; what waits is only the row *structure*,
#: which is what a reload is for.
LIVEREFRESH_RELOAD_COOLDOWN_SECONDS = 60

#: Most per-asset fragments one poll may carry.
#:
#: **This bounds the reader's browser, not the engine.** `TRANSMITTER_LIVE_MAX_ASAS`
#: decides how much work the pass will do; nothing decided how much markup a
#: single response could ask htmx to parse and out-of-band swap. After a re-read
#: the engine sends every holding - deliberately, since that full payload is
#: what heals the diffs a three-second poll misses against a 2.7-second block -
#: and on one real account that measured 85 kB of fragments landing in a 22 MB
#: document, which no browser applies quickly.
#:
#: **A hundred, and measured rather than inherited.** It was a hundred while a
#: fragment meant one changed asset value; `11f5e9f` made it bound amounts and
#: positions too, so it began bounding a different quantity than the one it was
#: chosen for, and a wide page's poll reached 1,036 fragments.
#:
#: Measured with `live/tools/fragment_budget.py`: headless Chromium against a
#: page built to the shape of the one that pinned a reader's Firefox - 50,241
#: elements, 259 assets, 600 positions - with the real `liverefresh.js` loaded.
#: Median wall time for one poll, request through applied:
#:
#:      fragments        25      50     100     200     400    1036
#:      htmx 2.0.4       32     102     238     717    2713   16247
#:      htmx 4.0.0       55      45     100     160     313     753
#:
#: **On htmx 2 the cost was quadratic, and it was htmx's, not ours.** 2.0.4
#: dispatches its settle events over an accumulating list, so the k-th
#: out-of-band element fires k of them - 1,036 fragments produced 528,969
#: events. Confirmed with `liverefresh.js` removed entirely (identical counts)
#: and shown independent of page size (a 12,628-element page gives the same
#: milliseconds). 2.0.10 does not fix it.
#:
#: htmx 4 settles once per response, so the cost is linear and the per-fragment
#: figure *falls* with the batch, from 2.2 ms to 0.73 ms. The budget is
#: therefore a much weaker lever than it was, and a hundred costs about 100 ms.
#:
#: **Why not higher.** 200 is measured at 160 ms and would drain the widest page
#: in 6 polls rather than 11 - real headroom, deliberately not taken: 100 is
#: what the site ran with for months, so it changes no drain behaviour while the
#: htmx 4 upgrade beds in, and a poll's bytes double with it (11.4 kB against
#: 22.8 kB), which `ANALYSIS-bandwidth-lever.md` cares about more than the CPU.
#:
#: Nothing is dropped; the remainder waits in the session. Ordinary pages never
#: reach this, because an ordinary block moves a handful of figures - the
#: measured p50 poll is 2.8 kB and the p90 is 12 kB.
#:
#: **Re-measure if htmx changes again.** The number tracks the library, not the
#: markup: it moved from 100 to 50 and back purely on what htmx did with a batch.
LIVEREFRESH_MAX_FRAGMENTS = 100

#: Redis hash the engine writes a per-page fingerprint of the *holdings* into.
#:
#: Mirrors the engine's own `CACHE_KEY_LIVE_HOLDINGS`; the two services share
#: this key on the liveserver's Redis, as they do `lvx` and `lvp:`. Fields are
#: page keys - a raw address, or an uppercase bundle hash - exactly as the
#: engine's live pass writes them.
LIVEREFRESH_HOLDINGS_KEY = "lvh"

#: The engine's live payload, lvp:{page}, which expires two minutes after the
#: page was last published. Its absence means the engine is not watching the page.
LIVEREFRESH_PAYLOAD_PREFIX = "lvp"

#: How long a touch keeps a page - or an address - counted as being watched.
#:
#: **Mirrors the engine's `LIVE_SUBSCRIPTION_SECONDS`**, which is the window it
#: applies when reading `lvx`: anything scored older than this is not re-priced.
#: The per-reader warm set ages on the same number so that an address stops
#: counting against a reader's budget at the same moment it stops being
#: re-priced for them. The two services deploy separately, so this is a copy of
#: the engine's constant rather than a shared one, and the pair must move
#: together.
LIVEREFRESH_SUBSCRIPTION_SECONDS = 90
