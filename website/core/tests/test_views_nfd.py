"""Testing module for :py:mod:`core.views_nfd`."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.views_nfd import NfdNamesRateThrottle
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

ADDRESS1 = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ADDRESS2 = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
BUNDLE = "C" * 40
VIEWS = "core.views_nfd"


class NfdNamesViewTest(TestCase):
    """The names, by who is asking and for what."""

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
            f"{VIEWS}.primary_names", return_value={ADDRESS2: "asastats.algo"}
        )
        self.names = patcher.start()
        self.addCleanup(patcher.stop)

    def _sign_in(self, permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]):
        user = get_user_model().objects.create_user(
            username="nfd@example.com", email="nfd@example.com", password="x"
        )
        user.profile.permission = permission
        user.profile.save()
        self.client.force_login(user)

    def _get(self, value):
        return self.client.get(reverse("nfd_names", args=[value]))

    def test_core_views_nfd_url(self):
        assert reverse("nfd_names", args=[BUNDLE]) == f"/{BUNDLE}/nfd/"
        assert reverse("nfd_names", args=[ADDRESS1]) == f"/{ADDRESS1}/nfd/"

    def test_core_views_nfd_anonymous_and_below_asastatser_are_refused(self):
        assert self._get(BUNDLE).status_code == 403
        self._sign_in(SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] - 1)
        response = self._get(BUNDLE)
        assert response.status_code == 403
        assert response.json() == {"error": "tier"}
        self.names.assert_not_called()

    def test_core_views_nfd_bundle_names(self):
        self._sign_in()
        response = self._get(BUNDLE.lower())
        assert response.status_code == 200
        assert response.json() == {"names": {ADDRESS2: "asastats.algo"}}
        assert "no-cache" in response["Cache-Control"]
        self.check_bundle_addresses.assert_called_once_with(BUNDLE)
        self.names.assert_called_once_with([ADDRESS1, ADDRESS2])

    def test_core_views_nfd_single_address(self):
        self._sign_in()
        assert self._get(ADDRESS1.lower()).status_code == 200
        self.names.assert_called_once_with([ADDRESS1])
        self.check_bundle_addresses.assert_not_called()
        self.may_view_bundle.assert_not_called()
        self.check_forbidden_addresses.assert_called_once_with(ADDRESS1)

    def test_core_views_nfd_invalid_address_is_404(self):
        self._sign_in()
        assert self._get("A" * 58).status_code == 404
        self.names.assert_not_called()

    def test_core_views_nfd_unknown_or_hidden_bundle_is_404(self):
        self._sign_in()
        self.addresses = ""
        assert self._get(BUNDLE).status_code == 404
        self.addresses = f"{ADDRESS1} {ADDRESS2}"
        self.may_view_bundle.side_effect = lambda user, addresses: False
        assert self._get(BUNDLE).status_code == 404
        self.names.assert_not_called()

    def test_core_views_nfd_throttled_is_429(self):
        self._sign_in()
        with mock.patch.object(
            NfdNamesRateThrottle, "allow_request", return_value=False
        ):
            assert self._get(BUNDLE).status_code == 429
        self.names.assert_not_called()

    def test_core_views_nfd_throttle_rate_is_configured(self):
        assert NfdNamesRateThrottle().rate == "30/min"
