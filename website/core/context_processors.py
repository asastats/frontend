"""Inject this deployment's backend capabilities (Gate A) into every template."""

import json
import logging
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

from api.client import BackendError, fetch_capabilities
from core import appclient

logger = logging.getLogger(__name__)

#: Written by build-typefaces.py beside the stylesheet it generates, so the
#: pairings offered and the CSS backing them come from one run. Not
#: STATICFILES_DIRS[0]: production puts static/build first (see logbook).
_TYPEFACES_PATH = settings.BASE_DIR.parent / "static" / "css" / "typefaces.json"
_TYPEFACES_CACHE = None

_CACHE_KEY = "deployment_capabilities"
_CACHE_TTL = 300  # seconds; tier changes take effect within this window

#: The primary navigation, in the order it is shown. Entries are url names so
#: the header can mark the active one by comparing against the resolved url --
#: no page has to declare where it is.
#:
#: Two lists, because the row is short and what belongs in it depends entirely
#: on who is reading. A signed-in reader wants their portfolio and a way out; a
#: signed-out one wants a way in and a reason to stay. Offering Home to someone
#: who cannot use it, or Subscriptions to someone who already subscribes, is
#: what padding this row to a single fixed list costs.
#:
#: Everything not here is still reachable from the footer, which is the full
#: map. This row is the short list, not the sitemap.
MAIN_NAVIGATION_AUTHENTICATED = [
    ("home", _("Home")),
    ("swagger-ui", "API"),
    ("account_logout", _("Log out")),
]

MAIN_NAVIGATION_ANONYMOUS = [
    ("swagger-ui", "API"),
    ("subscriptions", _("Subscriptions")),
]

#: The profile section's sub-navigation, in the order it is shown. Rendered by
#: base_profile.html, so adding a page there is a change here and nowhere else.
PROFILE_SECTIONS = [
    ("profile", _("Profile")),
    ("profile_account", _("Account")),
    ("profile_api", _("API token")),
    ("profile_addresses", _("Addresses")),
    ("profile_settings", _("Settings")),
    ("profile_watchlist", _("Watchlist")),
    ("profile_reports", _("CSV reports")),
    ("profile_appearance", _("Appearance")),
]


def load_typefaces():
    """Return {theme: {display, sans, mono}}, read once per process.

    Read from disk rather than imported: the file is build output, and a
    missing or unreadable one must degrade to "no typefaces offered" rather
    than take every page down with it.

    :return: dict
    """
    global _TYPEFACES_CACHE
    if _TYPEFACES_CACHE is None:
        try:
            _TYPEFACES_CACHE = json.loads(_TYPEFACES_PATH.read_text())
        except (OSError, ValueError):
            logger.warning("Could not read %s", _TYPEFACES_PATH, exc_info=True)
            _TYPEFACES_CACHE = {}
    return _TYPEFACES_CACHE


def deployment_capabilities(request):
    """Return {"deployment_capabilities": {"permission": <int>, ...}}.

    Cached briefly so we don't hit the backend on every request. On failure we
    return a zero-permission stub so gated links simply don't render.
    """
    caps = cache.get(_CACHE_KEY)
    if caps is None:
        try:
            caps = fetch_capabilities()

        except (BackendError, Exception):  # noqa: BLE001 - never break rendering
            logger.warning("Could not fetch deployment capabilities", exc_info=True)
            caps = {"permission": 0}

        cache.set(_CACHE_KEY, caps, _CACHE_TTL)

    return {"deployment_capabilities": caps}


def main_navigation(request):
    """Return the primary navigation for base.html.

    The signed-out list has no Log in entry: logging in opens a dialog rather
    than navigating anywhere, so it has no url name to reverse and the header
    renders it itself, ahead of these.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return {"main_navigation": MAIN_NAVIGATION_AUTHENTICATED}

    if appclient.purchase_hidden(request):
        return {
            "main_navigation": [
                entry for entry in MAIN_NAVIGATION_ANONYMOUS if entry[0] != "subscriptions"
            ]
        }

    return {"main_navigation": MAIN_NAVIGATION_ANONYMOUS}


def profile_navigation(request):
    """Return the profile sub-navigation for base_profile.html.

    A context processor rather than a per-view context entry: every page in
    the section renders the same nav, and five views each building their own
    copy is five chances for them to disagree about the order or a label.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    return {"profile_sections": PROFILE_SECTIONS}


