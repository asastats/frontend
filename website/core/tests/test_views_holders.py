"""Testing module for :py:mod:`core.views_holders`."""

from datetime import UTC, datetime
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from api.client import BackendError
from core.models import BundleName
from core.views_holders import (
    QUOTA_TTL,
    HoldersRateThrottle,
    _quota_key,
    runs_left,
)
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS, TOP_HOLDERS_RUNS_PER_TIER

ADDRESS1 = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ADDRESS2 = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
ASSET = 2582590415
VIEWS = "core.views_holders"
READY = {
    "state": "ready",
    "asset_id": ASSET,
    "unit": "ASASTATS",
    "decimals": 0,
    "circulating": 1000,
    "holders": [
        {"address": ADDRESS1, "amount": 600, "wallet": 100, "liquidity": 500, "other": 0},
        {"address": ADDRESS2, "amount": 300, "wallet": 300, "liquidity": 0, "other": 0},
    ],
}


class FakeRedis:
    """The three calls the views make, kept in a dict."""

    def __init__(self):
        self.data = {}
        self.ttl = {}

    def get(self, key):
        return self.data.get(key)

    def incr(self, key):
        self.data[key] = int(self.data.get(key) or 0) + 1
        return self.data[key]

    def expire(self, key, seconds):
        self.ttl[key] = seconds


class HoldersHelpersTest(TestCase):
    """The quota key, the runs left and the tier table."""

    def test_core_views_holders_tier_table(self):
        assert TOP_HOLDERS_RUNS_PER_TIER == {"Professional": 3, "Cluster": 20}

    def test_core_views_holders_quota_key_is_per_utc_day(self):
        now = datetime(2026, 12, 1, 23, 59, tzinfo=UTC)
        assert _quota_key(7, now) == "thq:7:20261201"
        assert _quota_key(7).startswith("thq:7:")

    def test_core_views_holders_runs_left_never_below_zero(self):
        profile = mock.MagicMock(user_id=7)
        profile.top_holders_runs_limit.return_value = 3
        client = FakeRedis()
        assert runs_left(profile, client) == 3
        client.data[_quota_key(7)] = b"2"
        assert runs_left(profile, client) == 1
        client.data[_quota_key(7)] = b"5"
        assert runs_left(profile, client) == 0

    def test_core_views_holders_runs_left_default_client(self):
        profile = mock.MagicMock(user_id=7)
        profile.top_holders_runs_limit.return_value = 3
        with mock.patch(f"{VIEWS}.redis_instance", return_value=FakeRedis()):
            assert runs_left(profile) == 3

    def test_core_views_holders_throttle_scope(self):
        assert HoldersRateThrottle.scope == "holders"


