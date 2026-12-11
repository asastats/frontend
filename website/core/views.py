"""Module containing core app's views."""

import logging
import os
import re
import sys
import uuid
from datetime import UTC, datetime

from algosdk.encoding import is_valid_address
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import redirect_to_login
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.contrib.staticfiles import finders
from django.http import (
    Http404,
    HttpResponse,
    HttpResponseRedirect,
    HttpResponseServerError,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.template import loader
from django.template.defaultfilters import slugify
from django.urls import reverse, reverse_lazy
from django.utils.cache import patch_cache_control
from django.utils.decorators import method_decorator
from django.utils.translation import gettext
from django.views import View
from django.views.decorators.cache import cache_page, never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.generic import CreateView, DetailView, UpdateView
from django.views.generic.base import RedirectView, TemplateView
from django.views.generic.detail import SingleObjectMixin
from django.views.generic.edit import DeleteView, FormView
from redis import BusyLoadingError
from rest_framework_simplejwt.tokens import RefreshToken

from api.client import (
    BackendError,
    nft_market_stats,
    download_export,
    download_export_run,
    fetch_collection_items,
    fetch_price,
)
from api.main import fetch_and_serialize_account
from api.widgets import bundle_and_addresses_from_path
from core.appclient import (
    app_cache_prefix,
    purchase_hidden,
    subscriptions_redirect,
    supported_wallets,
    widget_hidden,
)
from core.context_processors import load_typefaces
from core.forms import (
    DeactivateProfileForm,
    ProfileBundleNameForm,
    ProfileDirectPricesForm,
    ProfileExplorerForm,
    ProfileFiatForm,
    ProfileFormSet,
    ProfileLayoutForm,
    ProfileLiveRefreshForm,
    ProfileRouterForm,
    ProfileTooltipsForm,
    UpdateUserForm,
)
from core.helpers import (
    cancel_export,
    check_export_status,
    check_forbidden_addresses,
    check_pnl_state,
    may_view_bundle,
    own_export_status,
    prepare_tax_context,
    reset_export,
    start_export,
)
from core.models import ApiKey, BundleName, Profile
from core.permission_provider import get_permission_provider
from core.permissions import (
    CanAccessApiMixin,
    CanAccessAppearanceMixin,
    CanAccessAuthorizeMixin,
    CanAddBundleNameMixin,
    CanUseBundleNamesMixin,
)
from core.templatetags.core_extras import export_access, historic_access, pnl_access
from utils.cache import cached_live_holdings
from utils.charts import (
    prepare_base_charts_from_serialized_data,
    prepare_consolidated_charts_from_serialized_data,
)
from utils.clients import redis_instance
from utils.constants.core import (
    ALGOD_EXCEPTIONS,
    CACHE_TTL_ADDRESS,
    CACHE_TTL_CUSTOM_ADDRESS,
    CACHE_TTL_NFT_MARKET,
    CONTENT_TYPES_FOR_EXTENSION,
    DEFAULT_ADDRESS_LAYOUT,
    LIVEREFRESH_HIDDEN_GRACE_SECONDS,
    LIVEREFRESH_POLL_SECONDS,
    MAX_BUNDLE_SIZE,
    TRANSLATED_FILES,
)
from utils.constants.nameservice import NAME_SERVICE_MULTIPLE
from utils.constants.tax import TAX_CANCEL_FAILED_MESSAGE, TAX_PROCESSING_NOTE
from utils.constants.users import (
    AUTHORIZATION_TRANSACTION_CONFIRMED_MESSAGE,
    AUTHORIZATION_TRANSACTION_ERROR_MESSAGE,
    BUNDLE_NAME_DELETED_MESSAGE,
    BUNDLE_NAME_NOT_FOUND_ERROR,
    BUNDLE_NOT_VIEWABLE_ERROR,
    SERVER_KEY_COUNT_ERROR,
    SERVER_KEY_NAME_ERROR,
    SERVER_KEY_NAME_LEN,
    SERVER_KEY_NOT_FOUND_ERROR,
    SERVER_KEY_REVOKED_MESSAGE,
    SERVER_KEY_TIER_ERROR,
)
from utils.fiat import USD_FIAT, fiat_code_for_user, fiat_for_user
from utils.helpers import (
    NameServiceUnavailable,
    check_algorand_address,
    check_bundle_addresses,
    create_bundle,
    load_transparency_reports,
    random_slogan,
    safe_referer,
    weighted_randomized_banner,
)
from utils.layouts import layout_compact, layout_for_user, layout_template
from utils.userhelpers import (
    check_authorization_transaction,
    liverefresh_terms,
)
from walletauth.gating import is_linked_to_user, linked_addresses_for_user
from widgets.inhouse.liverefresh.views import recent_log_events
from widgethost.registry import (
    swap_client_cfg,
    swap_endpoint_urls,
    swap_entry_url,
    swap_holdings_tmpl,
    swap_routers,
    swap_sdk_static,
)

from .forms import AddressForm, ExportDownloadForm, ExportForm

logger = logging.getLogger(__name__)

CACHE_TTL = getattr(settings, "CACHE_TTL", 60 * 90)

#: Which item template each address-page layout renders an opened NFT with.
#:
#: Keyed on the layout rather than on its template: the two dynamic layouts
#: share one page and differ only by a compact flag.
NFT_ITEM_TEMPLATES = {
    "classic": "snippets/nfts/item.html",
    "dynamic": "snippets/dynamic/nft.html",
    "dynamic-compact": "snippets/dynamic/nft.html",
}


@cache_page(CACHE_TTL)
def assets_file(request, suffix):
    """Helper view to retrieve zip, pdf, jpg, eps, svg and png assets files."""
    path = os.path.join(
        settings.STATIC_ROOT,
        "assets/",
        "{}-{}".format(settings.WEBSITE_SHORT_NAME, suffix),
    )
    try:
        response = HttpResponse(
            open(path, "rb"),
            content_type="{}".format(
                CONTENT_TYPES_FOR_EXTENSION[os.path.splitext(path)[1]]
            ),
        )

    except FileNotFoundError:
        raise Http404

    response["Content-Disposition"] = 'attachment; filename="{}"'.format(
        os.path.basename(path)
    )
    return response


def index_file(request, filename):
    """Return text/plan content_type defined by provided `filename`.

    'robots.txt' file is served this way.
    """
    return render(request, filename, {}, content_type="text/plain")


def service_worker(request):
    """Serve the alerts service worker from the site root.

    **From `/`, not `/static/`.** A service worker's scope is the path it is
    served from, so one under `/static/` could only receive events for
    `/static/`.

    Rendered rather than read from disk, so the template can carry the site's
    name and the file can live with the widget that owns it.
    """
    return render(
        request,
        "alerts/service-worker.js",
        {},
        content_type="text/javascript",
    )


def html_file(request, filename):
    """Return the static html file defined by provided `filename`.

    Production's nginx answers these addresses first (docs/logbook.md); the
    privacy policy is a template, rendered here in the reader's language.
    """
    if filename in TRANSLATED_FILES:
        return render(request, TRANSLATED_FILES[filename])
    path = finders.find(filename)
    if path is None:
        raise Http404
    with open(path, encoding="utf-8") as html:
        return HttpResponse(html.read(), content_type="text/html; charset=utf-8")


@cache_page(CACHE_TTL)
def social_icons(request, suffix):
    """Helper view to retrieve social icons files served from our emails."""
    path = os.path.join(settings.STATIC_ROOT, "img/social/", "{}".format(suffix))
    response = HttpResponse(
        open(path, "rb"),
        content_type="{}".format(CONTENT_TYPES_FOR_EXTENSION[os.path.splitext(path)[1]]),
    )
    response["Content-Disposition"] = 'attachment; filename="{}"'.format(
        os.path.basename(path)
    )
    return response


# # HANDLERS
def custom_server_error(request, template_name="500.html"):
    """Custom handler for server errors.

    For Redis BusyLoadingError redirect to the error page that refreshes
    after 1 minute, with the target being request.path.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param template_name: server error template page to render
    :type template_name: str
    :var typ: class of the error raised
    :type typ: class
    :var template: rendered template in response
    :type template: object
    :return: :class:`django.http.HttpResponseServerError`
    """
    typ, _, _ = sys.exc_info()
    if typ in (BusyLoadingError, ConnectionError):
        template_name = "500r.html"
        logger.warning(
            "Server error 500 - %s - for path '%s'!" % (str(typ), request.path)
        )
    template = loader.get_template(template_name)
    # no context processors here: they may need the Redis that just failed
    return HttpResponseServerError(
        template.render({"WEBSITE_URL": settings.WEBSITE_URL})
    )


@method_decorator(csrf_protect, name="dispatch")
class IndexView(FormView):
    """Root page of the site."""

    template_name = "index.html"
    form_class = AddressForm
    addresses = None

    def form_valid(self, form):
        """Set instance address variable to form's address field value."""
        self.addresses = form.cleaned_data.strip()
        return super().form_valid(form)

    def form_invalid(self, form):
        """Change POST data and return form invalid."""
        non_field_errors = form.errors.get("__all__", [])
        if len(non_field_errors) and NAME_SERVICE_MULTIPLE in non_field_errors[0]:
            address = non_field_errors[0].split(NAME_SERVICE_MULTIPLE)[1]
            post = self.request.POST.copy()
            post["bundle"] = ""
            post["address"] = address
            form = self.form_class(post)
            form.add_error("bundle", address)
        return super().form_invalid(form)

    def get_context_data(self, *args, **kwargs):
        """Update context with a random header text.

        :var context["header"]: header text to render
        :type context["header"]: str
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        context["header"] = random_slogan()
        context["banner"] = weighted_randomized_banner()
        return context

    def get_success_url(self):
        """Update success url with form's addresses value."""
        if " " in self.addresses:
            bundle = create_bundle(self.addresses)
            return reverse("bundle", args=[bundle])
        return reverse("address", args=[self.addresses])


@method_decorator(cache_page(CACHE_TTL), name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class BaseNameServiceView(RedirectView):
    """Base name service class for redirecting to related address view."""

    permanent = False
    pattern_name = "address"
    suffix = ""

    def dispatch(self, request, *args, **kwargs):
        """Central method responsible for defining redirect based on URL argument.

        :var entry: address or addresses separated by space
        :type entry: str
        """
        try:
            entry = check_algorand_address(args[0] + self.suffix)
        except NameServiceUnavailable as error:
            messages.error(request, error.message)
            return redirect("index")

        if " " in entry:
            entry = create_bundle(entry)
            self.pattern_name = "bundle"
        return super().dispatch(request, entry, *args, **kwargs)

    def get_redirect_url(self, *args, **kwargs):
        """Return URL for address/bundle page or index page for error."""
        if self.pattern_name == "bundle" or is_valid_address(args[0]):
            return super().get_redirect_url(args[0], **kwargs)
        return reverse("index")


class AnsView(BaseNameServiceView):
    """ANS name provided in URL redirects to related address view."""

    suffix = "/ans"


class NfdView(BaseNameServiceView):
    """NFD name provided in URL redirects to related address view."""

    suffix = "/nfd"


class NameServiceView(BaseNameServiceView):
    """Name provided in URL redirects to related address view."""

    def dispatch(self, request, *args, **kwargs):
        """Central method responsible for defining redirect based on URL argument.

        :var entry: address or addresses separated by space
        :type entry: str
        """
        try:
            return super().dispatch(request, *args, **kwargs)
        except ValidationError:
            pass

        form = AddressForm(self.request.POST, initial={"address": args[0]})
        form.errors["__all__"] = []
        form.add_error("bundle", self.args[0])
        return render(self.request, "index.html", {"form": form})


def _invalid_address(request, url_value):
    """Render the index with the address form's own error for `url_value`.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :param url_value: invalid 58-character value found in URL
    :type url_value: str
    :var form: address form bound to the URL value, so it carries the error
    :type form: :class:`AddressForm`
    :return: :class:`django.http.HttpResponse`
    """
    form = AddressForm(data={"address": url_value})
    form.is_valid()
    return render(request, "index.html", {"form": form})


def _bundle_not_viewable(request):
    """Send a reader who may not view a large bundle back to the index, told why."""
    messages.error(request, BUNDLE_NOT_VIEWABLE_ERROR.format(MAX_BUNDLE_SIZE))
    return redirect("index")


@method_decorator(csrf_protect, name="dispatch")
class BaseAddressView(TemplateView):
    """View for presenting account data.

    Consumes the API 2.0 serialized payload via
    :func:`api.main.fetch_and_serialize_account` rather than building a
    presentation-shaped context directly. The chart datasets emitted to the
    template are produced by the ``*_from_serialized_data`` helpers in
    :mod:`utils.charts`, so the website and the JSON API share a single
    source of truth (and the API's bundle-level cache).

    Context written by :meth:`get_context_data`:

    - ``banner``, ``finished_tax`` -- unchanged page-level extras.
    - ``account`` -- the API 2.0 serialized payload (see
      :class:`api.serializers.EvaluatedAccountSerializer`).
    - ``address`` *or* ``bundle`` -- the address list, written under the
      key that matches the URL type, mirroring the legacy convention so
      template URL helpers (``export_bundle`` etc.) keep working.
    - ``is_bundle`` -- convenience boolean for template dispatch.
    - ``asachart``, ``nftchart``, ``distchart``, ``ratiochart``,
      ``nftfloorchart`` -- chart datasets in the existing JS-consumed shape.
    - ``colors``, ``nft_colors`` -- color-slot maps emitted alongside charts.
    - ``consolidated`` -- :class:`utils.structs.Consolidated` totals.

    Legacy context keys (``asas``, ``values``, ``nft_values``, ``total``,
    ``online``, ``points``, ``warning``, ``information``) are intentionally
    no longer written; the Phase 2 template rewrite rebinds the snippets
    onto ``account`` directly.
    """

    cache_timeout = CACHE_TTL_ADDRESS

    #: The layout to render, replaced per request by :meth:`dispatch`. A class
    #: attribute rather than something only ``dispatch`` sets, so the view is
    #: constructible and renderable on its own: ``get_context_data`` and
    #: ``get_template_names`` both read it, and a view whose context blows up
    #: unless a particular earlier method ran is a trap for the next caller.
    #: The default is the ungated layout, so the fallback is always renderable.
    layout = DEFAULT_ADDRESS_LAYOUT

    #: The engine's fingerprint of what this page holds, replaced per request by
    #: :meth:`dispatch`. A class attribute for the same reason as ``layout``:
    #: ``get_context_data`` reads it, and a view that cannot be rendered unless
    #: one particular earlier method ran is a trap for the next caller.
    #:
    #: Empty is the honest default -- it is what every page the engine has never
    #: watched carries, and the widget treats it as "nothing to compare", which
    #: is exactly right for a view rendered without a request behind it.
    live_holdings = ""

    #: The reader's fiat, set by ``dispatch`` and part of the cache key.
    fiat = USD_FIAT

    #: The reader's tooltip setting, set by ``dispatch`` and part of the cache key.
    show_tooltips = True

    #: Direct-pools-only prices, set by ``dispatch`` and part of the cache key.
    direct_prices = False

    def dispatch(self, request, *args, **kwargs):
        """Validate URL value, resolve any bundle, render through the layout's
        own cache entry.

        The caching happens here rather than as a decorator on the class because
        the entry has to be keyed on *(address, layout)*, and the layout is only
        known once there is a request to read it from. ``cache_page`` keys on
        the full path plus the headers named in ``Vary``, neither of which
        carries a server-side preference, so the layout is folded in as the key
        prefix -- one entry per layout per address, and readers on the same
        layout still share.

        ``Vary: Cookie`` cannot do this job. ``cache_page`` is a view decorator,
        so ``learn_cache_key`` records what to key on before
        ``SessionMiddleware`` appends that header, and it therefore plays no
        part in the lookup; and even if it did, keying on the whole cookie would
        give every session its own entry and lose the sharing entirely.

        Validation runs before the cache is consulted, so a forbidden address is
        rejected on every request rather than only on a miss.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var url_value: address or bundle value found in url
        :type url_value: str
        :var addresses: public Algorand addresses separated by spaces
        :type addresses: str
        :var cached: the parent dispatch wrapped in this layout's cache entry
        :type cached: function
        :return: object
        """
        url_value = self.args[0].upper()
        if len(url_value) > 50 and not is_valid_address(url_value):
            return _invalid_address(request, url_value)

        check_forbidden_addresses(url_value)

        if len(url_value) > 50:
            # Single 58-char address: the URL value *is* the address list.
            self.addresses = url_value

        else:
            # 40-char bundle hash: resolve via cache. An empty result means
            # the hash isn't known to us; bounce to index rather than 500.
            self.addresses = check_bundle_addresses(url_value)
            if self.addresses == "":
                return redirect("index")

            check_forbidden_addresses(self.addresses)
            if not may_view_bundle(getattr(request, "user", None), self.addresses):
                return _bundle_not_viewable(request)

        self.layout = layout_for_user(getattr(request, "user", None))
        self.fiat = fiat_for_user(getattr(request, "user", None))
        self.show_tooltips = _shows_tooltips(getattr(request, "user", None))
        self.direct_prices = _uses_direct_prices(getattr(request, "user", None))
        self.live_holdings = self._live_holdings(url_value)
        key_prefix = (
            f"layout-{self.layout}-{self._entitlement_key(request)}"
            f"-fiat-{self.fiat['code']}-{self.live_holdings}"
        )
        # Only when off, so every existing entry keeps its key.
        if not self.show_tooltips:
            key_prefix = f"{key_prefix}-notips"
        if self.direct_prices:
            key_prefix = f"{key_prefix}-direct"
        if app_cache_prefix(request):
            key_prefix = f"{app_cache_prefix(request)}-{key_prefix}"
        cached = cache_page(self.cache_timeout, key_prefix=key_prefix)(super().dispatch)
        response = cached(request, *args, **kwargs)
        # Server cache only for a signed-in reader: their settings change the page.
        if getattr(getattr(request, "user", None), "is_authenticated", False):
            _no_browser_cache(response)
        return response

    def _live_holdings(self, url_value):
        """Return the engine's fingerprint of what this page holds.

        **It is folded into the ``cache_page`` key**, or the reload the widget
        orders would be answered out of an entry built before the holdings
        changed and the reader would be sent round the loop again.

        ``url_value`` is already the engine's own page key: the raw address for
        a single one, and the uppercase hex digest ``dispatch`` produced for a
        bundle.

        Empty for every page the engine has never read, which keys those pages
        exactly as they were keyed before. A Redis that will not answer falls
        back to the same empty value rather than taking the page with it: this
        page renders from the engine's API, not from this key.

        :param url_value: address or bundle hash from the URL, upper-cased
        :type url_value: str
        :return: str
        """
        try:
            return cached_live_holdings(url_value, redis_instance())
        except Exception:  # noqa: BLE001 - see above
            logger.warning("live holdings unreadable for %s", url_value[:6])
            return ""

    def _entitlement_key(self, request):
        """Return a token separating readers whose page differs by entitlement.

        The layout is not the only per-reader thing rendered into this page: the
        header carries Historic data, Profit and loss and CSV export links, each
        behind its own gate, and neither is part of the path or of any header. Keyed on
        the layout alone, an anonymous visitor and a subscriber share one entry
        -- both resolve to ``classic`` -- so whoever asks for an address first
        decides what everyone else sees until it expires. An anonymous request
        hides the export link from every signed-in reader; a signed-in one
        offers it to visitors who cannot use it.

        Folded into the prefix rather than solved with ``Vary``, for the reason
        given in ``dispatch``: keying on the cookie would give every session its
        own entry and lose the sharing this cache exists for. Three booleans add
        at most eight entries per address per layout, and readers who see the
        same page still share one.

        The gates are the template's own filters rather than a reimplementation
        of them, so the key cannot come to a different conclusion than the
        markup it is keying.

        The size is the address count, which is fixed for a given URL, so it
        does not vary within an entry. The deployment-level gate is deliberately
        absent: it is the same answer for every reader, so it separates nobody.

        Cheap enough to run before every read: the export gate is arithmetic on
        settings, and the historic one is a lookup in a manifest registry
        memoised for the life of the process. The one real cost is resolving
        `.profile`, a single indexed row for a signed-in reader and nothing at
        all for an anonymous one -- which is the least it can cost to know which
        entry to read.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: str
        """
        profile = getattr(getattr(request, "user", None), "profile", None)
        size = len(self.addresses.split())
        return "e{}h{}p{}".format(
            int(bool(export_access(profile, size))),
            int(bool(historic_access(profile, size))),
            int(bool(pnl_access(profile, size))),
        )

    def get_template_names(self):
        """Return the template the reader's layout renders.

        :return: list
        """
        return [layout_template(self.layout)]

    def get_context_data(self, *args, **kwargs):
        """Populate context with the API 2.0 serialized payload plus charts.

        :var context: object containing all the data needed for rendering
        :type context: dict
        :var url_value: address or bundle value found in url (length-based
            discriminator between single-address and bundle)
        :type url_value: str
        :var account: API 2.0 serialized payload
        :type account: dict
        :var address_list: parsed list of addresses (one for single-address
            views, multiple for bundles)
        :type address_list: list
        :var is_bundle: True if this view renders multiple addresses
        :type is_bundle: bool
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        url_value = self.args[0].upper()

        tax_data = check_export_status(url_value)
        if tax_data.get("processing_tax"):
            context["processing_tax"] = True

        elif tax_data.get("tax_report"):
            context["report_available"] = True
            context["report_downloaded"] = tax_data.get("downloaded", False)

        pnl = check_pnl_state(bundle_and_addresses_from_path(url_value)[0])
        if pnl.get("state") == "processing":
            context["processing_pnl"] = True

        elif pnl.get("state") == "ready" and not pnl.get("seen"):
            context["pnl_ready"] = True

        context["banner"] = weighted_randomized_banner()
        context["url_value"] = url_value

        # **The only reader-derived values this context may carry**, because
        # they are the only ones the cache key accounts for. Everything else
        # about the reader is shared between signed-in readers by the cache
        # entry and must stay out; the swap entry is a separate non-cached
        # partial for exactly that reason.
        context["layout"] = self.layout
        context["compact"] = layout_compact(self.layout)
        context["fiat"] = self.fiat
        context["show_tooltips"] = self.show_tooltips
        context["direct_prices"] = self.direct_prices

        # Not reader-derived: a property of the addresses, identical for
        # everyone looking at them. In the key as well, so the markup and the
        # entry it is stored under always agree.
        context["live_holdings"] = self.live_holdings

        # **The light payload.** Every collection and every item is present;
        # what an NFT record drops is the listings and purchase history only an
        # opened collection shows, which `nfts.js` fetches on expand.
        #
        # The permission is stated here because this layer is the only one that
        # knows it, and `_entitlement_key` has already resolved the profile.
        # The engine sizes admission by it.
        profile = getattr(getattr(self.request, "user", None), "profile", None)
        context["account"] = fetch_and_serialize_account(
            url_value,
            self.addresses,
            light=True,
            permission=getattr(profile, "permission", 0) or 0,
            direct=self.direct_prices,
        )

        # Address list for template URL helpers. We keep the legacy key
        # naming (``address`` vs ``bundle``) so existing URL reverses like
        # ``{% url 'export_bundle' bundle|bundle_hash %}`` continue to resolve
        # without template changes in Phase 1.
        address_list = self.addresses.split(" ")
        is_bundle = len(address_list) > 1
        context["bundle" if is_bundle else "address"] = address_list
        context["is_bundle"] = is_bundle

        # Charts: built from the same serialized payload. The emitted
        # JSON-script shapes match what address.js already consumes.
        (
            context["asachart"],
            context["nftchart"],
            context["colors"],
            context["nft_colors"],
        ) = prepare_base_charts_from_serialized_data(context["account"])

        (
            context["distchart"],
            context["ratiochart"],
            context["nftfloorchart"],
            context["consolidated"],
        ) = prepare_consolidated_charts_from_serialized_data(
            context["account"], context["nft_colors"]
        )

        return context


def _shows_tooltips(user):
    """Return whether `user` sees the address page's tooltips; on unless switched off.

    :param user: request's user, or None
    :type user: :class:`User`
    :return: bool
    """
    if not getattr(user, "is_authenticated", False):
        return True
    profile = getattr(user, "profile", None)
    return profile is None or profile.show_tooltips


def _uses_direct_prices(user):
    """Return whether `user`'s address pages are priced from direct pools only.

    :param user: request's user, or None
    :type user: :class:`User`
    :return: bool
    """
    if not getattr(user, "is_authenticated", False):
        return False
    profile = getattr(user, "profile", None)
    return profile is not None and profile.uses_direct_prices()


def _no_browser_cache(response):
    """Mark `response` private and uncached, after ``cache_page`` stored it.

    :param response: the address page's response
    :type response: :class:`django.http.HttpResponse`
    :return: None
    """

    def patch(rendered):
        patch_cache_control(rendered, private=True, no_cache=True, max_age=0)

    # A TemplateResponse is stored by a post-render callback; run after it.
    if getattr(response, "is_rendered", True):
        patch(response)
    else:
        response.add_post_render_callback(patch)


class AddressView(BaseAddressView):
    """Addresses calls"""


class AddressViewCustom(BaseAddressView):
    """Custom addresses caching calls.

    :var cache_timeout: seconds a rendered page is kept, per layout
    :type cache_timeout: int
    """

    cache_timeout = CACHE_TTL_CUSTOM_ADDRESS


class BaseStaticPageView(TemplateView):
    """Base view for presenting static pages."""

    cache_timeout = CACHE_TTL

    def dispatch(self, request, *args, **kwargs):
        """Render through the cache entry for this request's client, app or browser.

        Cache outside CSRF, as the class decorators had it before the app.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`django.http.HttpResponse`
        """
        cached = cache_page(
            self.cache_timeout, key_prefix=self.cache_key_prefix(request)
        )(csrf_protect(super().dispatch))
        return cached(request, *args, **kwargs)

    def cache_key_prefix(self, request):
        """Return the ``cache_page`` key prefix for `request`.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: str or None
        """
        return app_cache_prefix(request)

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        if bool(self.request.GET.get("dark")):
            context["mode"] = "dark"
        return context


class AboutView(BaseStaticPageView):
    """View for presenting About page."""

    template_name = "about.html"


class AccountDeletionView(BaseStaticPageView):
    """View for presenting the public account deletion page (store listings link it)."""

    template_name = "account_deletion.html"


class DisclaimerView(BaseStaticPageView):
    """View for presenting Disclaimer page."""

    template_name = "disclaimer.html"


class FaqView(BaseStaticPageView):
    """View for presenting FAQ page."""

    template_name = "faq.html"


class FeaturesView(BaseStaticPageView):
    """View for presenting Features page."""

    template_name = "features.html"


class MethodologyView(BaseStaticPageView):
    """View for presenting the profit and loss methodology page."""

    template_name = "methodology.html"


class SubscriptionsView(BaseStaticPageView):
    """View for presenting Subscriptions page."""

    template_name = "subscriptions.html"

    def dispatch(self, request, *args, **kwargs):
        """Answer not-found where purchases are hidden (the store apps)."""
        if purchase_hidden(request):
            raise Http404

        return super().dispatch(request, *args, **kwargs)

    def cache_key_prefix(self, request):
        """Change the key once the holding terms are public, so no copy cached before outlives it.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: str or None
        """
        prefix = super().cache_key_prefix(request)
        if get_permission_provider().holding_terms() is None:
            return prefix

        return f"{prefix or ''}holding"

    def get_context_data(self, **kwargs):
        """Add the terms for permission from holding.

        :return: dict
        """
        context = super().get_context_data(**kwargs)
        context["holding_terms"] = get_permission_provider().holding_terms()
        return context


@method_decorator(csrf_protect, name="dispatch")
class TokenomicsView(TemplateView):
    """View for presenting tokenomics page."""

    template_name = "tokenomics.html"

    def get_context_data(self, *args, **kwargs):
        """Update context with the ASASTATS price per 1 ALGO.

        :var context["price"]: ASA Stats Token amount per ALGO
        :type context["price"]: float
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        # Degrade the way core.context_processors.deployment_capabilities does:
        # an unreachable backend must not take a content page down. Before this
        # guard, tokenomics was the only page on the site that returned a 500
        # when the engine was down -- every other one renders a stub.
        try:
            context["price"] = fetch_price()

        except (BackendError, Exception):  # noqa: BLE001 - never break rendering
            logger.warning("Could not fetch the ASASTATS price", exc_info=True)
            context["price"] = None

        if bool(self.request.GET.get("dark")):
            context["mode"] = "dark"

        context["transparency_reports"] = load_transparency_reports()
        return context


class ASMPrivacyView(BaseStaticPageView):
    """View for presenting ASA Stats Mobile Privacy Policy Page."""

    template_name = "asm-privacy.html"


class TermsView(BaseStaticPageView):
    """View for presenting the Terms of Use page."""

    template_name = "terms.html"


class NftMarketView(BaseStaticPageView):
    """Public NFT market statistics, from the engine's daily file (#44)."""

    template_name = "nft_market.html"
    # the engine rebuilds the file hourly (cron at minute 41)
    cache_timeout = CACHE_TTL_NFT_MARKET

    def get_context_data(self, **kwargs):
        """Add the statistics, or None when the engine has none.

        :return: dict
        """
        context = super().get_context_data(**kwargs)
        try:
            stats = nft_market_stats()
        except BackendError:
            stats = None
        # `market`, not `stats`: Tailwind reads the word as DaisyUI's `.stats`
        context["market"] = stats
        if stats:
            context["generated"] = datetime.fromtimestamp(
                stats.get("generated", 0), UTC
            ).strftime("%Y-%m-%d %H:%M")
            labels = (("24h", "Last 24 hours"), ("7d", "Last 7 days"), ("30d", "Last 30 days"), ("all", "All time"))
            context["windows"] = [
                {"key": key, "label": label, **stats["windows"].get(key, {})}
                for key, label in labels
            ]
            top = max((row["volume"] for row in stats.get("monthly", [])), default=0)
            context["monthly"] = [
                {**row, "share": round(row["volume"] / top * 100, 1) if top else 0}
                for row in stats.get("monthly", [])
            ]
        return context


class DeskDisplayView(BaseStaticPageView):
    """How to build a desk display: portfolio value or free prices (#58)."""

    template_name = "desk_display.html"


# # TAX
def _export_refused(request, addresses):
    """Return the response turning a reader away from the export of `addresses`, or None.

    :param request: Django request object, of a signed-in reader
    :type request: :class:`django.http.HttpRequest`
    :param addresses: public Algorand addresses separated by spaces
    :type addresses: str
    :return: :class:`django.http.HttpResponseRedirect` or None
    """
    if not may_view_bundle(request.user, addresses):
        return _bundle_not_viewable(request)

    if not export_access(request.user.profile, len(addresses.split())):
        return subscriptions_redirect(request)

    return None


@method_decorator(csrf_protect, name="dispatch")
class ExportView(FormView):
    """View for creating ready to import CSV files for account(s)."""

    template_name = "export.html"
    _tax_data = {}

    def dispatch(self, request, *args, **kwargs):
        """Retrieve address(es) from URL value to create report(s) for.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var url_value: address or bundle value found in url
        :type url_value: str
        :var addresses: public Algorand addresses separated by spaces
        :type addresses: str
        :return: object
        """
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        url_value = self.args[0].upper()
        is_bundle = len(url_value) < 51
        addresses = check_bundle_addresses(url_value) if is_bundle else url_value
        if addresses == "":
            return redirect("index")

        refused = _export_refused(request, addresses)
        if refused:
            return refused

        if is_bundle:
            bundle = create_bundle(addresses)
            if bundle != url_value:
                return redirect("export_bundle", bundle)

        self._tax_data = own_export_status(check_export_status(url_value), request.user)
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Cancel a processing export on the processing screen's Cancel, else submit.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`HttpResponseRedirect` or the form's response
        """
        if request.POST.get("cancel") and self._tax_data.get("processing_tax"):
            url_value = self.args[0].upper()
            if not cancel_export(url_value):
                messages.warning(request, TAX_CANCEL_FAILED_MESSAGE)
            return HttpResponseRedirect(self.get_success_url(typ="refresh"))

        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        """Show errors or redirect to success url if user wants refreshed data.

        :param form: object containing all the data needed for rendering
        :type form: :class:ExportForm` or :class:ExportDownloadForm`
        :return: :class:˙HttpResponseRedirect`
        """
        if self.request.POST.get("refresh"):
            reset_export(self.args[0].upper())
            return HttpResponseRedirect(self.get_success_url(typ="refresh"))

        return super().form_invalid(form)

    def form_valid(self, form):
        """Redirect to success url after provided form is validated.

        :param form: object containing all the data needed for rendering
        :type form: :class:ExportForm` or :class:ExportDownloadForm`
        :var typ: unique identifer of the action type
        :type typ: str
        :return: :class:˙HttpResponseRedirect`
        """
        typ = "process"
        if self.request.POST.get("refresh"):
            typ = "refresh"
            reset_export(self.args[0].upper())

        elif self.request.POST.get("download"):
            typ = "download"

        return HttpResponseRedirect(self.get_success_url(typ=typ, **form.cleaned_data))

    def get_context_data(self, *args, **kwargs):
        """Update context with the address from request's GET object.

        :var context: object containing all the data needed for rendering
        :type context: dict
        :var url_value: address or bundle value found in url
        :type url_value: str
        :var analysis_data: collection of data used for analysis purpose
        :type analysis_data: dict
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        url_value = self.args[0].upper()

        if self._tax_data.get("tax_report"):
            context["finished_tax"] = self._tax_data.get("tax_report")

        if self._tax_data.get("processing_tax"):
            context["processing_tax"] = url_value

        context["export_fiat"] = fiat_code_for_user(getattr(self.request, "user", None))
        context["export_options"] = ExportForm.chosen_options(
            self._tax_data.get("options")
        )
        context["processing_note"] = TAX_PROCESSING_NOTE

        if self._tax_data.get("analysis_tax"):
            analysis_data = self._tax_data.get("analysis_tax", {})
            context["analysis_tax"] = {
                key: value for key, value in analysis_data.items() if value
            }

        return prepare_tax_context(context, url_value)

    def get_form(self, *args, **kwargs):
        """Return form instance used to render tax page.

        :var form_class: form class which view uses
        :type form_class: :class:`ExportForm` or :class:`ExportDownloadForm`
        :var url_value: address or bundle value found in url
        :type url_value: str
        :return: object
        """
        form_class = ExportForm
        if self._tax_data.get("tax_report"):
            form_class = ExportDownloadForm

        return super().get_form(*args, form_class=form_class, **kwargs)

    def get_success_url(self, typ, **kwargs):
        """Call adresses processing background task after successful form validation.

        :param typ: unique identifer of the action type
        :type typ: str
        :var url_value: address or bundle value found in url
        :type url_value: str
        :var url_name: Django engine's unique URL name/identifier
        :type url_name: str
        :var addresses: public Algorand addresses separated by spaces
        :type addresses: str
        :return: str
        """
        url_value = self.args[0].upper()
        url_name = "export_bundle" if len(url_value) < 51 else "export_address"

        if typ == "refresh":
            return reverse(url_name, args=[url_value])

        elif typ == "download":
            own_run = self._tax_data.get("own_run")
            return (
                reverse("export_download").rstrip("/")
                + "?report="
                + self._tax_data.get("tax_report")
                + (f"&run={own_run}" if own_run else "")
            )

        addresses = (
            check_bundle_addresses(url_value) if len(url_value) < 51 else url_value
        )
        if addresses == "":
            return redirect("index")

        start_export(url_value, addresses, self.request, **kwargs)

        return reverse(url_name, args=[url_value])


def _own_report(request, url_value):
    """Return the reader's report named by `run` in the URL, None when none is named.

    :param request: Django request object, of a signed-in reader
    :type request: :class:`django.http.HttpRequest`
    :param url_value: address or bundle value the report must be of
    :type url_value: str
    :return: :class:`core.models.ExportReport` or None
    """
    if "run" not in request.GET:
        return None
    try:
        run = uuid.UUID(request.GET["run"])
    except ValueError:
        raise Http404 from None
    return get_object_or_404(
        request.user.profile.exportreport_set, run=run, value=url_value
    )


def export_download(request, **kwargs):
    """Helper view for downloading of compressed CSV files holding export data.

    :param request: Django request object
    :type request: :class:`django.http.HttpRequest`
    :var report: zipped report file name stem
    :type report: str
    :var splitted: report's specifications collection found in file name
    :type splitted: list
    :var url_value: address or bundle value found in file name
    :type url_value: str
    :var content: compressed report's content
    :type content: bytes
    :var response: Django response holding the compressed report
    :type response: :class:`django.http.HttpResponse`
    :return: :class:`django.http.HttpResponse`
    """
    report = request.GET.get("report", "")
    if not report:
        raise Http404

    splitted = report.split("_")
    if len(splitted) != 3:
        return redirect("index")

    url_value = splitted[-1]
    # It becomes part of an engine URL sent with our key; see docs/logbook.md.
    if not re.fullmatch(r"[0-9A-Za-z]{40}|[0-9A-Za-z]{58}", url_value):
        return redirect("index")

    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    addresses = check_bundle_addresses(url_value) if len(url_value) == 40 else url_value
    if addresses == "":
        return redirect("index")

    refused = _export_refused(request, addresses)
    if refused:
        return refused

    own = _own_report(request, url_value)
    try:
        content = (
            download_export_run(url_value, own.run) if own else download_export(url_value)
        )

    except BackendError as exc:
        logger.warning("export download failed for %s: %s", url_value, exc)
        return redirect("index")

    response = HttpResponse(content, content_type="application/zip")
    response["Content-Disposition"] = (
        f'attachment; filename="{re.sub(r"[^A-Za-z0-9_.-]", "", report)}.zip"'
    )
    return response


# # USERS
class BundleNameAddDisplay(DetailView):
    """Display add new bundle name page.

    Django generic CBV DetailView needs template and model to be declared,
    together with get_object method. :class:`BundleNameAddView` is the main
    class for adding bundle name process and it uses this class as
    GET part of the process.
    """

    template_name = "bundlename_add.html"
    model = Profile

    def get_object(self, queryset=None):
        """Returns/sets profile object

        Overriding this method is Django DetailView requirement

        :return: profile instance
        """
        return self.request.user.profile

    def get_context_data(self, **kwargs):
        """Update context with bundle name adding form

        :var context["form"]: form for bundle name add
        :type context["form"]: :class:`ProfileBundleNameForm`
        :return: dict
        """
        context = super().get_context_data(**kwargs)
        context["form"] = ProfileBundleNameForm(for_profile=self.object)
        return context


class BundleNameCreate(CreateView, SingleObjectMixin):
    """Create new bundle name.

    Django generic CBV CreateView and SingleObjectMixin needs template,
    model and form_class to be declared,
    :class:`BundleNameAddView` is the main class in adding bundle name process
    and it uses this class as POST part of the process.
    """

    template_name = "bundlename_add.html"
    model = Profile
    form_class = ProfileBundleNameForm

    def get_form(self, form_class=None):
        """Instantiate and return form for creating new bundle name

        Instance's profile is set from request user's instance.
        form_class attribute is used to instantiate form with profile
        from request user's profile.

        :return: :class:`Form`
        """
        self.object = self.request.user.profile
        return self.form_class(for_profile=self.object, data=self.request.POST)

    def get_success_url(self):
        """Return url to redirect to after successful update.

        Use created bundle name for url lookup.

        :return: str
        """
        return reverse("bundlename_edit", args=[self.object.name])


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class BundleNameAddView(CanAddBundleNameMixin, View):
    """Add new bundle name to profile.

    It uses :class:`BundleNameAddDisplay` as GET proxy and :class:`BundleNameCreate`
    as POST proxy to accomplish complete adding bundle name process through
    a single bundle name.
    """

    def get(self, request, *args, **kwargs):
        """Sets :class:`BundleNameAddDisplay` get method as its own GET

        :return: :class:`BundleNameAddDisplay` as_view method
        """
        view = BundleNameAddDisplay.as_view()
        return view(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Sets :class:`BundleNameCreate` post method as its own POST

        :return: :class:`BundleNameCreate` as_view method
        """
        view = BundleNameCreate.as_view()
        return view(request, *args, **kwargs)


class BundleNameDisplay(DetailView):
    """Display bundle name data.

    Django generic CBV DetailView needs template and model to be declared,
    together with get_object method. :class:`BundleNameEditView` is the main
    class for viewing and updating bundle name data and it uses this class as
    GET part of the process.
    """

    template_name = "bundlename_edit.html"
    model = BundleName

    def get_object(self, queryset=None):
        """Return/set bundle name object.

        Overriding this method is Django DetailView requirement.
        BundleName object is get by unique bundle name id provided by url/args.

        :var bundle_name: unique bundle name
        :type bundle_name: str
        :return: :class:`BundleName`
        """
        bundle_name = self.args[0]
        return self.request.user.profile.bundlename_by_name(bundle_name)

    def get_context_data(self, **kwargs):
        """Update context with bundle name updating form.

        :var context["form"]: form for bundle name update
        :type context["form"]: :class:`ProfileBundleNameForm`
        :return: dict
        """
        context = super().get_context_data(**kwargs)
        data = {
            "name": self.object.name,
            "addresses": self.object.addresses,
            "public": self.object.public,
        }
        context["form"] = ProfileBundleNameForm(
            for_profile=self.request.user.profile, initial=data
        )
        return context


class BundleNameUpdate(UpdateView, SingleObjectMixin):
    """Update bundle name data.

    Django generic CBV UpdateView and SingleObjectMixin needs template,
    model, form_class to be declared, :class:`BundleNameEditView` is the main
    class in updating bundle name data process and it uses this class as the
    POST part of the process.
    """

    template_name = "bundlename_edit.html"
    model = BundleName
    form_class = ProfileBundleNameForm

    def get_form(self, form_class=None):
        """Instantiates and returns form for updating bundle name data.

        Instance's `form_class` attribute is used to instantiate
        form with instance set to bundle name object and profile to
        request user's profile

        :return: instance of bundle name adding form
        """
        return self.form_class(
            instance=self.object,
            for_profile=self.request.user.profile,
            data=self.request.POST,
        )

    def get_object(self, queryset=None):
        """Returns/sets bundle name object

        Overriding this method is Django UpdateView requirement. Object is
        get by name from url arguments.

        :var bundle_name: unique bundle name
        :type bundle_name: str
        :return: bundle name instance
        """
        bundle_name = self.args[0]
        return self.request.user.profile.bundlename_by_name(bundle_name)

    def form_invalid(self, form):
        """Render the errors with the stored bundle, not the rejected input.

        Model form validation already copied the rejected name onto the object,
        and the template reverses URLs from it.

        :param form: the bundle name form that failed validation
        :type form: :class:`ProfileBundleNameForm`
        :return: :class:`django.http.HttpResponse`
        """
        self.object.refresh_from_db()
        return super().form_invalid(form)

    def get_success_url(self):
        """Returns url to redirect to after successful update

        It uses initial args for url lookup

        :return: updating bundle name edit page url
        """
        return reverse("bundlename_edit", args=[self.object.name])


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class BundleNameEditView(View):
    """Display and update bundle name data

    It uses :class:`BundleNameDisplay` as GET proxy and :class:`BundleNameUpdate`
    as POST proxy to accomplish updating bundle name process through a
    single bundle name.
    """

    def get(self, request, *args, **kwargs):
        """Sets :class:`BundleNameDisplay` get method as its own GET

        :return: :class:`BundleNameDisplay` as_view method
        """
        view = BundleNameDisplay.as_view()
        return view(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Sets :class:`BundleNameUpdate` post method as its own POST

        :return: :class:`BundleNameUpdate` as_view method
        """
        view = BundleNameUpdate.as_view()
        return view(request, *args, **kwargs)


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class BundleNameDeleteView(SuccessMessageMixin, DeleteView):
    """Delete bundle name from database.

    Django generic CBV DeleteView needs template, model and success_url to be declared.
    together with get_object method.
    """

    template_name = "bundlename_delete.html"
    model = BundleName
    success_url = reverse_lazy("home")
    success_message = BUNDLE_NAME_DELETED_MESSAGE

    def get_object(self, queryset=None):
        """Return/set bundle name object.

        Overriding this method is Django DetailView requirement.
        Bundle name object is get by unique bundle name provided by url/args.

        :var name: unique bundle name
        :type name: str
        :return: :class:`BundleName`
        """
        bundle_name = self.args[0]
        return self.request.user.profile.bundlename_by_name(bundle_name)


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class HomePageView(DetailView):
    """Main view for user/profile home page

    Django generic CBV DetailView needs template and model to be declared,
    together with get_object method
    """

    template_name = "home.html"
    model = Profile

    def get_object(self):
        """Returns/sets profile object

        Overriding this method is Django DetailView requirement

        :return: profile instance
        """
        return self.request.user.profile


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class BundleNameView(CanUseBundleNamesMixin, RedirectView):
    """Class for redirecting to bundle page."""

    permanent = False
    pattern_name = "address"

    def dispatch(self, request, *args, **kwargs):
        """Central method responsible for defining redirect based on URL argument.

        :var entry: address or addresses separated by space
        :type entry: str
        """
        entry = None
        try:
            entry = self.request.user.profile.bundlename_by_name(args[0]).addresses
            if " " in entry:
                entry = create_bundle(entry)
                self.pattern_name = "bundle"

        except Http404:
            pass

        return super().dispatch(request, entry, *args, **kwargs)

    def get_redirect_url(self, *args, **kwargs):
        """Return URL for address/bundle page for bundle name."""
        if args[0] is None:
            messages.error(self.request, BUNDLE_NAME_NOT_FOUND_ERROR)
            return reverse("home")

        return super().get_redirect_url(args[0], **kwargs)


# # PROFILE
@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileApiView(CanAccessApiMixin, TemplateView):
    """View user's API access related data."""

    template_name = "profile_api.html"

    def get_context_data(self, *args, **kwargs):
        """Update context with the address from request's GET object.

        :var context: object containing all the data needed for rendering
        :type context: dict
        :var refresh: URL query refresh value
        :type refresh: str
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        refresh = self.request.GET.get("refresh", "")
        if refresh == "yes":
            refresh_token = RefreshToken.for_user(self.request.user)
            context["refresh"] = str(refresh_token)
            context["access"] = str(refresh_token.access_token)
        profile = self.request.user.profile
        context["server_keys"] = list(ApiKey.objects.filter(profile=profile))
        context["server_keys_limit"] = profile.server_keys_limit()
        context["server_key_name_len"] = SERVER_KEY_NAME_LEN
        return context

    def post(self, request, *args, **kwargs):
        """Create a server key and show its secret this once (#60).

        :param request: HTTP request object
        :type request: :class:`django.http.HttpRequest`
        :return: :class:`django.http.HttpResponse`
        """
        profile = request.user.profile
        name = request.POST.get("name", "").replace("\x00", "").strip()[:SERVER_KEY_NAME_LEN]
        limit = profile.server_keys_limit()
        if not limit:
            messages.error(request, SERVER_KEY_TIER_ERROR)
            return redirect("profile_api")
        if ApiKey.objects.filter(profile=profile).count() >= limit:
            messages.error(request, SERVER_KEY_COUNT_ERROR % {"limit": limit})
            return redirect("profile_api")
        if not name:
            messages.error(request, SERVER_KEY_NAME_ERROR)
            return redirect("profile_api")

        key, secret = ApiKey.issue(profile, name)
        context = self.get_context_data(**kwargs)
        context["new_key"] = key
        context["new_secret"] = secret
        response = self.render_to_response(context)
        patch_cache_control(response, no_store=True)
        return response


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileApiKeyRevokeView(View):
    """Revoke one of the reader's server keys (POST only)."""

    http_method_names = ["post"]

    def post(self, request, pk):
        """Delete the reader's key `pk` and return to the API page.

        :param request: HTTP request object
        :type request: :class:`django.http.HttpRequest`
        :param pk: the key's id
        :type pk: int
        :return: :class:`django.http.HttpResponseRedirect`
        """
        deleted, _ = ApiKey.objects.filter(
            pk=pk, profile=request.user.profile
        ).delete()
        if deleted:
            messages.success(request, SERVER_KEY_REVOKED_MESSAGE)
        else:
            messages.error(request, SERVER_KEY_NOT_FOUND_ERROR)
        return redirect("profile_api")


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileAppearanceView(CanAccessAppearanceMixin, TemplateView):
    """Appearance page: choose a theme, with a preview of each.

    Asastatser and up. Appearance is stored client-side, in localStorage, so
    it is a per-browser preference rather than account data -- but the *range*
    of the choice is what the subscription buys: below Intro the header offers
    the two brand themes, Intro adds the twelve in `settings.DEFAULT_THEMES`,
    and this page is where the remaining forty-five live. Reaching it is the
    permission, which is why the gate is on the view and not on the controls
    inside it.

    The view carries no state of its own. Everything it renders comes from
    settings through the context processors, and the selection is applied and
    remembered by static/js/theme.js, which is the same code the header
    dropdown uses. Nothing about the choice reaches the server.

    :var template_name: name of the template to render
    :type template_name: str
    """

    template_name = "profile_appearance.html"

    def get_context_data(self, *args, **kwargs):
        """Add the typeface catalogue and whether this reader may use it.

        Both are page-scoped rather than published by a context processor: no
        other page offers typefaces, and the gate follows the same shape as
        ``ProfileSettingsView``'s explorer preference -- a method on Profile,
        surfaced here, rendered as a disabled control below the tier.

        The tier itself is not passed through: like the explorer preference,
        the gate reads SUBSCRIPTION_TIER_PERMISSIONS directly and the template
        names the tier in the sentence that explains it.

        :var context["typefaces"]: pairing name -> {display, sans, mono}
        :type context["typefaces"]: dict
        :var context["can_access_typeface"]: may this reader override it
        :type context["can_access_typeface"]: bool
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        context["typefaces"] = load_typefaces()
        context["can_access_typeface"] = (
            self.request.user.profile.can_access_typeface_setting()
        )
        return context


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileSettingsView(View):
    """User settings page: smart-router, explorer and address-layout choices.

    Router options are discovered (manifests with ``category = "swap"``),
    explorer options come from the explorer registry and layout options from the
    layout registry, so new entries appear automatically. The router section
    records a preference only; the explorer and layout sections are additionally
    gated on the Intro subscription tier -- below it the template renders the
    control disabled and a click routes to subscriptions, and a forged POST is
    redirected there too.

    The layout section carries a second, finer gate the other two do not need:
    which layouts the select holds depends on the tier as well, and that lives
    in the form's choices rather than here. See :class:`ProfileLayoutForm`.

    :var template_name: name of the template to render
    :type template_name: str
    """

    template_name = "profile_settings.html"

    def _context(self, request):
        """Return the base context with each preference form bound to profile.

        :param request: current request
        :type request: :class:`HttpRequest`
        :return: dict
        """
        profile = request.user.profile
        return {
            "form": ProfileRouterForm(instance=profile),
            "explorer_form": ProfileExplorerForm(instance=profile),
            "layout_form": ProfileLayoutForm(instance=profile),
            "liverefresh_form": ProfileLiveRefreshForm(instance=profile),
            "fiat_form": ProfileFiatForm(instance=profile),
            "tooltips_form": ProfileTooltipsForm(instance=profile),
            "directprices_form": ProfileDirectPricesForm(instance=profile),
            "can_access_directprices": profile.can_access_direct_prices(),
            "can_access_liverefresh": profile.can_access_live_refresh(),
            # The refilling bucket's terms, or None where there is no limit.
            # The settings page turns it into the upgrade prompt; see
            # `liverefresh/allowance.py`.
            "liverefresh_terms": liverefresh_terms(profile.permission),
            "can_access_explorer": profile.can_access_explorer_setting(),
            "can_access_layout": profile.can_access_layout_setting(),
            # **The one preference here that is not saved to the account**,
            # because the address page it governs is served from a cache shared
            # between readers. It lives in `localStorage`.
            "can_access_fold": profile.can_access_fold_setting(),
            # Built here rather than in the template so the defaults come from
            # the same settings the address page folds on. Two places naming
            # 20 and 10 is how they come to disagree.
            "fold_groups": (
                {
                    "key": "assets",
                    "label": "Assets",
                    "default": settings.ADDRESS_INITIAL_ASSETS,
                },
                {
                    "key": "collections",
                    "label": "NFT collections",
                    "default": settings.ADDRESS_INITIAL_COLLECTIONS,
                },
            ),
        }

    def get(self, request, *args, **kwargs):
        """Render the preference forms bound to the current profile.

        :return: :class:`HttpResponse`
        """
        return render(request, self.template_name, self._context(request))

    def post(self, request, *args, **kwargs):
        """Persist the submitted section and redirect back (post/redirect/get).

        The ``section`` field selects which form is processed. The explorer and
        layout sections require Intro permission; an unentitled submission is
        sent to the subscriptions page rather than saved. A layout *above* the
        reader's tier is a different failure -- the reader may use this section,
        just not that option -- so it is left to fail validation and comes back
        as a form error rather than a redirect.

        :return: :class:`HttpResponse`
        """
        profile = request.user.profile
        section = request.POST.get("section", "router")

        if section == "layout":
            if not profile.can_access_layout_setting():
                return subscriptions_redirect(request, "profile_settings")
            form = ProfileLayoutForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(request, gettext("Layout preference saved."), extra_tags="layout")
                return redirect("profile_settings")
            context = self._context(request)
            context["layout_form"] = form
            return render(request, self.template_name, context)

        if section == "liverefresh":
            if not profile.can_access_live_refresh():
                return subscriptions_redirect(request, "profile_settings")
            form = ProfileLiveRefreshForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(
                    request,
                    gettext("Real-time refresh preference saved."),
                    extra_tags="liverefresh",
                )
                return redirect("profile_settings")
            context = self._context(request)
            context["liverefresh_form"] = form
            return render(request, self.template_name, context)

        if section == "tooltips":
            form = ProfileTooltipsForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(
                    request, gettext("Tooltip preference saved."), extra_tags="tooltips"
                )
                return redirect("profile_settings")
            context = self._context(request)
            context["tooltips_form"] = form
            return render(request, self.template_name, context)

        if section == "directprices":
            if not profile.can_access_direct_prices():
                return subscriptions_redirect(request, "profile_settings")
            form = ProfileDirectPricesForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(
                    request,
                    gettext("Price source preference saved."),
                    extra_tags="directprices",
                )
                return redirect("profile_settings")
            context = self._context(request)
            context["directprices_form"] = form
            return render(request, self.template_name, context)

        if section == "fiat":
            form = ProfileFiatForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(
                    request, gettext("Currency preference saved."), extra_tags="fiat"
                )
                return redirect("profile_settings")
            context = self._context(request)
            context["fiat_form"] = form
            return render(request, self.template_name, context)

        if section == "explorer":
            if not profile.can_access_explorer_setting():
                return subscriptions_redirect(request, "profile_settings")
            form = ProfileExplorerForm(data=request.POST, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(
                    request, gettext("Explorer preference saved."), extra_tags="explorer"
                )
                return redirect("profile_settings")
            context = self._context(request)
            context["explorer_form"] = form
            return render(request, self.template_name, context)

        form = ProfileRouterForm(data=request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(
                request, gettext("Smart router preference saved."), extra_tags="router"
            )
            return redirect("profile_settings")
        context = self._context(request)
        context["form"] = form
        return render(request, self.template_name, context)


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileAuthorizeView(CanAccessAuthorizeMixin, TemplateView):
    """View for authorization of provided profile address.

    :var template_name: name of the template to render
    :type template_name: str
    """

    template_name = "profile_authorize.html"

    def get_context_data(self, *args, **kwargs):
        """Add the supported wallet list for the connect-a-wallet cards.

        :var context: template context populated by the parent implementation
        :type context: dict
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        context["wallets"] = supported_wallets(self.request)
        context["wallet_test_mode"] = settings.WALLET_TEST_MODE
        return context


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileAuthorizeCheckView(CanAccessAuthorizeMixin, RedirectView):
    """View for checking authorization transaction of provided profile address."""

    permanent = False
    pattern_name = "profile"

    def get_redirect_url(self, *args, **kwargs):
        """Check the authorization transaction and redirect by its outcome.

        Runs after the mixin's test, so the profile has an address here.

        :var transaction_id: found authorization transaction ID
        :type transaction_id: str
        """
        try:
            transaction_id = check_authorization_transaction(self.request.user.profile)
        except ALGOD_EXCEPTIONS as error:
            logger.error("Authorization check failed: %s", error)
            transaction_id = ""
        if transaction_id:
            self.request.user.profile.update_authorized(transaction_id)
            messages.info(self.request, AUTHORIZATION_TRANSACTION_CONFIRMED_MESSAGE)
        else:
            self.pattern_name = "profile_authorize"
            messages.error(self.request, AUTHORIZATION_TRANSACTION_ERROR_MESSAGE)
        return super().get_redirect_url(*args, **kwargs)


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfilePermissionFetchView(RedirectView):
    """View for votes and permission values fetch for profile."""

    permanent = False
    pattern_name = "profile"

    def dispatch(self, request, *args, **kwargs):
        """Central method responsible for calling the permission fetching routine."""
        self.request.user.profile.check_votes_and_permission()
        return super().dispatch(request, *args, **kwargs)


class ProfileDisplay(DetailView):
    """Displays user's profile page

    Django generic CBV DetailView needs template and model to be declared.

    :class:`ProfileEditView` is the main class for viewing and updating
    user/prodfile data and it uses this class as GET part of the process.
    """

    template_name = "profile.html"
    model = User

    def get(self, request, *args, **kwargs):
        """Handles GET requests and instantiates blank versions of the form

        and its inline formset. User editing form is get by class' get_form
        method and profile editing formset is instantiated here.
        """
        self.object = None
        form = self.get_form()
        profile_form = ProfileFormSet(instance=self.request.user)
        return self.render_to_response(
            self.get_context_data(form=form, profile_form=profile_form)
        )

    def get_context_data(self, *args, **kwargs):
        """Update context with profile's subscription tier values.

        :var context["header"]: header text to render
        :type context["header"]: str
        :var context["subscriptions"]: collection of tier links and expiration messages
        :type context["subscriptions"]: dict
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        if self.request.user.profile.authorized:
            provider = get_permission_provider()
            subscriptions = provider.subscriptions(
                self.request.user.profile.algorand_address
            )
            if subscriptions:
                context["subscriptions"] = subscriptions
            context["holding_status"] = provider.holding_status(
                self.request.user.profile
            )
        return context

    def get_form(self, form_class=None):
        """Instantiates and returns form for updating profile data

        :class:`UpdateUserForm` is used to instantiate form with instance set
        to user object and form's data from the same object

        :return: instance of profile editing form
        """
        self.object = self.request.user
        data = {
            "first_name": self.object.first_name,
            "last_name": self.object.last_name,
            "email": self.object.email,
        }
        return UpdateUserForm(instance=self.object, data=data)


class ProfileUpdate(UpdateView, SingleObjectMixin):
    """Updates user/profile`data

    Django generic CBV UpdateView and SingleObjectMixin needs template,
    model and form_class to be declared, :class:`ProfileEditView` is the main
    class in updating profile data process and it uses this class as the
    POST part of the process.
    """

    template_name = "profile.html"
    model = User
    form_class = UpdateUserForm
    success_url = reverse_lazy("profile")

    def get_object(self, queryset=None):
        """Returns/sets user object

        Overriding this method is Django DetailView requirement

        :return: user instance
        """
        return self.request.user

    def get_form(self, *args, **kwargs):
        """Instantiates and returns form for editing user/profile data

        Instance's user object is the request user's instance and it's used
        by form_class to instantiate form.

        :return: instance of user/profile editing form
        """
        self.object = self.request.user
        return self.form_class(instance=self.object, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """
        Handles POST requests, instantiating a form instance and its inline
        formset with the passed POST variables and then checking them for
        validity.
        """
        self.object = None
        form = self.get_form(request.POST)
        profile_form = ProfileFormSet(instance=self.request.user, data=request.POST)
        if form.is_valid() and profile_form.is_valid():
            return self.form_valid(form, profile_form)
        return self.form_invalid(form, profile_form)

    def form_valid(self, form, profile_form):
        """
        Called if all forms are valid. Updates a User instance along with
        associated Profile and then redirects to a success page.
        """
        self.object = form.save()
        profile_form.save()
        return HttpResponseRedirect(self.get_success_url())

    def form_invalid(self, form, profile_form):
        """
        Called if a form is invalid. Re-renders the context data with the
        data-filled forms and errors.
        """
        return self.render_to_response(
            self.get_context_data(form=form, profile_form=profile_form)
        )


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileEditView(View):
    """Update and displays profile data"""

    def get(self, request, *args, **kwargs):
        """Sets :class:`ProfileDisplay` get method as its own GET

        :return: :class:`ProfileDisplay` as_view method
        """
        view = ProfileDisplay.as_view()
        return view(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Sets :class:`ProfileUpdate` post method as its own POST

        :return: :class:`ProfileUpdate` as_view method
        """
        view = ProfileUpdate.as_view()
        return view(request, *args, **kwargs)


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ProfileAccountView(TemplateView):
    """View for presenting profile account page."""

    template_name = "profile_account.html"


@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class DeactivateProfileView(FormView):
    """Deactivates current user.

    Current user is logged out and deacrtivated after the form is
    submitted and successful captcha is entered. User is redirected
    to django-allauth inactive account page afterward.
    """

    template_name = "deactivate_profile.html"
    form_class = DeactivateProfileForm
    success_url = "/accounts/inactive/"

    def form_valid(self, form):
        """
        If user has correctly entered captcha value then form's
        deactivate_profile method is called with current
        request object as argument.
        """
        form.deactivate_profile(self.request)
        return super().form_valid(form)


def preferred_linked_address(user, linked):
    """Return which of `linked` an action should open on.

    **The profile's primary when it is one of them**: the address the reader
    authorised, the one their subscription hangs off, and the one most likely
    to be connected in the wallet right now.

    Falls back to the sorted first only so the choice is *stable*. An entry
    that opened on a different account between two page loads would be worse
    than one that opens on a predictable wrong guess.

    :param user: the requesting user
    :type user: django.contrib.auth.models.User
    :param linked: the page's addresses that belong to this user
    :type linked: collections.abc.Iterable[str]
    :var primary: the profile's privilege-bearing address
    :type primary: str
    :return: str
    """
    ordered = sorted(linked)
    primary = (getattr(getattr(user, "profile", None), "address", "") or "").upper()
    # Matched case-insensitively, returned as the page spelled it, so the
    # template gets a value the gate will recognise again.
    for one in ordered:
        if one.upper() == primary:
            return one

    return ordered[0]


class NftCollectionItemsView(TemplateView):
    """One NFT collection's items, in full, for a reader who opened it.

    **The other half of the light payload.** An address page's NFT records drop
    their listings and purchase history; this restores them for the one
    collection a reader expanded. The engine slices it out of the full payload,
    so these are the same records the shared endpoint sends.

    Rendered here rather than returned as JSON, because the item markup carries
    real logic - a floor line with three outcomes, a purchase history that
    hides when the best price is the last one - and rebuilding that in the
    browser would be a second definition of an NFT.

    Not per-reader, so it may be cached like the page. Everything it renders
    comes from the account payload, which is the same for everyone.

    :var template_name: relative path to the partial template
    :type template_name: str
    """

    template_name = "_nft_collection_items.html"

    def get_context_data(self, *args, **kwargs):
        """Fetch one collection and hand it to the layout's item template.

        :var url_value: address or bundle value from the URL
        :type url_value: str
        :var name: the collection asked for, as the payload names it
        :type name: str
        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        url_value = self.args[0].upper()
        check_forbidden_addresses(url_value)
        addresses = (
            url_value if len(url_value) > 50 else check_bundle_addresses(url_value)
        )
        if not may_view_bundle(getattr(self.request, "user", None), addresses):
            raise Http404

        # `None` and `""` are different questions: the NFTs belonging to no
        # collection are a collection the page renders like any other, and the
        # engine distinguishes them too.
        name = self.request.GET.get("name")
        if name is None:
            raise Http404("no collection named")

        # The item template is decided here rather than branched on in the
        # partial: the two designs' items are different documents, not variants,
        # and a flat loop is the only shape the nesting check can verify.
        context["item_template"] = NFT_ITEM_TEMPLATES[
            layout_for_user(getattr(self.request, "user", None))
        ]
        try:
            context["coll"] = fetch_collection_items(url_value, name, addresses)
        except BackendError as error:
            # A reader who opened a collection and got nothing should see that
            # rather than an empty box that looks like an empty collection.
            logger.warning(
                "collection items unavailable for %s/%s: %s", url_value, name, error
            )
            context["coll"] = None
        return context


def nft_search_index(collections):
    """Return each collection's item names, units, titles and ids as one string.

    Keyed by the collection card's id, ``f`` + the slug the templates build.

    :param collections: the payload's ``nftcollections``
    :type collections: list
    :return: dict
    """
    index = {}
    for coll in collections:
        words = []
        for row in coll.get("nfts") or ():
            nft = row.get("nft") or {}
            words.extend(
                str(nft.get(key))
                for key in ("name", "unit", "title", "id")
                if nft.get(key) not in (None, "")
            )
        index[f"f{slugify(coll.get('name'))}"] = " ".join(words).lower()
    return index


class NftSearchIndexView(View):
    """Every collection's item text, for a toolbar search past the item fold.

    Asked for only by the dynamic page's "all collections" button, which renders
    when items are left to the fetch-on-open (``defer_items``). Same checks and
    same light payload as the page, which the engine has just cached.
    """

    def get(self, request, *args, **kwargs):
        """Return the index as JSON, or an empty one when the engine is down.

        :param request: Django request object
        :type request: :class:`django.http.HttpRequest`
        :var url_value: address or bundle value from the URL
        :type url_value: str
        :return: :class:`django.http.JsonResponse`
        """
        url_value = args[0].upper()
        check_forbidden_addresses(url_value)
        addresses = (
            url_value if len(url_value) > 50 else check_bundle_addresses(url_value)
        )
        user = getattr(request, "user", None)
        if not may_view_bundle(user, addresses):
            raise Http404

        profile = getattr(user, "profile", None)
        try:
            account = fetch_and_serialize_account(
                url_value,
                addresses,
                light=True,
                permission=getattr(profile, "permission", 0) or 0,
            )
        except BackendError as error:
            logger.warning("NFT search index unavailable for %s: %s", url_value, error)
            return JsonResponse({}, status=503)
        return JsonResponse(nft_search_index(account.get("nftcollections") or []))


def _can_poll_liverefresh(user, addresses):
    """Return whether `user` would actually be allowed to poll `addresses`.

    **The marker's gate has to be the poll's gate.** Rendering the marker makes
    `address.js` stand down its sixty-second reload, so a marker the poll then
    refuses leaves the page with no refresh at all. See docs/logbook.md.

    Imported inside the function for `_alerts_allowance`'s reason; a skew costs
    the reader real-time refresh and leaves the reload in place, which is the
    safe direction to fail.

    :param user: the authenticated reader
    :param addresses: the page's addresses
    :type addresses: list
    :return: Boolean
    """
    try:
        from widgets.inhouse.liverefresh.allowance import requires_linked_address
    except ImportError as error:  # noqa: BLE001 - see `_alerts_allowance`
        logger.warning("real-time refresh unavailable: %s", error)
        return False

    profile = getattr(user, "profile", None)
    if not requires_linked_address(getattr(profile, "permission", 0) or 0):
        return True
    return all(is_linked_to_user(user, address) for address in addresses)


def _alerts_allowance(user):
    """Return (allowed, kept) alert rules for `user`, or (0, 0).

    **Imported inside the function, and that is not style.** The alerts widget
    lives in the *widgets* repo, which is synced separately from this one, so
    "the frontend is newer than the widgets" is an ordinary state of the world
    for minutes at a time. A module-level import here would make `core.views`
    unimportable during that window, which 500s every page on the site rather
    than hiding one control - which is exactly what happened on 2026-09-20 and
    what `api/live.py:_warm_set` was written to stop happening again.

    A skew therefore costs the reader the alerts control and nothing else.

    :param user: the authenticated reader
    :return: two-tuple of (rules allowed, rules kept)
    :rtype: tuple
    """
    try:
        from widgets.inhouse.alerts.models import AlertRule
        from widgets.inhouse.alerts.tiers import rules_allowed
    except ImportError as error:  # noqa: BLE001 - see above
        logger.warning("alerts control unavailable: %s", error)
        return 0, 0

    profile = getattr(user, "profile", None)
    allowed = rules_allowed(getattr(profile, "permission", 0))
    if not allowed:
        # A tier that keeps none is shown an upgrade link rather than a count,
        # so the query is skipped. No authenticated tier keeps none since
        # 2026-09-27; the branch is what a future one would land on.
        return 0, 0
    return allowed, AlertRule.objects.filter(user=user, active=True).count()


@method_decorator(never_cache, name="dispatch")
class SwapEntryView(TemplateView):
    """Non-cached htmx partial rendering the per-user entries for an address page.

    **`never_cache` because a browser will cache this heuristically.** Django
    sends no cache headers of its own, and this partial is the one per-reader
    thing on a page whose own entry is shared - so a stale copy is a reader
    looking at somebody else's answer to "which of these addresses are yours?".
    Content-hashed static names do not help: the hash protects the asset, and
    what goes stale is the HTML naming it.

    It carries the dust sweep as well as the swap, because both are actions on
    an address the reader has proved they own and a second partial would ask
    the same question twice.

    The two are gated *independently*. A sweep needs a linked address and
    nothing else; a swap also needs a router that resolves, and `swap_url` is
    "" when it does not - so hanging the sweep off `swap_url` would hide it
    exactly when the close-out half is still usable.

    :var template_name: relative path to the partial template
    :type template_name: str
    """

    template_name = "_swap_entry.html"

    def get_context_data(self, *args, **kwargs):
        """Resolve the preferred-router swap URL + client cfg for a linked viewer.

        :return: dict
        """
        context = super().get_context_data(*args, **kwargs)
        context["swap_url"] = ""
        context["dustsweep_address"] = ""
        context["dustsweep_addresses"] = []
        context["liverefresh_url"] = ""
        # The live log's figures are in it; this partial is never cached.
        context["fiat"] = fiat_for_user(self.request.user)
        user = self.request.user
        # My NFT groups (#30) works for everyone; signed-in readers can also save.
        context["nftgroups_page"] = (
            "" if widget_hidden(self.request, "nftgroups") else self.args[0].upper()
        )
        if not user.is_authenticated:
            return context
        value = self.args[0].upper()
        addresses = [value] if len(value) > 50 else check_bundle_addresses(value).split()
        # **Per-reader, so it belongs in this partial and nowhere else.** The
        # address page is cached and the cache is shared - `Vary: Cookie` is on
        # the response but does not key the entry - so a flag about *this*
        # reader rendered into it is served to the next one.
        #
        # Both halves are required: the tier has to allow it and the reader has
        # to have asked for it. Either missing leaves the free 60-second reload.
        profile = getattr(user, "profile", None)
        # **Three halves, not two.** The tier has to allow it, the reader has to
        # have asked for it, and the poll has to be one this reader would not be
        # refused - because rendering the marker stands the reload down. See
        # docs/logbook.md.
        if (
            profile is not None
            and profile.live_refresh
            # its pushes are routed prices; the reload re-renders direct ones
            and not profile.uses_direct_prices()
            and profile.can_access_live_refresh(len(addresses))
            and _can_poll_liverefresh(user, addresses)
            and not widget_hidden(self.request, "liverefresh")
        ):
            context["liverefresh_url"] = reverse("liverefresh", args=[value])
            context["liverefresh_interval"] = LIVEREFRESH_POLL_SECONDS
            context["liverefresh_grace"] = LIVEREFRESH_HIDDEN_GRACE_SECONDS
            # Restores the log across a reload; see `recent_log_events`.
            context["livelog_events"], context["livelog_seq"] = recent_log_events(value)
        # Alerts are about watching rather than signing, so unlike the swap
        # and the sweep they are not gated on a linked address. The tier bands
        # how many rules may be kept rather than whether the control appears:
        # below it the control is a link to subscriptions, never a dead button.
        alerts_allowed, alerts_kept = _alerts_allowance(user)
        context["alerts_entitled"] = alerts_allowed > 0
        context["alerts_kept"] = alerts_kept
        context["alerts_left"] = max(0, alerts_allowed - alerts_kept)
        context["alerts_bundle"] = value

        linked = linked_addresses_for_user(user, addresses)
        if linked and not widget_hidden(self.request, "dustsweep"):
            # **Both actions are signed by one holder's key**, so what matters
            # is which of the page's addresses this reader controls; the rest
            # of a bundle belongs to some other key.
            #
            # Every linked address is offered rather than one being chosen,
            # because the wallet is connected to one account and an entry that
            # picked a different one produces a group it cannot sign.
            context["dustsweep_addresses"] = sorted(linked)
            context["dustsweep_address"] = preferred_linked_address(user, linked)
            context["dustsweep_plan_url"] = reverse("dustsweep_plan")
        router = user.profile.preferred_router_or_default() if linked else ""
        # The modal (swapcore) and the reader's router are both widgets.
        if linked and not (
            widget_hidden(self.request, "swapcore") or widget_hidden(self.request, router)
        ):
            cfg = swap_client_cfg(router)
            context["swap_url"] = swap_entry_url(router, value)
            context["swap_router"] = router
            context["swap_network"] = cfg["network"]
            context["swap_router_name"] = dict(swap_routers()).get(router, router)
            context["swap_referrer"] = cfg["referrer"]
            context["swap_fee_bps"] = cfg["fee_bps"]
            context["swap_api_key"] = cfg["api_key"]
            context["swap_holdings_tmpl"] = swap_holdings_tmpl(router)
            # The ASA Stats router quotes in our engine rather than in the
            # browser, so the modal has to know where to post. Absent for every
            # other router.
            context.update(swap_endpoint_urls(router))
            # **The candidates and a fallback among them**, because linkage is
            # a server fact and connection is a browser one. The marker carries
            # every address on this page the reader owns plus the best guess
            # for when the wallet is on none of them, and `swap.js` prefers the
            # connected account.
            context["swap_addresses"] = sorted(linked)
            context["swap_address"] = context["dustsweep_address"]
            # "" for a router that ships no SDK, which the template skips
            # rather than naming a static file that does not exist.
            context["swap_sdk_static"] = swap_sdk_static(router)
        return context


class SwapSourceRedirectView(View):
    """Non-cached: resolve a Swap click for one asset off the cached accordion.

    The address-page accordion is ``cache_page``'d, so its per-asset Swap links
    are user-agnostic and point here. This resolves the per-user linkage gate off
    the cache and:

    * anonymous -> login (with ``next`` back here),
    * linked    -> back to the address page with ``?swap_open=<asset_id>`` so the
      client opens the swap modal (the marker gate then decides enabled vs the
      "not available" state, exactly as for an authenticated inline click),
    * unlinked  -> back to the address page with ``?swap_error=unlinked`` (toast).
    """

    def get(self, request, value, asset_id):
        """Route a Swap click to login, the swap modal, or the unlinked toast.

        :return: HttpResponseRedirect
        """
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        address = value.upper()
        addresses = (
            [address] if len(address) > 50 else check_bundle_addresses(address).split()
        )

        # Calculate referer and separator once upfront to keep it DRY
        referer = safe_referer(request)
        separator = "&" if referer and "?" in referer else "?"

        if not linked_addresses_for_user(request.user, addresses):
            # Not their address: bounce back with a flag the client toasts.
            if referer:
                return redirect(f"{referer}{separator}swap_error=unlinked")
            raise Http404

        # Linked: return to the address page and let the client open the swap
        # modal for this asset (same path as an authenticated inline Swap click).
        if referer:
            return redirect(f"{referer}{separator}swap_open={asset_id}")

        # No safe referer (e.g. a direct hit on this URL): fall back to the
        # standalone router swap page with the asset preselected.
        base = swap_entry_url(request.user.profile.preferred_router_or_default(), address)
        if not base:
            raise Http404

        return redirect(f"{base}?from={asset_id}")
