"""Module containing website's ORM models."""

import hashlib
import logging
import secrets
from collections import Counter

from algosdk.constants import ADDRESS_LEN
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import pgettext_lazy

from core.permission_provider import get_permission_provider
from utils.constants.users import (
    DUPLICATE_BUNDLE_ERROR,
    DUPLICATE_BUNDLE_NAME_ERROR,
    DUPLICATE_PUBLIC_BUNDLE_NAME_ERROR,
    PUBLIC_BUNDLE_ADDRESSES_NOT_ALLOWED_HELP_TEXT,
    SERVER_KEY_NAME_LEN,
    SERVER_KEY_PREFIX,
    SERVER_KEY_SHOWN,
    SERVER_KEYS_PER_TIER,
    SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT,
    SUBSCRIPTION_TIER_PERMISSIONS,
    SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT,
    SYSTEM_RESERVED_URL_PATH_ERROR,
    TOP_HOLDERS_RUNS_PER_TIER,
    WATCHLIST_SIZE_PER_TIER,
    WEBSOCKET_CONNECTIONS_PER_TIER,
)
from utils.constants.tax import TAX_REPORTS_KEPT
from utils.explorers import normalized_explorer
from utils.helpers import bundle_from_addresses, create_bundle
from utils.layouts import layout_choices, locked_layouts, normalized_layout
from utils.userhelpers import (
    is_system_reserved_url_path,
    slugified_bundle_name,
    truncated_timestamp_and_address,
    unique_hash_from_number,
)
from widgethost.access import can_access_widget

logger = logging.getLogger(__name__)


