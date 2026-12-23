"""Module containing core app's URL configurations."""

import re

from django.conf import settings
from django.urls import path, re_path
from django.views.generic.base import RedirectView

from core import views as core_views
from core.views_display import DisplayChoicesView
from core.views_holders import (
    HoldersBundleView,
    HoldersDataView,
    HoldersPageView,
    HoldersRunView,
)
from core.views_nfd import NfdNamesView
from core.views_notices import NoticesView
from core.views_staking import IdleFarmsView
from core.views_wallets import BundleWalletView
from core.views_consensus import ConsensusView
from core.views_optins import OptinsView
from core.views_watchlist import (
    ProfileWatchlistView,
    WatchlistRemoveView,
    WatchlistSearchView,
    WatchlistView,
)
from core.views_connected_addresses import (
    profile_addresses,
    profile_addresses_action,
    profile_link_address,
)
from utils.constants.users import BUNDLENAME_REGEX

urlpatterns = [
    # bots' pages
    re_path(
        r"^(?P<filename>(robots\.txt|{}))$".format(
            re.escape(settings.GOOGLE_OWNERSHIP_FILE)
        ),
        core_views.index_file,
        name="index_file",
    ),
    # **Root, deliberately.** A service worker only controls the scope it is
    # served from; under /static/ it would receive nothing for the site. See
    # `core_views.service_worker`.
    re_path(
        r"^alerts-service-worker\.js$",
        core_views.service_worker,
        name="alerts_service_worker",
    ),
    # html files
    re_path(
        r"^(?P<filename>(auth_privacy\.html|auth_terms\.html))$",
        core_views.html_file,
        name="html_file",
    ),
    re_path(
        rf"^(?P<suffix>({ re.escape(settings.WEBSITE_SHORT_NAME) }\.png|"
        rf"{ re.escape(settings.WEBSITE_SHORT_NAME) }-icon\.png"
        r"|logo\.png|logo\.svg|logo400\.png|whitepaper\.pdf"
        r"|transparency-report-20[2-9]\d-(?:1[012]|0?[1-9])\.pdf))$",
        core_views.assets_file,
        name="assets_file",
    ),
    # serve social icons for use in emails
    re_path(
        r"^(?P<suffix>(discord24\.png|twitter24\.png|reddit24\.png|github24\.png))$",
        core_views.social_icons,
        name="social_icons",
    ),
    re_path(r"^$", core_views.IndexView.as_view(), name="index"),
    # user pages
    re_path(r"^home/$", core_views.HomePageView.as_view(), name="home"),
    re_path(r"^profile/$", core_views.ProfileEditView.as_view(), name="profile"),
    re_path(
        r"^profile/account/$",
        core_views.ProfileAccountView.as_view(),
        name="profile_account",
    ),
    re_path(
        r"^profile/deactivate/$",
        core_views.DeactivateProfileView.as_view(),
        name="deactivate_profile",
    ),
    re_path(r"^profile/api/$", core_views.ProfileApiView.as_view(), name="profile_api"),
    path(
        "profile/api/tokens/revoke/",
        core_views.ProfileApiTokensRevokeView.as_view(),
        name="profile_api_tokens_revoke",
    ),
    path(
        "profile/api/keys/<int:pk>/revoke/",
        core_views.ProfileApiKeyRevokeView.as_view(),
        name="profile_api_key_revoke",
    ),
    path(
        "profile/watchlist/", ProfileWatchlistView.as_view(), name="profile_watchlist"
    ),
    # its content is on the export page (2026-12-11)
    path(
        "profile/reports/",
        RedirectView.as_view(pattern_name="profile"),
        name="profile_reports",
    ),
    re_path(
        r"^profile/appearance/$",
        core_views.ProfileAppearanceView.as_view(),
        name="profile_appearance",
    ),
    # `display.js` on the address page; JSON, never cached.
    re_path(
        r"^profile/display-choices/$",
        DisplayChoicesView.as_view(),
        name="display_choices",
    ),
    re_path(
        r"^profile/settings/$",
        core_views.ProfileSettingsView.as_view(),
        name="profile_settings",
    ),
    re_path(
        r"^profile/authorize/$",
        core_views.ProfileAuthorizeView.as_view(),
        name="profile_authorize",
    ),
    re_path(
        r"^profile/authorize/check/$",
        core_views.ProfileAuthorizeCheckView.as_view(),
        name="profile_authorize_check",
    ),
    path("profile/addresses/", profile_addresses, name="profile_addresses"),
    path(
        "profile/addresses/action/",
        profile_addresses_action,
        name="profile_addresses_action",
    ),
    path("profile/addresses/link/", profile_link_address, name="profile_link_address"),
    re_path(
        r"^profile/permission/fetch/$",
        core_views.ProfilePermissionFetchView.as_view(),
        name="profile_permission_fetch",
    ),
    re_path(
        r"^profile/add-bundle$",
        core_views.BundleNameAddView.as_view(),
        name="bundlename_add",
    ),
    re_path(
        r"^profile/{}/delete/$".format(BUNDLENAME_REGEX),
        core_views.BundleNameDeleteView.as_view(),
        name="bundlename_delete",
    ),
    re_path(
        r"^profile/{}/$".format(BUNDLENAME_REGEX),
        core_views.BundleNameEditView.as_view(),
        name="bundlename_edit",
    ),
    # address
    re_path(
        r"^(MVEKYHFLJ63UKDYGNKCJD7WO5KFJZFVFMJPSDAWLDIDP4LUP575YDOW6GI)$",
        core_views.AddressViewCustom.as_view(),
        name="custom_address1",
    ),
    re_path(
        r"^swap-entry/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$",
        core_views.SwapEntryView.as_view(),
        name="swap_entry",
    ),
    re_path(
        r"^nft-collection/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$",
        core_views.NftCollectionItemsView.as_view(),
        name="nft_collection_items",
    ),
    re_path(
        r"^nft-search/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$",
        core_views.NftSearchIndexView.as_view(),
        name="nft_search_index",
    ),
    re_path(
        r"^swap/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/(\d+)/$",
        core_views.SwapSourceRedirectView.as_view(),
        name="swap_source",
    ),
    re_path(r"^([0-9A-Za-z]{58})$", core_views.AddressView.as_view(), name="address"),
    re_path(r"^([0-9A-Za-z]{40})$", core_views.AddressView.as_view(), name="bundle"),
    # `bywallet.js` on a bundle page; JSON, never cached.
    re_path(
        r"^(?P<value>[0-9A-Za-z]{40})/wallets/(?P<index>\d{1,3})/$",
        BundleWalletView.as_view(),
        name="bundle_wallet",
    ),
    # `nfdnames.js` on an address or bundle page; JSON, never cached.
    re_path(
        r"^(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/nfd/$",
        NfdNamesView.as_view(),
        name="nfd_names",
    ),
    re_path(
        r"^([-\w]+\.(algo|Algo|ALGO))/(ans|Ans|ANS)$",
        core_views.AnsView.as_view(),
        name="ans",
    ),
    re_path(
        r"^([-\w]*\.*[-\w]+\.(algo|Algo|ALGO))/(nfd|Nfd|NFD)$",
        core_views.NfdView.as_view(),
        name="nfd",
    ),
    re_path(
        r"^([-\w]*\.*[-\w]+\.(algo|Algo|ALGO))$",
        core_views.NameServiceView.as_view(),
        name="name_service",
    ),
    # `notices.js` on every page; JSON, never cached. Two segments, so nginx's
    # one-segment `zone=main` location does not limit it.
    path("notices/active/", NoticesView.as_view(), name="notices"),
    # `staking.js`'s idle badge, signed-in readers; two segments, as above.
    path("staking/idle/", IdleFarmsView.as_view(), name="idle_farms"),
    # Top holders (#26): the page, and `holders.js`'s JSON; two segments or more.
    path("holders/<int:asset_id>/", HoldersPageView.as_view(), name="holders"),
    path("holders/<int:asset_id>/data/", HoldersDataView.as_view(), name="holders_data"),
    path("holders/<int:asset_id>/run/", HoldersRunView.as_view(), name="holders_run"),
    path(
        "holders/<int:asset_id>/bundle/", HoldersBundleView.as_view(), name="holders_bundle"
    ),
    # `watchlist.js`, signed-in readers; two segments, as above.
    path("watchlist/assets/", WatchlistView.as_view(), name="watchlist"),
    path("watchlist/remove/", WatchlistRemoveView.as_view(), name="watchlist_remove"),
    path("watchlist/search/", WatchlistSearchView.as_view(), name="watchlist_search"),
    # `consensus.js` in the ALGO row; two segments, as above.
    re_path(
        r"^consensus/(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$",
        ConsensusView.as_view(),
        name="consensus",
    ),
    # `optins.js`, signed-in readers; one address of the page per request.
    re_path(
        r"^optins/(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/(?P<index>\d{1,2})/$",
        OptinsView.as_view(),
        name="optins",
    ),
    re_path(r"^about/$", core_views.AboutView.as_view(), name="about"),
    re_path(r"^tokenomics/$", core_views.TokenomicsView.as_view(), name="tokenomics"),
    re_path(r"^faq/$", core_views.FaqView.as_view(), name="faq"),
    re_path(r"^disclaimer/$", core_views.DisclaimerView.as_view(), name="disclaimer"),
    re_path(
        r"^account-deletion/$",
        core_views.AccountDeletionView.as_view(),
        name="account_deletion",
    ),
    re_path(r"^asm-privacy/$", core_views.ASMPrivacyView.as_view(), name="asm_privacy"),
    re_path(r"^terms/$", core_views.TermsView.as_view(), name="terms"),
    re_path(r"^nft/market/$", core_views.NftMarketView.as_view(), name="nft_market"),
    re_path(
        r"^how-to/desk-display/$",
        core_views.DeskDisplayView.as_view(),
        name="desk_display",
    ),
    re_path(r"^features/$", core_views.FeaturesView.as_view(), name="features"),
    re_path(
        r"^methodology/$", core_views.MethodologyView.as_view(), name="methodology"
    ),
    re_path(
        r"^subscriptions/$",
        core_views.SubscriptionsView.as_view(),
        name="subscriptions",
    ),
    ## EXPORT
    re_path(
        r"^export/([0-9A-Za-z]{58})/$",
        core_views.ExportView.as_view(),
        name="export_address",
    ),
    re_path(
        r"^export/([0-9A-Za-z]{40})/$",
        core_views.ExportView.as_view(),
        name="export_bundle",
    ),
    re_path(r"^export/download/$", core_views.export_download, name="export_download"),
    # bundle names
    re_path(
        r"^([\.\w\s-]{1,50})$", core_views.BundleNameView.as_view(), name="bundle_name"
    ),
]
