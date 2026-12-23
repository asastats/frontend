"""Testing module for core app synchronous url dispatcher module."""

import json
import re
from pathlib import Path

from django.conf import settings
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import URLPattern, resolve

from config.urls import ROOT_ASSETS, root_asset
from core import urls
from utils.constants.users import BUNDLENAME_REGEX


class TestCoreUrls:
    """Testing class for :py:mod:`website.core.urls` module."""

    def _url_from_pattern(self, pattern):
        return next(url for url in urls.urlpatterns if str(url.pattern) == pattern)

    def test_core_urls_robots_and_ownership_files(self):
        url = self._url_from_pattern(
            r"^(?P<filename>(robots\.txt|{}))$".format(
                re.escape(settings.GOOGLE_OWNERSHIP_FILE)
            )
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.index_file"
        assert url.name == "index_file"

    def test_core_urls_html_file(self):
        url = self._url_from_pattern(
            r"^(?P<filename>(auth_privacy\.html|auth_terms\.html))$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.html_file"
        assert url.name == "html_file"

    def test_core_urls_assets_files(self):
        url = self._url_from_pattern(
            rf"^(?P<suffix>({settings.WEBSITE_SHORT_NAME}\.png|"
            rf"{settings.WEBSITE_SHORT_NAME}-icon\.png"
            r"|logo\.png|logo\.svg|logo400\.png|whitepaper\.pdf"
            r"|transparency-report-20[2-9]\d-(?:1[012]|0?[1-9])\.pdf))$",
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.assets_file"
        assert url.name == "assets_file"

    def test_core_urls_social_icons(self):
        url = self._url_from_pattern(
            r"^(?P<suffix>(discord24\.png|twitter24\.png|reddit24\.png|github24\.png))$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.social_icons"
        assert url.name == "social_icons"

    def test_core_urls_index(self):
        url = self._url_from_pattern(r"^$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.IndexView"
        assert url.name == "index"

    def test_core_urls_home(self):
        url = self._url_from_pattern(r"^home/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.HomePageView"
        assert url.name == "home"

    def test_core_urls_profile(self):
        url = self._url_from_pattern(r"^profile/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileEditView"
        assert url.name == "profile"

    def test_core_urls_profile_account(self):
        url = self._url_from_pattern(r"^profile/account/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileAccountView"
        assert url.name == "profile_account"

    def test_core_urls_profile_deactivate(self):
        url = self._url_from_pattern(r"^profile/deactivate/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.DeactivateProfileView"
        assert url.name == "deactivate_profile"

    def test_core_urls_profile_api(self):
        url = self._url_from_pattern(r"^profile/api/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileApiView"
        assert url.name == "profile_api"

    def test_core_urls_profile_api_tokens_revoke(self):
        url = self._url_from_pattern("profile/api/tokens/revoke/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileApiTokensRevokeView"
        assert url.name == "profile_api_tokens_revoke"

    def test_core_urls_profile_api_key_revoke(self):
        url = self._url_from_pattern("profile/api/keys/<int:pk>/revoke/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileApiKeyRevokeView"
        assert url.name == "profile_api_key_revoke"

    def test_core_urls_swap_entry(self):
        url = self._url_from_pattern(r"^swap-entry/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.SwapEntryView"
        assert url.name == "swap_entry"

    def test_core_urls_swap_source(self):
        url = self._url_from_pattern(r"^swap/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/(\d+)/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.SwapSourceRedirectView"
        assert url.name == "swap_source"

    def test_core_urls_profile_appearance(self):
        url = self._url_from_pattern(r"^profile/appearance/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileAppearanceView"
        assert url.name == "profile_appearance"

    def test_core_urls_display_choices(self):
        url = self._url_from_pattern(r"^profile/display-choices/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_display.DisplayChoicesView"
        assert url.name == "display_choices"

    def test_core_urls_bundle_wallet(self):
        url = self._url_from_pattern(
            r"^(?P<value>[0-9A-Za-z]{40})/wallets/(?P<index>\d{1,3})/$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_wallets.BundleWalletView"
        assert url.name == "bundle_wallet"

    def test_core_urls_nfd_names(self):
        url = self._url_from_pattern(r"^(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/nfd/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_nfd.NfdNamesView"
        assert url.name == "nfd_names"

    def test_core_urls_notices(self):
        url = self._url_from_pattern("notices/active/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_notices.NoticesView"
        assert url.name == "notices"

    def test_core_urls_idle_farms(self):
        url = self._url_from_pattern("staking/idle/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_staking.IdleFarmsView"
        assert url.name == "idle_farms"

    def test_core_urls_holders(self):
        for pattern, view, name in (
            ("holders/<int:asset_id>/", "HoldersPageView", "holders"),
            ("holders/<int:asset_id>/data/", "HoldersDataView", "holders_data"),
            ("holders/<int:asset_id>/run/", "HoldersRunView", "holders_run"),
            ("holders/<int:asset_id>/bundle/", "HoldersBundleView", "holders_bundle"),
        ):
            url = self._url_from_pattern(pattern)
            assert isinstance(url, URLPattern)
            assert url.lookup_str == f"core.views_holders.{view}"
            assert url.name == name

    def test_core_urls_watchlist(self):
        url = self._url_from_pattern("watchlist/assets/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_watchlist.WatchlistView"
        assert url.name == "watchlist"

    def test_core_urls_watchlist_remove(self):
        url = self._url_from_pattern("watchlist/remove/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_watchlist.WatchlistRemoveView"
        assert url.name == "watchlist_remove"

    def test_core_urls_watchlist_search(self):
        url = self._url_from_pattern("watchlist/search/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_watchlist.WatchlistSearchView"
        assert url.name == "watchlist_search"

    def test_core_urls_profile_watchlist(self):
        url = self._url_from_pattern("profile/watchlist/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_watchlist.ProfileWatchlistView"
        assert url.name == "profile_watchlist"

    def test_core_urls_profile_reports(self):
        url = self._url_from_pattern("profile/reports/")
        assert isinstance(url, URLPattern)
        assert url.name == "profile_reports"

    def test_core_urls_consensus(self):
        url = self._url_from_pattern(
            r"^consensus/(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_consensus.ConsensusView"
        assert url.name == "consensus"

    def test_core_urls_optins(self):
        url = self._url_from_pattern(
            r"^optins/(?P<value>[0-9A-Za-z]{40}|[0-9A-Za-z]{58})/(?P<index>\d{1,2})/$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_optins.OptinsView"
        assert url.name == "optins"

    def test_core_urls_profile_settings(self):
        url = self._url_from_pattern(r"^profile/settings/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileSettingsView"
        assert url.name == "profile_settings"

    def test_core_urls_profile_authorize(self):
        url = self._url_from_pattern(r"^profile/authorize/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileAuthorizeView"
        assert url.name == "profile_authorize"

    def test_core_urls_profile_authorize_check(self):
        url = self._url_from_pattern(r"^profile/authorize/check/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfileAuthorizeCheckView"
        assert url.name == "profile_authorize_check"

    def test_core_urls_profile_connected_addresses(self):
        url = self._url_from_pattern("profile/addresses/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_connected_addresses.profile_addresses"
        assert url.name == "profile_addresses"

    def test_core_urls_profile_action_address(self):
        url = self._url_from_pattern("profile/addresses/action/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_connected_addresses.profile_addresses_action"
        assert url.name == "profile_addresses_action"

    def test_core_urls_profile_link_address(self):
        url = self._url_from_pattern("profile/addresses/link/")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views_connected_addresses.profile_link_address"
        assert url.name == "profile_link_address"

    def test_core_urls_profile_permission_fetch(self):
        url = self._url_from_pattern(r"^profile/permission/fetch/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ProfilePermissionFetchView"
        assert url.name == "profile_permission_fetch"

    def test_core_urls_profile_add_bundlename(self):
        url = self._url_from_pattern(r"^profile/add-bundle$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.BundleNameAddView"
        assert url.name == "bundlename_add"

    def test_core_urls_profile_delete_bundlename(self):
        url = self._url_from_pattern(r"^profile/{}/delete/$".format(BUNDLENAME_REGEX))
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.BundleNameDeleteView"
        assert url.name == "bundlename_delete"

    def test_core_urls_profile_edit_bundlename(self):
        url = self._url_from_pattern(r"^profile/{}/$".format(BUNDLENAME_REGEX))
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.BundleNameEditView"
        assert url.name == "bundlename_edit"

    def test_core_urls_customaddress(self):
        url = self._url_from_pattern(
            r"^(MVEKYHFLJ63UKDYGNKCJD7WO5KFJZFVFMJPSDAWLDIDP4LUP575YDOW6GI)$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.AddressViewCustom"
        assert url.name == "custom_address1"

    def test_core_urls_address(self):
        url = self._url_from_pattern(r"^([0-9A-Za-z]{58})$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.AddressView"
        assert url.name == "address"

    def test_core_urls_bundle(self):
        url = self._url_from_pattern(r"^([0-9A-Za-z]{40})$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.AddressView"
        assert url.name == "bundle"

    def test_core_urls_ans(self):
        url = self._url_from_pattern(r"^([-\w]+\.(algo|Algo|ALGO))/(ans|Ans|ANS)$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.AnsView"
        assert url.name == "ans"

    def test_core_urls_nfd(self):
        url = self._url_from_pattern(
            r"^([-\w]*\.*[-\w]+\.(algo|Algo|ALGO))/(nfd|Nfd|NFD)$"
        )
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.NfdView"
        assert url.name == "nfd"

    def test_core_urls_name_service(self):
        url = self._url_from_pattern(r"^([-\w]*\.*[-\w]+\.(algo|Algo|ALGO))$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.NameServiceView"
        assert url.name == "name_service"

    def test_core_urls_about(self):
        url = self._url_from_pattern(r"^about/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.AboutView"
        assert url.name == "about"

    def test_core_urls_tokenomics(self):
        url = self._url_from_pattern(r"^tokenomics/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.TokenomicsView"
        assert url.name == "tokenomics"

    def test_core_urls_faq(self):
        url = self._url_from_pattern(r"^faq/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.FaqView"
        assert url.name == "faq"

    def test_core_urls_features(self):
        url = self._url_from_pattern(r"^features/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.FeaturesView"
        assert url.name == "features"

    def test_core_urls_methodology(self):
        url = self._url_from_pattern(r"^methodology/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.MethodologyView"
        assert url.name == "methodology"

    def test_core_urls_subscriptions(self):
        url = self._url_from_pattern(r"^subscriptions/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.SubscriptionsView"
        assert url.name == "subscriptions"

    def test_core_urls_disclaimer(self):
        url = self._url_from_pattern(r"^disclaimer/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.DisclaimerView"
        assert url.name == "disclaimer"

    def test_core_urls_asm_privacy(self):
        url = self._url_from_pattern(r"^asm-privacy/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ASMPrivacyView"
        assert url.name == "asm_privacy"

    def test_core_urls_terms(self):
        url = self._url_from_pattern(r"^terms/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.TermsView"
        assert url.name == "terms"

    def test_core_urls_nft_market(self):
        url = self._url_from_pattern(r"^nft/market/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.NftMarketView"
        assert url.name == "nft_market"

    def test_core_urls_desk_display(self):
        url = self._url_from_pattern(r"^how-to/desk-display/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.DeskDisplayView"
        assert url.name == "desk_display"

    def test_core_urls_export_address(self):
        url = self._url_from_pattern(r"^export/([0-9A-Za-z]{58})/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ExportView"
        assert url.name == "export_address"

    def test_core_urls_export_bundle(self):
        url = self._url_from_pattern(r"^export/([0-9A-Za-z]{40})/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.ExportView"
        assert url.name == "export_bundle"

    def test_core_urls_export_download(self):
        url = self._url_from_pattern(r"^export/download/$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.export_download"
        assert url.name == "export_download"

    def test_core_urls_bundle_name(self):
        url = self._url_from_pattern(r"^([\.\w\s-]{1,50})$")
        assert isinstance(url, URLPattern)
        assert url.lookup_str == "core.views.BundleNameView"
        assert url.name == "bundle_name"

    def test_core_urls_nft_collection_items(self):
        url = self._url_from_pattern(r"^nft-collection/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$")
        assert url.lookup_str == "core.views.NftCollectionItemsView"
        assert url.name == "nft_collection_items"

    def test_core_urls_nft_search_index(self):
        url = self._url_from_pattern(r"^nft-search/([0-9A-Za-z]{40}|[0-9A-Za-z]{58})/$")
        assert url.lookup_str == "core.views.NftSearchIndexView"
        assert url.name == "nft_search_index"

    def test_core_urls_service_worker_is_served_from_the_root(self):
        """**Root, not /static/, and this is the test that keeps it there.**

        A service worker controls only the scope it is served from, so one under
        /static/ would receive no push for the site - and it would still
        register cleanly, so nothing else would complain. The alerts widget
        would simply never be notified.
        """
        url = self._url_from_pattern(r"^alerts-service-worker\.js$")

        assert url.lookup_str == "core.views.service_worker"
        assert url.name == "alerts_service_worker"

    def test_core_urls_patterns_count(self):
        assert len(urls.urlpatterns) == 66


class RootAssetUrlTest(TestCase):
    """The browser's own root-level requests must not look like bundle names.

    `core.urls` ends in a catch-all whose regex matches `site.webmanifest` as
    readily as `Cold-storage`, and the view behind it does not merely 404: it
    queues `messages.error("Bundle name not found!")`, which waits in the
    session and lands on whatever page the reader opens next. So a browser
    fetching the manifest in the background put an error banner on a page the
    reader had done nothing wrong on.

    nginx hides this in production by aliasing the same names first
    (`deploy/roles/nginx/templates/favicon.conf`), which is why it survived:
    the only place it showed was the browser tests, as a race.
    """

    def test_root_assets_resolve_to_the_asset_view(self):
        """Each name is answered rather than read as a bundle name."""
        for asset in ROOT_ASSETS:
            with self.subTest(asset=asset):
                match = resolve(f"/{asset}")
                assert match.func is root_asset
                assert match.kwargs == {"asset": asset}

    def test_a_root_asset_redirects_into_static_and_says_nothing(self):
        """It redirects to the file, and queues no message on the way.

        The message is the half that mattered: a 404 would have been harmless.
        """
        response = self.client.get("/site.webmanifest")

        assert response.status_code == 302
        assert "site.webmanifest" in response["Location"]
        assert response["Location"] != "/site.webmanifest"
        assert list(get_messages(response.wsgi_request)) == []

    def test_the_manifest_is_named_and_its_icons_are_served(self):
        """Every icon exists, and both Django and nginx answer for it."""
        root = Path(__file__).resolve().parents[3]
        static_dir = root / "website/static"
        conf = (root / "deploy/roles/nginx/templates/favicon.conf").read_text()
        manifest = json.loads((static_dir / "site.webmanifest").read_text())

        assert manifest["name"] == manifest["short_name"] == "ASA Stats"
        assert manifest["icons"]
        for icon in manifest["icons"]:
            name = icon["src"].lstrip("/")
            with self.subTest(icon=name):
                assert (static_dir / name).is_file()
                assert name in ROOT_ASSETS
                assert f"location = /{name} {{" in conf
                assert f"/static/{name};" in conf

    def test_a_real_bundle_name_still_reaches_the_catch_all(self):
        """The new pattern is anchored, so it must not shadow ordinary names."""
        assert resolve("/Cold-storage").func is not root_asset