class Profile(models.Model):
    """App's connection to main django user model."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True)
    address = models.CharField(max_length=ADDRESS_LEN, blank=True)
    authorized = models.CharField(max_length=64, blank=True)
    auth_method = models.CharField(
        max_length=20,
        blank=True,
        choices=[
            ("escrow", "Escrow note"),
            ("algorand_wallet", "Algorand wallet"),
            ("evm_xchain", "EVM / xChain"),
        ],
    )
    authorized_at = models.DateTimeField(null=True, blank=True)
    votes = models.BigIntegerField(default=0, blank=True)
    permission = models.BigIntegerField(default=0, blank=True)
    #: The part of `permission` that holding gives; 0 when it adds nothing.
    earned_permission = models.BigIntegerField(default=0, blank=True)
    currency = models.CharField(max_length=5, blank=True, default="ALGO")
    #: Fiat the site shows instead of USD; one of `settings.FIAT_CURRENCIES`.
    fiat = models.CharField(max_length=3, default="USD")
    preferred_router = models.CharField(max_length=32, blank=True, default="")
    preferred_explorer = models.CharField(max_length=32, blank=True, default="")
    preferred_layout = models.CharField(max_length=32, blank=True, default="")
    #: Whether the address page refreshes on every block rather than reloading.
    #:
    #: Opt-in, and off by default even for a reader entitled to it: a page that
    #: updates itself is not what everyone wants, and the tier buys the choice
    #: rather than the behaviour. When it is off - or the reader cannot have it -
    #: the "refresh data" control falls back to the sixty-second reload.
    live_refresh = models.BooleanField(default=False)
    #: Whether the address page shows its figures' other-currency tooltips.
    show_tooltips = models.BooleanField(default=True)
    #: The address page's display choices, synced from the reader's browser.
    #: Shape enforced by `core.views_display.clean_choices`; {} = never synced.
    display_choices = models.JSONField(default=dict, blank=True)
    #: Price from direct ALGO pools only, never routed ones (Asastatser and up).
    direct_prices = models.BooleanField(default=False)
    #: Watched assets as ``[{"id", "unit", "name"}]``; `core.views_watchlist`.
    watchlist = models.JSONField(default=list, blank=True)
    #: A code from `settings.LANGUAGES`; "" follows the browser. `languages` app.
    language = models.CharField(max_length=16, blank=True, default="")

    #: Tokens issued before this moment are refused. Null means none are.
    #:
    #: **The revocation a stateless JWT otherwise cannot have.** Comparing
    #: against a token's `iat` revokes every token one account holds, instantly
    #: and for an attribute read: `JWTAuthentication` already loads this
    #: profile on every API request. See `api/authentication.py`.
    #:
    #: Set it to now to revoke; clear it to un-revoke. Re-issuing from
    #: `/profile/api/` afterwards produces a token that postdates the cutoff and
    #: therefore works, which is what makes this recoverable by the account
    #: holder rather than by us.
    api_tokens_valid_from = models.DateTimeField(null=True, blank=True)
    #: The same for token pairs only: server keys stay valid. Set by the reader's
    #: own button on `/profile/api/`; the later of the two moments counts.
    jwt_valid_from = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        """Return string representation of the profile instance

        :return: str
        """
        return self.name

    def _query_bundle_names(self):
        """Return bundle names set query.

        :return: :class:`QuerySet`
        """
        return BundleName.objects.filter(profile=self)

    def _query_public_bundle_names(self):
        """Return public bundle names set query.

        :return: :class:`QuerySet`
        """
        return BundleName.objects.filter(profile=self, public=True)

    def address_authorization_note(self):
        """Return unique user's hash."""
        return unique_hash_from_number(
            truncated_timestamp_and_address(
                self.user.date_joined.timestamp(), self.address
            )
        )

    def preferred_router_or_default(self):
        """Return the chosen swap router id, or the first available default.

        Imported lazily to avoid a models <-> widget-registry import cycle.

        :return: str
        """
        from widgethost.registry import swap_routers

        available = [router_id for router_id, _ in swap_routers()]
        if self.preferred_router in available:
            return self.preferred_router
        return available[0] if available else ""

    def preferred_explorer_or_default(self):
        """Return the chosen explorer key, or the default when unset/unknown.

        Permission is intentionally *not* re-checked here: the right to *change*
        this setting is gated on the settings page (Intro tier), but a value
        already saved keeps applying. Mirrors
        :meth:`preferred_router_or_default`.

        :return: str
        """
        return normalized_explorer(self.preferred_explorer)

    def preferred_layout_or_default(self):
        """Return the chosen address-page layout, or the default.

        Permission *is* re-checked here, unlike
        :meth:`preferred_explorer_or_default`, and the difference is deliberate.
        Every explorer is worth the same, so the gate there is on changing the
        setting and a saved value keeps applying. The layouts are handed out by
        tier, so the layout is itself the benefit: a lapsed subscription falls
        back to the default while the stored choice waits for a renewal.

        :return: str
        """
        return normalized_layout(self.preferred_layout, self.permission)

    def layout_choices(self):
        """Return the ``(key, name)`` layout pairs this profile may choose.

        :return: list
        """
        return layout_choices(self.permission)

    def locked_layouts(self):
        """Return the layouts this profile cannot choose, with their tiers.

        :return: list
        """
        return locked_layouts(self.permission)

    def can_access_live_refresh(self, size=1):
        """Return True if the user may have the address page refresh per block.

        The gate is the `liverefresh` widget's manifest, not a tier written in
        here: it is something a reader selects and a subscriber pays for, and a
        fork of this site should be able to host it for its own users on its own
        bands. See `widgets/inhouse/liverefresh/widget.toml`.

        `size` defaults to one because the settings page asks "may this reader
        have it at all", before any page is in view. The address page asks with
        its own address count, which is what the bands are graded on.

        :param size: number of Algorand addresses
        :type size: int
        :return: Boolean
        """
        return can_access_widget("liverefresh", self, size)

    def can_access_layout_setting(self):
        """Return True if the user may choose an address-page layout.

        Available from the Intro subscription tier upward -- the tier at which a
        second layout first exists. Below it the choice is not withheld so much
        as empty: the default layout is the only one such a reader is entitled
        to, so the settings page shows the control disabled and routes a click
        to subscriptions, as the explorer preference does.

        Which layouts the list then holds is a separate, per-layout question --
        see :func:`utils.layouts.can_access_layout`.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Intro"]

    def can_sync_display_choices(self):
        """Return True if the display choices may be saved to the account.

        The choices themselves are free in any browser; following the reader to
        another device is Intro, like the other saved settings.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Intro"]

    def can_access_direct_prices(self):
        """Return True if the user may price from direct ALGO pools only.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def can_view_wallet_totals(self):
        """Return True if the user may see a bundle's "By wallet" chart.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def watchlist_size(self):
        """Return how many assets this profile may watch.

        :return: int
        """
        return WATCHLIST_SIZE_PER_TIER[self.tier_name()]

    def server_keys_limit(self):
        """Return how many server API keys this profile may hold.

        :return: int
        """
        return SERVER_KEYS_PER_TIER.get(self.tier_name(), 0)

    def can_use_server_keys(self):
        """Return True if this profile's tier includes server API keys.

        :return: Boolean
        """
        return self.server_keys_limit() > 0

    def websocket_connections_limit(self):
        """Return how many WebSocket API connections this profile may hold open.

        :return: int
        """
        return WEBSOCKET_CONNECTIONS_PER_TIER.get(self.tier_name(), 0)

    def top_holders_runs_limit(self):
        """Return how many new assets' top holders this profile may run a day (#26).

        :return: int
        """
        return TOP_HOLDERS_RUNS_PER_TIER.get(self.tier_name(), 0)

    def can_view_nfd_names(self):
        """Return True if the user sees NFD names under the page's addresses.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def uses_direct_prices(self):
        """Return True if the address page is priced from direct pools for this user.

        :return: Boolean
        """
        return self.direct_prices and self.can_access_direct_prices()

    def can_access_explorer_setting(self):
        """Return True if the user may choose a preferred explorer.

        Available from the Intro subscription tier upward; below that the
        settings page shows the option disabled and routes a click to the
        subscriptions page.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Intro"]

    def can_access_theme_setting(self):
        """Return True if the user may choose from the header's theme list.

        Available from the Intro subscription tier upward. Below it -- signed
        out, or signed in without a subscription -- the header offers the
        light/dark switch between the two brand themes and nothing else: the
        choice is a subscription feature, not a sign-in one.

        The list this unlocks is `settings.DEFAULT_THEMES`, not every theme
        the project ships. The rest arrive with the appearance page.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Intro"]

    def can_access_appearance_page(self):
        """Return True if the user may open the profile appearance page.

        Available from the Asastatser subscription tier upward, and it is what
        unlocks the full set of themes: the page is where every theme is
        offered and previewed. An Intro reader has the header list and no link
        to this page at all.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def can_access_typeface_setting(self):
        """Return True if the user may override their theme's typeface.

        Available from the Professional subscription tier upward; below that
        the appearance page shows the Fonts tab as a link to subscriptions,
        the way the explorer preference routes a click.

        Choosing a *theme* is gated separately and lower -- see
        :meth:`can_access_theme_setting` and
        :meth:`can_access_appearance_page`.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Professional"]

    def can_access_fold_setting(self):
        """Return True if the user may choose how many rows a section shows.

        Available from the Asastatser subscription tier upward; below that the
        appearance page shows the choice as a link to subscriptions, the way the
        typeface tab and the explorer preference already do.

        **The gate is on the control, not on the page that obeys it.** The
        preference lives in `localStorage` and the address page is served from
        a shared cache; folding a fourth boolean into that key would double its
        entries per address, to stop a reader hand-editing their own browser
        storage to see more of their own rows.

        So this gates whether the choice is *offered*, as
        :meth:`can_access_typeface_setting` does, and nothing re-checks it when
        the preference is applied.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def check_votes_and_permission(self):
        """Check and possibly update profile with new votes and permission values.

        :var result: provider's (votes, permission) pair, or None
        :type result: tuple
        :var votes: user's governance votes count
        :type votes: int
        :var permission: user's permission on website
        :type permission: int
        """
        # **A profile with no address has nothing on chain to be checked
        # against, so there is nothing here to reconcile.** The ASA Stats
        # provider answers `(0, 0)` for an address it holds no box for - not
        # `None` - so without this guard an empty address reads as "this
        # account is entitled to nothing" and zeroes whatever permission was
        # set by hand. That is the difference between a permission granted
        # administratively (a trial, a comped account, a support case) lasting
        # until someone ends it and lasting until the holder next presses the
        # refresh button on their own profile page.
        #
        # `algorand_address` is checked as well as `address` because an
        # xChain profile stores an EVM address whose Algorand counterpart is
        # derived, and a derivation that comes back empty is equally nothing
        # to check. `address` is tested first so the common case costs no node
        # call.
        if not self.address:
            return

        # `address` is free text on the profile form; only `authorized` proves
        # ownership. See docs/logbook.md.
        if not self.authorized:
            return

        address = self.algorand_address
        if not address:
            return

        result = get_permission_provider().votes_and_permission(address)
        if result is None:
            return

        votes, permission = result
        provider = get_permission_provider()
        earned = provider.earned_permission(self)
        # a box holds up to 2**64 - 1, these columns half of that
        votes = min(votes, models.BigIntegerField.MAX_BIGINT)
        permission = min(max(permission, earned), models.BigIntegerField.MAX_BIGINT)
        if (
            self.votes != votes
            or self.permission != permission
            or self.earned_permission != earned
        ):
            if self.votes and votes == 0:
                return

            self.votes = votes
            self.permission = permission
            self.earned_permission = earned
            self.save()

    def save(self, **kwargs):
        """Reset authorized, votes and permission if authorized address is changed."""
        if self.id:
            instance = Profile.objects.get(pk=self.id)
            if instance.address and instance.address != self.address:
                self.authorized = ""
                self.auth_method = ""
                self.authorized_at = None
                self.votes = 0
                self.permission = 0
                self.earned_permission = 0

        super().save(**kwargs)

    def tier_name(self):
        """Return subscription tier name from instance's permission value.

        :return: str
        """
        if self.permission < SUBSCRIPTION_TIER_PERMISSIONS["Intro"]:
            return "Trial"
        if self.permission < SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]:
            return "Intro"
        if self.permission < SUBSCRIPTION_TIER_PERMISSIONS["Professional"]:
            return "Asastatser"
        if self.permission < SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]:
            return "Professional"
        return "Cluster"

    def update_authorized(self, proof, method="escrow"):
        """Record an authorization proof and best-effort refresh permission.

        The authorization is always persisted; a failing permission refresh is
        logged and swallowed so the authorization is never lost. Permission then
        reconciles on the next login (post_login) or a later refresh.

        :param proof: provenance string (escrow txid, or the consumed nonce)
        :type proof: str
        :param method: one of "escrow", "algorand_wallet", "evm_xchain"
        :type method: str
        :var refreshed: whether the permission refresh completed
        :type refreshed: bool
        :return: True if permission was refreshed, False to reconcile later
        :rtype: bool
        """
        self.authorized = proof
        self.auth_method = method
        self.authorized_at = timezone.now()
        refreshed = True
        try:
            self.check_votes_and_permission()
        except Exception:  # noqa: BLE001 - permission refresh is best-effort
            logger.exception(
                "Permission refresh failed for profile pk=%s; authorization "
                "recorded, permission will reconcile on next login/refresh.",
                self.pk,
            )
            refreshed = False
        self.save()
        return refreshed

    # # PERMISSIONS
    def _bundlename_limit_data(
        self, bundlenames, collection=SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT
    ):
        """Calculate and yield pair of user bundle names count and the related limit.

        :param bundlenames: profile's bundle names collection
        :type bundlenames: :class:`QuerySet`
        :param collection: predefined collection of bundle name limits
        :type collection: dict
        :var limits: collection of pre-defined bundle configuration limits for tier
        :type limits: list
        :var counter: user bundle names counter collection
        :type counter: :class:`Counter`
        :var index: currently processed limit's index in limits collection
        :type index: int
        :var limit: currently processed limit instance
        :type limit: :class:`utils.constants.users.BundleLimit`
        :var left_boundary: minimum number of addresses for currently processed limit
        :type left_boundary: int
        :var right_boundary: maximum number of addresses for currently processed limit
        :type right_boundary: int
        :var current_sum: total count of bundle names for currently processed limit
        :type current_sum: int
        :return: tuple
        """
        limits = collection.get(self.tier_name(), collection["Trial"])
        counter = Counter(
            len(bundlename.addresses.split(" ")) for bundlename in bundlenames
        )
        for index, limit in enumerate(limits):
            left_boundary, right_boundary = (
                (limits[index + 1].size + 1, limit.size)
                if index != len(limits) - 1
                else (1, limit.size)
            )
            current_sum = sum(
                count
                for size, count in counter.items()
                if size in range(left_boundary, right_boundary + 1)
            )
            yield (current_sum, limit.count, limit.size)

    def _can_sort_and_filter(self):
        """Return True if user is allowed to sort and filter templates.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Professional"]

    def bundle_size_limit(self, instance=None):
        """Return maximum bundle size for profile based on bundle name `instance`.

        :param instance: bundle name instance
        :type instance: :class:`BundleName`
        :var current_sum: total count of bundle names for currently processed limit
        :type current_sum: int
        :var count: currently processed bundle name limit's allowed bundle names number
        :type count: int
        :var size: currently processed bundle name limit's allowed addresses number
        :type size: int
        :return: int
        """
        for current_sum, count, size in self._bundlename_limit_data(
            self._query_bundle_names()
        ):
            if current_sum < count:
                break

        if instance is None:
            return size

        return max(len(instance.addresses.split(" ")), size)

    def bundle_size_limit_for_public(self):
        """Return maximum public bundle size for profile.

        :var current_sum: total count of bundle names for currently processed limit
        :type current_sum: int
        :var count: currently processed bundle name limit's allowed bundle names number
        :type count: int
        :var size: currently processed bundle name limit's allowed addresses number
        :type size: int
        :return: int
        """
        for current_sum, count, size in self._bundlename_limit_data(
            self._query_public_bundle_names(),
            collection=SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT,
        ):
            if current_sum < count:
                break

        else:
            return 0

        return size

    def can_access_api(self):
        """Return True if user is allowed to access API.

        :return: Boolean
        """
        return self.permission >= SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]

    def can_access_authorize(self):
        """Return True if user has an address that is not authorized yet.

        :return: Boolean
        """
        return bool(self.address) and not self.authorized

    def can_add_bundle_name(self):
        """Return True if user is allowed to create another bundle name.

        :var count: total number of already created bundle names
        :type count: int
        :var limits: collection of pre-defined bundle configuration limits for tier
        :type limits: list
        :return: Boolean
        """
        count = self._query_bundle_names().count()
        limits = SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT.get(
            self.tier_name(), SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT["Trial"]
        )
        return count < sum(limit.count for limit in limits)

    def can_add_public_bundle_name(self, instance_id, addresses):
        """Return True if user is allowed to create another public bundle name.

        :param instance_id: bundle name instance ID
        :type instance_id: int
        :param addresses: collection of public Algorand addresses separated by spaces
        :type addresses: str
        :var bundlename: bundle name instance
        :type bundlename: :class:`BundleName`
        :var limit: maximum number of addresses in public bundle for user
        :type limit: int
        :var bundlenames: profile's bundle names collection
        :type bundlenames: :class:`QuerySet`
        :var count: total number of already created bundle names
        :type count: int
        :var limits: collection of pre-defined bundle configuration limits for tier
        :type limits: list
        :return: Boolean
        """
        limit = self.bundle_size_limit_for_public()
        if limit < len(addresses.split(" ")):
            return False

        bundlenames = self._query_public_bundle_names()
        count = len(
            [bundlename for bundlename in bundlenames if bundlename.id != instance_id]
        )
        limits = SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT.get(
            self.tier_name(), SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT["Trial"]
        )
        return count < sum(limit.count for limit in limits)

    def can_use_bundle_names(self):
        """Return True if user is allowed to use created bundle names.

        :var bundlenames: profile's bundle names collection
        :type bundlenames: :class:`QuerySet`
        :var total_count: total number of already created bundle names
        :type total_count: int
        :var tier_name: user's subscription tier name
        :type tier_name: str
        :var limits: collection of pre-defined bundle configuration limits for tier
        :type limits: list
        :var current_sum: total count of bundle names for currently processed limit
        :type current_sum: int
        :var count: currently processed bundle name limit's number allowed bundle names
        :type count: int
        :return: Boolean
        """
        tier_name = self.tier_name()
        if tier_name == "Cluster":
            return True

        bundlenames = self._query_bundle_names()
        total_count = bundlenames.count()
        limits = SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT.get(
            tier_name, SUBSCRIPTION_TIER_BUNDLE_NAMES_COUNT["Trial"]
        )
        if total_count > sum(limit.count for limit in limits):
            return False

        for current_sum, count, _ in self._bundlename_limit_data(bundlenames):
            if current_sum > count or count == 0:
                return False

        return True

    def show_sort_and_filter(self):
        """Return True if sorting and filtering panel should be presented to user.

        :return: Boolean
        """
        return self._can_sort_and_filter() and self._query_bundle_names().count() > 1

    # # HELPERS
    def bundlename_by_name(self, name):
        """Return profile's bundle name instance having provided name.

        :param name: unique bundle name
        :type name: str
        :return: :class:`BundleName`
        """
        try:
            return self.bundlename_set.get(name__iexact=name)
        except ObjectDoesNotExist:
            raise Http404

    def bundlename_system_reserved_url_path_check(self, name):
        """Raise Validation error if provided 'name' holds system reserved URL.

        :param name: bundle name to check
        :type name: str
        """
        if is_system_reserved_url_path(slugified_bundle_name(name)):
            raise ValidationError(SYSTEM_RESERVED_URL_PATH_ERROR)

    def bundlenames(self):
        """Return all profile's bundle names.

        :return: :class:`QuerySet`
        """
        return self._query_bundle_names().all()

    def get_absolute_url(self):
        """Return url of the profile home page.

        :return: url
        """
        return reverse("profile")

    def integrity_check_for_bundlename(self, instance_id, cleaned_data):
        """Raise Validation error if `cleaned_data` holds duplicate name or addresses.

        :param instance_id: bundle name instance ID
        :type instance_id: int
        :param cleaned_data: model form's cleaned data
        :type cleaned_data: dict
        :var name: bundle name
        :type name: str
        :var addresses: collection of public Algorand addresses separated by spaces
        :type addresses: str
        """
        if instance_id is not None:
            return False

        name = slugified_bundle_name(cleaned_data.get("name"))
        try:
            self.bundlename_set.get(name__iexact=name)
            raise ValidationError(DUPLICATE_BUNDLE_NAME_ERROR)

        except ObjectDoesNotExist:
            pass

        addresses = cleaned_data.get("addresses")
        try:
            self.bundlename_set.get(bundle=bundle_from_addresses(addresses))
            raise ValidationError(DUPLICATE_BUNDLE_ERROR)

        except ObjectDoesNotExist:
            pass

    def integrity_check_for_public_bundlename(self, instance_id, cleaned_data):
        """Raise Validation error if `cleaned_data` holds reserved public name

        or if user's limit is reached.

        :param instance_id: bundle name instance ID
        :type instance_id: int
        :param cleaned_data: model form's cleaned data
        :type cleaned_data: dict
        :var name: bundle name
        :type name: str
        :var addresses: collection of public Algorand addresses separated by spaces
        :type addresses: str
        """
        name = slugified_bundle_name(cleaned_data.get("name"))
        try:
            bundlename = BundleName.objects.get(name__iexact=name)
            if bundlename.id != instance_id:
                raise ValidationError(DUPLICATE_PUBLIC_BUNDLE_NAME_ERROR)

        except ObjectDoesNotExist:
            pass

        addresses = cleaned_data.get("addresses")
        if not self.can_add_public_bundle_name(instance_id, addresses):
            raise ValidationError(PUBLIC_BUNDLE_ADDRESSES_NOT_ALLOWED_HELP_TEXT)

    def profile(self):
        """Return self instance for generic templating purposes.

        It is accessed by 'object.profile' in some templates.

        :return: :class:`Profile`
        """
        return self

    @property
    def algorand_address(self):
        """Return this profile's Algorand address.

        Native Algorand wallets store their base32 address directly and it is
        returned unchanged. EVM/xChain wallets store the ``0x`` EVM address; its
        deterministic Algorand logicsig counterpart is derived on demand via the
        xChain helper. Returns an empty string when no address is set.

        :var address: the raw stored address
        :type address: str
        :return: an Algorand address (or empty string)
        :rtype: str
        """
        address = self.address or ""
        if address.startswith("0x"):
            from nameservice.xchain import check_evm_address
            from utils.clients import algod_instance

            return check_evm_address(address, algod_instance())
        return address

    @property
    def name(self):
        """Return user/profile name made depending on data fields availability.

        :return: str
        """
        return (
            "{} {}".format(self.user.first_name, self.user.last_name).strip()
            if (self.user.first_name or self.user.last_name)
            else self.user.username or self.user.email.split("@")[0]
        )

    # # WIDGETS
    def can_access_historic_widget(self, size):
        """Return True if historic data for bundle can be accessed by user.

        :param size: number of Algorand addresses in the bundle
        :type size: int
        :return: Boolean
        """
        return can_access_widget("historic", self, size)


class BundleName(models.Model):
    """User's bundle names distincted by name field."""

    profile = models.ForeignKey(Profile, default=None, on_delete=models.CASCADE)
    name = models.CharField(max_length=50, default="")
    addresses = models.CharField(max_length=ADDRESS_LEN * 110, default="")
    bundle = models.CharField(max_length=40, blank=True, default="")
    public = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        """Define ordering and fields that make unique indexes.

        Default ordering is by bundle name.
        Each bundle name has to be unique per profile by name and containing addresses.
        """

        constraints = [
            # (1) Unique per profile when not public
            models.UniqueConstraint(
                "profile",
                Lower("name"),
                condition=models.Q(public=False),
                name="unique_private_profile_name",
            ),
            # (2) Unique bundle per profile
            models.UniqueConstraint(
                fields=["profile", "bundle"], name="unique_profile_bundle"
            ),
            # (3) Globally unique public names
            models.UniqueConstraint(
                Lower("name"),
                condition=models.Q(public=True),
                name="unique_public_name",
            ),
        ]
        indexes = [
            # Speed up queries & uniqueness checks on (name, public)
            models.Index(Lower("name"), name="idx_lower_name"),
            models.Index(Lower("name"), "public", name="idx_lower_name_public"),
        ]
        ordering = [Lower("name")]

    def __str__(self):
        """Return bundle's instance string representation.

        :return: str
        """
        return self.name

    def bundlename(self):
        """Return self instance for generic templating purposes.

        Some templates call 'object.bundlename' so this approach is convenient

        :return: :class:`BundleName`
        """
        return self

    def get_absolute_url(self):
        """Return url of the edit bundle name page.

        :return: str
        """
        return reverse("bundlename_edit", args=[self.name])

    def is_eligible_public_bundlename(self):
        """Return whether this bundle name may be made public.

        TODO: implement and test
        TODO: check if user subscription expired as that's the only way how user
        can be ineligible.

        :return: bool
        """
        return True

    def save(self, **kwargs):
        """Call super save method after name and bundle fields are created if needed."""
        slugified = slugified_bundle_name(self.name)
        if self.name != slugified:
            self.name = slugified
        bundle = create_bundle(self.addresses)
        if self.bundle != bundle:
            self.bundle = bundle

        super().save(**kwargs)

    @property
    def class_name(self):
        """Return lowercased class name to be used in templates.

        :return: str
        """
        return self.__class__.__name__.lower()

    @property
    def short_created(self):
        """Return short string representation of created value.

        :return: str
        """
        return self.created.strftime("%x")

    @property
    def short_modified(self):
        """Return short string representation of modified value.

        :return: str
        """
        return self.modified.strftime("%x %X UTC")

    @property
    def size(self):
        """Return number of addresses in bundle.

        :return: int
        """
        return len(self.addresses.split(" "))

    @property
    def str_created(self):
        """Return universal string representation of created value.

        :return: str
        """
        return self.created.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def str_modified(self):
        """Return universal string representation of modified value.

        :return: str
        """
        return self.modified.strftime("%Y-%m-%d %H:%M:%S")

    # # WIDGETS
    def can_access_historic_widget(self):
        """Return True if historic data for bundle can be accessed by user.

        :return: Boolean
        """
        return can_access_widget("historic", self.profile, self.size)


