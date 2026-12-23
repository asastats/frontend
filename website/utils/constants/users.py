"""Module containing constants related to user authentication system."""

from collections import namedtuple

from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy

BundleLimit = namedtuple("BundleLimit", ["count", "size"])

PERMISSION_APP_ID = 2685515413
PERMISSION_VALUE_START = 16

SUBSCRIPTION_TIER_PERMISSIONS = {
    "Intro": 2_329_968_943,
    "Asastatser": 23_299_689_438,
    "Professional": 258_885_438_200,
    "Cluster": 3_236_067_977_500,
}

#: Assets a signed-in reader may watch, by tier (user, 2026-11-30).
WATCHLIST_SIZE_PER_TIER = {
    "Trial": 10,
    "Intro": 25,
    "Asastatser": 50,
    "Professional": 100,
    "Cluster": 200,
}

#: Server API keys one account may hold, by tier (user, 2026-11-30, #60).
SERVER_KEYS_PER_TIER = {"Professional": 2, "Cluster": 5}
#: Every server key starts with this, so it is told apart from a JWT.
SERVER_KEY_PREFIX = "asak_"
#: Characters of a key shown in the list after it is created.
SERVER_KEY_SHOWN = 12
SERVER_KEY_NAME_LEN = 50
#: Top holders runs of new assets a day, by tier (user, 2026-11-30, #26).
TOP_HOLDERS_RUNS_PER_TIER = {"Professional": 3, "Cluster": 20}
#: Open WebSocket API connections per account, by tier (user, 2026-11-30, #49).
WEBSOCKET_CONNECTIONS_PER_TIER = {"Professional": 3, "Cluster": 20}
SERVER_KEY_TIER_ERROR = _("Server keys come with Professional and Cluster subscriptions.")
SERVER_KEY_COUNT_ERROR = ngettext_lazy(
    "Your subscription allows %(limit)s server key. Revoke it to create another.",
    "Your subscription allows %(limit)s server keys. Revoke one to create another.",
    "limit",
)
SERVER_KEY_NAME_ERROR = _("Give the key a name, so you can tell it apart later.")
SERVER_KEY_REVOKED_MESSAGE = _("Server key revoked. It stops working immediately.")
SERVER_KEY_NOT_FOUND_ERROR = _("That server key no longer exists.")
API_TOKENS_REVOKED_MESSAGE = _("All tokens revoked. They stop working immediately.")
#: Not translated: only the accounts in `API_LIVE_SHARED_TOKEN_USER_IDS` see it.
API_TOKENS_SHARED_ERROR = (
    "The website or the phone app works with a token of this account, so its tokens "
    "can't be revoked here."
)

SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT = {
    "Trial": (BundleLimit(0, 5),),
    "Intro": (BundleLimit(3, 8),),
    "Asastatser": (BundleLimit(3, 15), BundleLimit(5, 10)),
    "Professional": (BundleLimit(3, 35), BundleLimit(5, 15), BundleLimit(10, 10)),
    "Cluster": (
        BundleLimit(3, 100),
        BundleLimit(5, 35),
        BundleLimit(10, 15),
        BundleLimit(20, 10),
    ),
}

SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT = {
    "Trial": (BundleLimit(0, 0),),
    "Intro": (BundleLimit(0, 0),),
    "Asastatser": (BundleLimit(0, 10), BundleLimit(1, 8)),
    "Professional": (BundleLimit(0, 15), BundleLimit(1, 10), BundleLimit(2, 8)),
    "Cluster": (
        BundleLimit(0, 35),
        BundleLimit(1, 15),
        BundleLimit(2, 10),
        BundleLimit(2, 8),
    ),
}

MANDATORY_VALUES_SIZE = 48

BUNDLENAME_REGEX = r"([-a-zA-Z0-9_\.]{1,50})"

HASHIDS_SALT = "YKmvVHqkEh"

ADMPOOL_ADDRESS = "E7TR4BUASOGSHRRE2IBUHTHSNZGKU2DQDU5UF77L7VBITNVQGW5SCMS7OI"
ADMPOOL_AUTHORIZATION_MIN_ROUND = 45500000

TOO_LONG_USER_FIRST_NAME_ERROR = _("User name is limited to 30 characters only")
TOO_LONG_USER_LAST_NAME_ERROR = _("User last name is limited to 150 characters only")

TOO_LONG_BUNDLE_NAME_ERROR = _("Bundle name should contain no more than 50 characters")
TOO_LONG_BUNDLE_ADDRESSES_ERROR = _("Too long addresses field")

DUPLICATE_BUNDLE_NAME_ERROR = _("You've already have got this bundle name")
DUPLICATE_BUNDLE_ERROR = _("You've already have got such a bundle")

REQUIRED_BUNDLE_NAME_ERROR = _("This field is required")
REQUIRED_BUNDLE_ADDRESSES_ERROR = _("A public Algorand address is required")

DUPLICATE_PUBLIC_BUNDLE_NAME_ERROR = _("This bundle name is occupied")
BUNDLE_ADDRESSES_LIMIT_HELP_TEXT = _("Maximum number of addresses in a bundle is {}.<br>")
PUBLIC_BUNDLE_ADDRESSES_LIMIT_HELP_TEXT = _(
    "Maximum number of addresses in a public bundle is {}."
)
PUBLIC_BUNDLE_ADDRESSES_NOT_ALLOWED_HELP_TEXT = _(
    "Your subscription tier doesn't allow creating a new public bundle."
)

BUNDLE_NAME_NOT_FOUND_ERROR = _("Bundle name not found!")
BUNDLE_NOT_VIEWABLE_ERROR = _(
    "A bundle of more than {} addresses can be viewed by its owner, "
    "or by anyone once the owner makes it public."
)

BUNDLE_NAME_DELETED_MESSAGE = _("Bundle name has been deleted")

ADJUST_BUNDLE_NAMES_SIZE_ERROR = _(
    "Decrease number of bundle names and/or their size to fit your "
    "<a href='/subscriptions/' target='_blank' rel='noopener'>subscription tier</a>."
)
#: The app's variant: no link towards buying (core.appclient.purchase_hidden).
ADJUST_BUNDLE_NAMES_SIZE_ERROR_APP = _(
    "Decrease number of bundle names and/or their size to fit your subscription tier."
)
AUTHORIZATION_TRANSACTION_CONFIRMED_MESSAGE = _("Address is authorized!")
AUTHORIZATION_TRANSACTION_ERROR_MESSAGE = _(
    "Authorization transaction to our escrow not found!"
)

SYSTEM_RESERVED_URL_PATH_ERROR = _("The name is a reserved system URL")
ADDRESS_AND_ALGO_NAME_URL_PATH_ERROR = _(
    "NFDomains .algo names are not allowed as bundle names"
)

BUNDLENAME_PUBLIC_HELP_TEXT = _("Make bundle name unique and publicly accessible by anyone")