def global_constants(request):
    """Return collection of project's constants.

    :param request: HTTP request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    return {
        "WEBSITE_NAME": settings.WEBSITE_NAME,
        "WEBSITE_SHORT_NAME": settings.WEBSITE_SHORT_NAME,
        "WEBSITE_URL": settings.WEBSITE_URL,
        "WEBSITE_DOMAIN": settings.WEBSITE_DOMAIN,
        "WEBSITE_BASE_DOMAIN": settings.WEBSITE_BASE_DOMAIN,
        "BASE_CDN_URL": settings.BASE_CDN_URL,
        "X_HANDLE": settings.X_HANDLE,
        "SUBREDDIT_NAME": settings.SUBREDDIT_NAME,
        "ANDROID_APP": settings.ANDROID_APP,
        "IOS_APP": settings.IOS_APP,
        "MEDIUM_NAME": settings.MEDIUM_NAME,
        "DISCORD_INVITE": settings.DISCORD_INVITE,
        "GITHUB_ORGANIZATION": settings.GITHUB_ORGANIZATION,
        "APPLE_SIGN_IN": settings.APPLE_SIGN_IN_ENABLED,
        # How many rows an address page section shows before offering the rest,
        # and how many each press adds. Published rather than repeated in the
        # browser, because the template renders the first fold and `toolbar.js`
        # / `showmore.js` render every one after it -- two implementations of
        # one rule reading the number from two places will eventually disagree
        # about it. Both designs read these now; design 1's magnitude cutoff and
        # the `ADDRESS_SECTION_FLOOR` it needed are gone.
        "ADDRESS_INITIAL_ASSETS": settings.ADDRESS_INITIAL_ASSETS,
        "ADDRESS_INITIAL_COLLECTIONS": settings.ADDRESS_INITIAL_COLLECTIONS,
        # What a reader may choose instead. Published for the appearance page's
        # control; the address page itself never reads it, because the choice
        # lives in `localStorage` and is applied by the scripts - that page is
        # shared-cached and must not carry per-reader state.
        "ADDRESS_FOLD_CHOICES": settings.ADDRESS_FOLD_CHOICES,
        "AVAILABLE_THEMES": settings.AVAILABLE_THEMES,
        "AVAILABLE_THEMES_BY_SCHEME": settings.AVAILABLE_THEMES_BY_SCHEME,
        # What the header dropdown starts from. The appearance page uses the
        # full set above; these are the ten it offers before a reader has
        # picked anything of their own.
        "DEFAULT_THEMES_BY_SCHEME": settings.DEFAULT_THEMES_BY_SCHEME,
        "RECENT_THEMES_SHOWN": settings.RECENT_THEMES_SHOWN,
        # The pair the signed-out light/dark switch flips between.
        "BRAND_THEME_LIGHT": settings.BRAND_THEME_LIGHT,
        "BRAND_THEME_DARK": settings.BRAND_THEME_DARK,
        # Named in the picker. Several themes are third-party and
        # CC BY 4.0, which makes the credit a licence condition.
        "THEME_ATTRIBUTION": settings.THEME_ATTRIBUTION,
    }


def walletconnect(request):
    """Expose the WalletConnect project id to template context.

    :param request: current request (unused; signature required by Django)
    :type request: django.http.HttpRequest
    :return: mapping with the WalletConnect project id
    :rtype: dict
    """
    return {
        "WALLET_CONNECT_PROJECT_ID": getattr(settings, "WALLET_CONNECT_PROJECT_ID", "")
    }


def app_client(request):
    """Expose the request's ASA Stats app client (None in a browser) and
    whether calls to buy or upgrade are hidden from it.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :return: dict
    """
    return {
        "APP_CLIENT": appclient.app_client(request),
        "PURCHASE_HIDDEN": appclient.purchase_hidden(request),
        "PURCHASE_HIDDEN_TEXT": appclient.PURCHASE_HIDDEN_TEXT,
    }