class AddressHolding(models.Model):
    """Holding of one address from this moment until its next row.

    Rows are append-only: the waiting period is measured from them.
    """

    address = models.CharField(max_length=ADDRESS_LEN)
    #: ASASTATS base units, with an LP position at its total value.
    weight = models.BigIntegerField()
    at = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["address", "at"])]

    def __str__(self):
        """Return the address, the holding and its moment."""
        return f"{self.address} {self.weight} {self.at}"


class LiveAllowanceBucket(models.Model):
    """How much live refresh a key has left, as a refilling token bucket.

    **What the key is depends on the tier, and that is the anti-abuse design.**
    The free tier is keyed by *address*, so a hundred accounts watching one
    address spend one bucket and more free time costs fees, minimum balances
    and the combined view that was the reason to watch. Intro is keyed by
    *reader*: a budget to spend where they like, because per-address would hand
    a subscriber four hours for every address they open.

    A bucket rather than a countdown, because it refills: a grant to start and
    a weekly top-up capped back at the grant. Stored as a balance and the
    moment it was last touched, so the refill is computed when somebody asks
    rather than by a job that has to run.

    This row is the durable floor rather than the hot path. A poll arrives
    every few seconds per watching reader and must not write here; Redis
    carries the spend between flushes, and the row exists because Redis may
    lose things - which for a refilling bucket would hand every key a fresh
    grant.
    """

    #: `key` holds an address for the free tier and `u:<pk>` for a reader, so
    #: the two namespaces cannot collide: an address is 58 base32 characters and
    #: can never begin `u:`.
    key = models.CharField(max_length=64, unique=True, db_index=True)
    #: Seconds of live refresh left, as of `modified`.
    balance = models.FloatField(default=0.0)
    #: The grant this row was created under, so a tier change or a policy change
    #: does not silently re-cap a balance that was earned under another one.
    capacity = models.FloatField(default=0.0)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        """Ordered by the key so a listing is stable."""

        ordering = ("key",)

    def __str__(self):
        """Return the key and what is left on it.

        :return: str
        """
        return f"{self.key}: {self.balance:.0f}s"

    @staticmethod
    def refilled(balance, since_seconds, capacity, per_second):
        """Return `balance` after `since_seconds` of refill, capped.

        Capped at the grant, so a key left alone for a year is worth exactly as
        much as one left alone for a month. Without the cap a forgotten address
        would accumulate indefinitely and be worth farming precisely because
        nobody had used it.

        :param balance: seconds left when the row was last written
        :type balance: float
        :param since_seconds: wall clock since then
        :type since_seconds: float
        :param capacity: the grant, and the ceiling
        :type capacity: float
        :param per_second: seconds gained per second of wall clock
        :type per_second: float
        :return: float
        """
        if since_seconds <= 0:
            return min(balance, capacity)
        return min(balance + since_seconds * per_second, capacity)

    def current_balance(self, capacity, per_second, now=None):
        """Return what this key has right now, refill included.

        :param capacity: the grant, and the ceiling
        :type capacity: float
        :param per_second: seconds gained per second of wall clock
        :type per_second: float
        :param now: override for the current time, for tests
        :type now: :class:`datetime.datetime`
        :return: float
        """
        now = now or timezone.now()
        return self.refilled(
            self.balance, (now - self.modified).total_seconds(), capacity, per_second
        )


