"""Testing module for :py:mod:`core.views_wallets`."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from api.client import BackendError
from core.views_wallets import (
    BY_WALLET_MAX_ADDRESSES,
    ByWalletRateThrottle,
    wallet_assets,
)
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

ADDRESS1 = "A" * 58
ADDRESS2 = "B" * 58
BUNDLE = "C" * 40
VIEWS = "core.views_wallets"


class BundleWalletViewTest(TestCase):
    """One address's total, by who is asking and what is asked."""

    def setUp(self):
        cache.clear()
        self.addresses = f"{ADDRESS1} {ADDRESS2}"
        for name, value in (
            ("check_bundle_addresses", lambda bundle: self.addresses),
            ("may_view_bundle", lambda user, addresses: True),
            ("check_forbidden_addresses", lambda value: None),
        ):
            patcher = mock.patch(f"{VIEWS}.{name}", side_effect=value)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        patcher = mock.patch(
            f"{VIEWS}.fetch_and_serialize_account",
            return_value={"total": {"total": "12.5", "nft": "1"}},
        )
        self.fetch = patcher.start()
        self.addCleanup(patcher.stop)

    def _url(self, index=0, bundle=BUNDLE):
        return reverse("bundle_wallet", args=[bundle, index])

    def _sign_in(self, permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]):
        user = get_user_model().objects.create_user(
            username="wallets@example.com", email="wallets@example.com", password="x"
        )
        user.profile.permission = permission
        user.profile.save()
        self.client.force_login(user)
        return user

    def test_core_views_wallets_url_takes_a_bundle_hash_and_index(self):
        assert self._url(3) == f"/{BUNDLE}/wallets/3/"

    def test_core_views_wallets_anonymous_is_refused(self):
        response = self.client.get(self._url())
        assert response.status_code == 403
        assert response.json() == {"error": "tier"}
        self.fetch.assert_not_called()

    def test_core_views_wallets_below_asastatser_is_refused(self):
        self._sign_in(SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] - 1)
        assert self.client.get(self._url()).status_code == 403
        self.fetch.assert_not_called()

    def test_core_views_wallets_returns_one_address_total(self):
        user = self._sign_in()
        response = self.client.get(self._url(1, BUNDLE.lower()))
        assert response.status_code == 200
        assert response.json() == {
            "index": 1,
            "count": 2,
            "total_addresses": 2,
            "address": ADDRESS2,
            "total": "12.5",
        }
        assert "no-cache" in response["Cache-Control"]
        self.check_bundle_addresses.assert_called_once_with(BUNDLE)
        self.check_forbidden_addresses.assert_called_once_with(self.addresses)
        self.fetch.assert_called_once_with(
            ADDRESS2,
            ADDRESS2,
            light=True,
            permission=user.profile.permission,
            direct=False,
        )

    def test_core_views_wallets_passes_the_readers_direct_pricing(self):
        user = self._sign_in()
        user.profile.direct_prices = True
        user.profile.save()
        self.client.get(self._url())
        assert self.fetch.call_args.kwargs["direct"] is True

    def test_core_views_wallets_assets_for_the_by_address_table(self):
        self._sign_in()
        self.fetch.return_value = {
            "total": {"total": "12.5", "nft": "1"},
            "asaitems": [
                {
                    "asset": {"id": 0, "unit": "ALGO", "name": "Algo", "decimals": 6},
                    "amount": 169514449,
                    "value": "169.514449",
                }
            ],
        }
        body = self.client.get(self._url() + "?assets=1").json()
        assert body["assets"] == [
            {
                "id": 0,
                "unit": "ALGO",
                "name": "Algo",
                "decimals": 6,
                "amount": 169514449,
                "value": "169.514449",
            }
        ]
        assert body["nft"] == "1"
        assert "assets" not in self.client.get(self._url()).json()

    def test_core_views_wallets_assets_tolerate_missing_fields(self):
        assert wallet_assets(None) == []
        assert wallet_assets({"asaitems": [{}]}) == [
            {"id": None, "unit": "", "name": "", "decimals": 0, "amount": 0, "value": "0"}
        ]

    def test_core_views_wallets_missing_total_is_zero(self):
        self._sign_in()
        self.fetch.return_value = {}
        assert self.client.get(self._url()).json()["total"] == "0"

    def test_core_views_wallets_unknown_bundle_is_404(self):
        self._sign_in()
        self.addresses = ""
        assert self.client.get(self._url()).status_code == 404

    def test_core_views_wallets_bundle_not_viewable_is_404(self):
        self._sign_in()
        self.may_view_bundle.side_effect = lambda user, addresses: False
        assert self.client.get(self._url()).status_code == 404
        self.fetch.assert_not_called()

    def test_core_views_wallets_index_past_the_bundle_is_404(self):
        self._sign_in()
        response = self.client.get(self._url(2))
        assert response.status_code == 404
        assert response.json() == {"error": "index"}

    def test_core_views_wallets_caps_the_addresses(self):
        self._sign_in()
        self.addresses = " ".join(
            f"{index:058d}" for index in range(BY_WALLET_MAX_ADDRESSES + 5)
        )
        body = self.client.get(self._url(0)).json()
        assert body["count"] == BY_WALLET_MAX_ADDRESSES
        assert body["total_addresses"] == BY_WALLET_MAX_ADDRESSES + 5
        assert self.client.get(self._url(BY_WALLET_MAX_ADDRESSES)).status_code == 404

    def test_core_views_wallets_backend_error_is_503(self):
        self._sign_in()
        self.fetch.side_effect = BackendError("down")
        response = self.client.get(self._url())
        assert response.status_code == 503
        assert response.json() == {"error": "backend"}

    def test_core_views_wallets_throttled_is_429(self):
        self._sign_in()
        with mock.patch.object(ByWalletRateThrottle, "allow_request", return_value=False):
            response = self.client.get(self._url())
        assert response.status_code == 429
        self.fetch.assert_not_called()

    def test_core_views_wallets_throttle_rate_is_configured(self):
        assert ByWalletRateThrottle().rate == "60/min"
