"""Testing module for :py:mod:`core.views_optins`."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from api import client
from core.views_optins import OPTINS_MAX_ADDRESSES, OptinsRateThrottle, cached_optins

ADDRESS1 = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ADDRESS2 = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
BUNDLE = "C" * 40
VIEWS = "core.views_optins"
ROW = {
    "id": 233725850,
    "provider": "yieldly",
    "name": "Yieldly stake",
    "uints": 8,
    "byte_slices": 8,
    "minimum": 728000,
    "deleted": False,
    "action": "close",
    "why": "nothing staked and no rewards left",
}
ENGINE = {"address": ADDRESS1, "round": 1, "apps": [ROW], "minimum": 728000, "recoverable": 728000}


class OptinsViewTest(TestCase):
    """The "Applications" section's answer, by who is asking and for what."""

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
        patcher = mock.patch(f"{VIEWS}.client.account_optins", return_value=ENGINE)
        self.engine = patcher.start()
        self.addCleanup(patcher.stop)

    def _sign_in(self):
        user = get_user_model().objects.create_user(
            username="optins@example.com", email="optins@example.com", password="x"
        )
        self.client.force_login(user)

    def _get(self, value, index=0):
        return self.client.get(reverse("optins", args=[value, index]))

    def test_core_views_optins_url(self):
        assert reverse("optins", args=[BUNDLE, 3]) == f"/optins/{BUNDLE}/3/"
        assert reverse("optins", args=[ADDRESS1, 0]) == f"/optins/{ADDRESS1}/0/"

    def test_core_views_optins_anonymous_is_told_to_sign_in(self):
        response = self._get(ADDRESS1)
        assert response.status_code == 200
        assert response.json() == {"signed_in": False}
        assert "no-cache" in response["Cache-Control"]
        self.engine.assert_not_called()

    def test_core_views_optins_signed_in_address(self):
        self._sign_in()
        response = self._get(ADDRESS1.lower())
        assert response.status_code == 200
        row = {key: value for key, value in ROW.items() if key not in ("uints", "byte_slices")}
        assert response.json() == {
            "signed_in": True,
            "index": 0,
            "count": 1,
            "total_addresses": 1,
            "address": ADDRESS1,
            "apps": [row],
            "minimum": 728000,
            "recoverable": 728000,
        }
        self.engine.assert_called_once_with(ADDRESS1)
        self.check_bundle_addresses.assert_not_called()
        self.check_forbidden_addresses.assert_called_once_with(ADDRESS1)

    def test_core_views_optins_bundle_by_index(self):
        self._sign_in()
        response = self._get(BUNDLE.lower(), 1)
        body = response.json()
        assert body["index"] == 1
        assert body["count"] == 2
        assert body["address"] == ADDRESS2
        self.engine.assert_called_once_with(ADDRESS2)
        self.check_bundle_addresses.assert_called_once_with(BUNDLE)

    def test_core_views_optins_index_past_the_page_is_404(self):
        self._sign_in()
        assert self._get(BUNDLE, 2).status_code == 404
        assert self._get(ADDRESS1, 1).status_code == 404
        self.engine.assert_not_called()

    def test_core_views_optins_bundle_is_cut_at_the_limit(self):
        self._sign_in()
        self.addresses = " ".join([ADDRESS1] * (OPTINS_MAX_ADDRESSES + 5))
        body = self._get(BUNDLE).json()
        assert body["count"] == OPTINS_MAX_ADDRESSES
        assert body["total_addresses"] == OPTINS_MAX_ADDRESSES + 5
        assert self._get(BUNDLE, OPTINS_MAX_ADDRESSES).status_code == 404

    def test_core_views_optins_unknown_pages_are_404(self):
        self._sign_in()
        self.addresses = None
        assert self._get(BUNDLE).status_code == 404
        assert self._get("A" * 58).status_code == 404
        self.addresses = f"{ADDRESS1} {ADDRESS2}"
        self.may_view_bundle.side_effect = lambda user, addresses: False
        assert self._get(BUNDLE).status_code == 404
        self.engine.assert_not_called()

    def test_core_views_optins_throttled(self):
        self._sign_in()
        with mock.patch.object(OptinsRateThrottle, "allow_request", return_value=False):
            assert self._get(ADDRESS1).status_code == 429
        self.engine.assert_not_called()

    def test_core_views_optins_engine_failure_is_503(self):
        self._sign_in()
        for failure in (client.BackendError("down"), None):
            cache.clear()
            if failure:
                self.engine.side_effect = failure
            else:
                self.engine.side_effect = None
                self.engine.return_value = {"apps": None}
            assert self._get(ADDRESS1).status_code == 503

    def test_core_views_optins_engine_answer_is_cached(self):
        assert cached_optins(ADDRESS1) == ENGINE
        assert cached_optins(ADDRESS1) == ENGINE
        assert self.engine.call_count == 1