class HoldersViewsTest(TestCase):
    """The page and its three JSON views, by who is asking."""

    def setUp(self):
        cache.clear()
        self.redis = FakeRedis()
        for name, kwargs in (
            ("redis_instance", {"return_value": self.redis}),
            ("asset_holders", {"return_value": READY}),
            ("queue_asset_holders", {"return_value": {"state": "queued"}}),
        ):
            patcher = mock.patch(f"{VIEWS}.{name}", **kwargs)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def _sign_in(self, tier="Professional"):
        user = get_user_model().objects.create_user(
            username="holders@example.com", email="holders@example.com", password="x"
        )
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS.get(tier, 0)
        user.profile.save()
        self.client.force_login(user)
        return user.profile

    def _get(self, asset_id=ASSET):
        return self.client.get(reverse("holders_data", args=[asset_id]))

    def _post(self, name, asset_id=ASSET):
        return self.client.post(reverse(name, args=[asset_id]))

    # # urls and page
    def test_core_views_holders_urls(self):
        assert reverse("holders", args=[ASSET]) == f"/holders/{ASSET}/"
        assert reverse("holders_data", args=[ASSET]) == f"/holders/{ASSET}/data/"
        assert reverse("holders_run", args=[ASSET]) == f"/holders/{ASSET}/run/"
        assert reverse("holders_bundle", args=[ASSET]) == f"/holders/{ASSET}/bundle/"

    def test_core_views_holders_page_is_the_same_for_everyone(self):
        response = self.client.get(reverse("holders", args=[ASSET]))
        assert response.status_code == 200
        assert response.context["asset_id"] == ASSET
        content = response.content.decode()
        assert f'data-holders="/holders/{ASSET}/data/"' in content
        assert "js/holders.js" in content
        self.asset_holders.assert_not_called()

    # # refusals shared by the JSON views
    def test_core_views_holders_anonymous_is_told_to_sign_in(self):
        for response in (
            self._get(),
            self._post("holders_run"),
            self._post("holders_bundle"),
        ):
            assert response.status_code == 200
            assert response.json() == {"signed_in": False}
        assert "no-cache" in self._get()["Cache-Control"]
        self.asset_holders.assert_not_called()

    def test_core_views_holders_lower_tiers_are_refused(self):
        self._sign_in("Asastatser")
        response = self._get()
        assert response.status_code == 403
        assert response.json() == {"error": "tier"}
        self.asset_holders.assert_not_called()

    def test_core_views_holders_algo_is_unknown(self):
        self._sign_in()
        response = self._get(0)
        assert response.status_code == 404
        assert response.json() == {"error": "unknown"}

    def test_core_views_holders_throttled(self):
        self._sign_in()
        with mock.patch.object(HoldersRateThrottle, "allow_request", return_value=False):
            response = self._get()
        assert response.status_code == 429
        assert response.json() == {"error": "throttled"}

    def test_core_views_holders_profile_less_user_is_told_to_sign_in(self):
        from core.views_holders import _profile

        assert _profile(mock.MagicMock(user=None)) is None

    # # data
    def test_core_views_holders_data_ready(self):
        self._sign_in()
        response = self._get()
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "ready"
        assert body["holders"] == READY["holders"]
        assert body["runs_left"] == 3
        assert body["csrf"]
        self.asset_holders.assert_called_once_with(ASSET)

    def test_core_views_holders_data_backend_down_is_503(self):
        self._sign_in()
        self.asset_holders.side_effect = BackendError("down")
        response = self._get()
        assert response.status_code == 503
        assert response.json() == {"error": "unavailable"}

    # # run
    def test_core_views_holders_run_ready_or_running_is_not_counted(self):
        profile = self._sign_in()
        for state in ("ready", "running"):
            self.asset_holders.return_value = {"state": state}
            response = self._post("holders_run")
            assert response.json() == {"state": state, "runs_left": 3}
        self.queue_asset_holders.assert_not_called()
        assert self.redis.get(_quota_key(profile.user_id)) is None

    def test_core_views_holders_run_new_asset_is_counted(self):
        profile = self._sign_in()
        self.asset_holders.return_value = {"state": "none"}
        response = self._post("holders_run")
        assert response.json() == {"state": "queued", "runs_left": 2}
        self.queue_asset_holders.assert_called_once_with(ASSET)
        key = _quota_key(profile.user_id)
        assert self.redis.get(key) == 1
        assert self.redis.ttl[key] == QUOTA_TTL

    def test_core_views_holders_run_lost_race_is_not_counted(self):
        profile = self._sign_in()
        self.asset_holders.return_value = {"state": "none"}
        self.queue_asset_holders.return_value = {"state": "running"}
        response = self._post("holders_run")
        assert response.json() == {"state": "running", "runs_left": 3}
        assert self.redis.get(_quota_key(profile.user_id)) is None

    def test_core_views_holders_run_past_the_allowance_is_refused(self):
        profile = self._sign_in()
        self.redis.data[_quota_key(profile.user_id)] = 3
        self.asset_holders.return_value = {"state": "none"}
        response = self._post("holders_run")
        assert response.status_code == 429
        assert response.json() == {"error": "quota", "runs_left": 0}
        self.queue_asset_holders.assert_not_called()

    def test_core_views_holders_run_backend_down_is_503(self):
        self._sign_in()
        self.asset_holders.return_value = {"state": "none"}
        self.queue_asset_holders.side_effect = BackendError("down")
        assert self._post("holders_run").status_code == 503

    def test_core_views_holders_run_get_is_not_allowed(self):
        self._sign_in()
        assert self.client.get(reverse("holders_run", args=[ASSET])).status_code == 405

    # # bundle
    def test_core_views_holders_bundle_created(self):
        profile = self._sign_in()
        response = self._post("holders_bundle")
        assert response.status_code == 200
        assert response.json() == {
            "url": f"/top-holders-{ASSET}",
            "name": f"top-holders-{ASSET}",
            "size": 2,
        }
        bundlename = BundleName.objects.get(profile=profile)
        assert bundlename.addresses == f"{ADDRESS1} {ADDRESS2}"

    def test_core_views_holders_bundle_refreshed_and_cut_at_the_size_limit(self):
        profile = self._sign_in()
        BundleName.objects.create(
            profile=profile, name=f"top-holders-{ASSET}", addresses=ADDRESS2
        )
        with mock.patch("core.models.Profile.bundle_size_limit", return_value=1):
            response = self._post("holders_bundle")
        assert response.json()["size"] == 1
        assert BundleName.objects.get(profile=profile).addresses == ADDRESS1

    def test_core_views_holders_bundle_same_addresses_under_another_name(self):
        profile = self._sign_in()
        existing = BundleName.objects.create(
            profile=profile, name="mine", addresses=f"{ADDRESS2} {ADDRESS1}"
        )
        response = self._post("holders_bundle")
        assert response.json() == {"url": "/mine", "name": "mine", "size": 2}
        assert BundleName.objects.filter(profile=profile).count() == 1
        assert existing.pk == BundleName.objects.get(profile=profile).pk

    def test_core_views_holders_bundle_no_slot_left(self):
        self._sign_in()
        with mock.patch("core.models.Profile.can_add_bundle_name", return_value=False):
            response = self._post("holders_bundle")
        assert response.status_code == 409
        assert response.json() == {"error": "slots"}

    def test_core_views_holders_bundle_not_ready(self):
        self._sign_in()
        for answer in ({"state": "running"}, {"state": "ready", "holders": []}):
            self.asset_holders.return_value = answer
            response = self._post("holders_bundle")
            assert response.status_code == 409
            assert response.json() == {"error": "not-ready"}

    def test_core_views_holders_bundle_backend_down_is_503(self):
        self._sign_in()
        self.asset_holders.side_effect = BackendError("down")
        assert self._post("holders_bundle").status_code == 503

    def test_core_views_holders_bundle_integrity_error_finds_the_saved_one(self):
        profile = self._sign_in()
        existing = BundleName.objects.create(
            profile=profile, name="mine", addresses=f"{ADDRESS1} {ADDRESS2}"
        )
        with mock.patch(f"{VIEWS}.BundleName.objects.create", side_effect=IntegrityError):
            response = self._post("holders_bundle")
        assert response.json()["name"] == existing.name