class AppleSignInToken(models.Model):
    """The refresh token Sign in with Apple issued, kept only to revoke it.

    Apple asks apps to revoke a user's tokens when the account is deleted
    (`core.apple`); see docs/logbook.md.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="apple_sign_in_token"
    )
    refresh_token = models.TextField()
    #: Who the token was issued to: empty is the website's Services ID,
    #: otherwise the app's bundle id (native sign-in, O3).
    client_id = models.CharField(max_length=255, blank=True, default="")
    updated = models.DateTimeField(auto_now=True)


class AppLoginTicket(models.Model):
    """A one-time ticket the system browser hands the app after social sign-in.

    Only the ticket's SHA-256 is stored (`core.views_appauth`, F4); see
    docs/logbook.md.
    """

    ticket_hash = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    challenge = models.CharField(max_length=43)
    next_url = models.CharField(max_length=2048)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)


class Notice(models.Model):
    """A staff notice shown in the bar on every page (#33, #34).

    Written with the `noticeadd` command, never rendered into cached HTML:
    `static/js/notices.js` fetches the reader's notices. See docs/logbook.md.
    """

    class Audience(models.TextChoices):
        EVERYONE = "everyone", "Everyone"
        GOVERNORS = "governors", "Governors"
        INTRO = "intro", "Intro and up"
        ASASTATSER = "asastatser", "Asastatser and up"
        PROFESSIONAL = "professional", "Professional and up"
        CLUSTER = "cluster", "Cluster"

    #: Plain text; `notices.js` sets it as `textContent`.
    text = models.CharField(max_length=500)
    #: A path on this site ("/dao/"), validated by `clean_link`; empty for none.
    link = models.CharField(max_length=200, blank=True, default="")
    audience = models.CharField(
        max_length=16, choices=Audience.choices, default=Audience.EVERYONE
    )
    starts = models.DateTimeField(default=timezone.now)
    ends = models.DateTimeField(null=True, blank=True)
    pushed_at = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts", "-pk"]

    def __str__(self):
        return f"{self.pk} {self.audience} {self.text[:40]}"

    @staticmethod
    def clean_link(link):
        """Return `link` if it is a path on this site, else raise ValidationError.

        :param link: the link as given, may be empty
        :type link: str
        :return: str
        """
        link = (link or "").strip()
        if link and (
            not link.startswith("/")
            or link.startswith("//")
            or "\\" in link
            or any(char.isspace() for char in link)
        ):
            raise ValidationError("The link must be a path on this site, like /dao/.")
        return link

    def reaches(self, profile):
        """Return True if this notice is meant for `profile` (None when signed out).

        :param profile: the reader's profile, or None
        :type profile: :class:`Profile`
        :return: Boolean
        """
        if self.audience == self.Audience.EVERYONE:
            return True
        if profile is None:
            return False
        if self.audience == self.Audience.GOVERNORS:
            return profile.votes > 0
        tier = self.Audience(self.audience).name.capitalize()
        return profile.permission >= SUBSCRIPTION_TIER_PERMISSIONS[tier]


class ApiKey(models.Model):
    """A named server API key that does not expire (#60).

    Only the key's SHA-256 is stored; the key is shown once, on creation.
    Authenticated by `api.authentication.ApiKeyAuthentication`; see
    docs/logbook.md.
    """

    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    name = models.CharField(max_length=SERVER_KEY_NAME_LEN)
    #: The key's first characters, for the list; never enough to use it.
    shown = models.CharField(max_length=SERVER_KEY_SHOWN)
    key_hash = models.CharField(max_length=64, unique=True)
    created = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created", "id"]

    def __str__(self):
        """Return the key's name and its shown characters.

        :return: str
        """
        return f"{self.name} ({self.shown}...)"

    @staticmethod
    def hashed(key):
        """Return the stored hash of `key`.

        :param key: the full server key
        :type key: str
        :return: str
        """
        return hashlib.sha256(key.encode()).hexdigest()

    @classmethod
    def issue(cls, profile, name):
        """Create a key for `profile` and return it with the one-time secret.

        :param profile: the key's owner
        :type profile: :class:`Profile`
        :param name: the reader's label for the key
        :type name: str
        :return: (:class:`ApiKey`, str)
        """
        key = SERVER_KEY_PREFIX + secrets.token_urlsafe(30)
        instance = cls.objects.create(
            profile=profile,
            name=name,
            shown=key[:SERVER_KEY_SHOWN],
            key_hash=cls.hashed(key),
        )
        return instance, key


class ExportReport(models.Model):
    """A CSV report the reader started; the engine keeps its archive by `run`.

    Deleting a row deletes the archive too (`core.signals`). See docs/logbook.md.
    """

    PROCESSING, READY, FAILED, CANCELLED = "processing", "ready", "failed", "cancelled"
    STATES = (
        (PROCESSING, pgettext_lazy("CSV report", "Being processed")),
        (READY, pgettext_lazy("CSV report", "Ready")),
        (FAILED, pgettext_lazy("CSV report", "Failed")),
        (CANCELLED, pgettext_lazy("CSV report", "Cancelled")),
    )

    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    run = models.UUIDField(unique=True)
    #: Address, or canonical bundle hash.
    value = models.CharField(max_length=ADDRESS_LEN)
    options = models.JSONField(default=dict)
    state = models.CharField(max_length=10, choices=STATES, default=PROCESSING)
    requested = models.DateTimeField(auto_now_add=True)
    #: The archive's file name, without extension.
    name = models.CharField(max_length=100, blank=True, default="")
    #: First and last day of the transactions in it.
    first = models.DateField(null=True, blank=True)
    last = models.DateField(null=True, blank=True)
    #: The engine met errors or left out an address.
    incomplete = models.BooleanField(default=False)
    #: The engine can make a report of only what came after this one.
    continues = models.BooleanField(default=False)

    class Meta:
        ordering = ["-requested", "-id"]

    def __str__(self):
        """Return the account, the moment and the state."""
        return f"{self.value} {self.requested} {self.state}"

    @property
    def is_bundle(self):
        """Return True if the report is of a bundle, not of one address.

        :return: Boolean
        """
        return len(self.value) < 51

    @property
    def nothing_new(self):
        """Return True if a report of only the new transactions found none.

        :return: Boolean
        """
        return self.state == self.READY and not self.first and "since" in self.options

    @classmethod
    def start(cls, profile, run, value, options):
        """Record a started export and delete the reader's reports past the cap.

        :param profile: the reader's profile
        :type profile: :class:`Profile`
        :param run: the engine's id of the run
        :type run: str
        :param value: address or canonical bundle hash
        :type value: str
        :param options: the options sent to the engine
        :type options: dict
        :return: :class:`ExportReport`
        """
        report = cls.objects.create(
            profile=profile, run=run, value=value, options=options
        )
        for old in cls.objects.filter(profile=profile)[TAX_REPORTS_KEPT:]:
            old.delete()
        return report

    def update_from(self, answer):
        """Save what the engine says about the run.

        :param answer: the engine's state of the run
        :type answer: dict
        """
        state = answer.get("state")
        if state not in dict(self.STATES) or state == self.state:
            return
        self.state = state
        self.name = answer.get("report") or ""
        self.first = parse_date(answer.get("first") or "")
        self.last = parse_date(answer.get("last") or "")
        analysis = answer.get("analysis")
        self.incomplete = isinstance(analysis, dict) and any(analysis.values())
        self.continues = answer.get("continues") is True
        self.save()
