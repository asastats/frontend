"""Testing module for :py:mod:`core.views_staking`."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from api import client
from core.views_staking import MAX_LP_TOKENS, IdleFarmsRateThrottle, lp_ids

VIEWS = "core.views_staking"
PACT = {"provider": "Pact", "name": "Pact farm", "kind": "farm", "app_id": 1, "url": "u"}


def test_core_views_staking_lp_ids_distinct_in_order():
    assert lp_ids("5,3,5") == [5, 3]


def test_core_views_staking_lp_ids_refuses_bad_values():
    for value in ("", ",", "a", "0", "-1", "1,x", str(2**64)):
        assert lp_ids(value) is None, value
    assert lp_ids(",".join(str(i) for i in range(1, MAX_LP_TOKENS + 2))) is None
    assert len(lp_ids(",".join(str(i) for i in range(1, MAX_LP_TOKENS + 1)))) == MAX_LP_TOKENS


class IdleFarmsViewTest(TestCase):
    """The idle badge's answer, by who is asking and for what."""

    def setUp(self):
        cache.clear()
        patcher = mock.patch(
            f"{VIEWS}.cached_staking",
            side_effect=lambda lp: {"asset_id": lp, "options": [PACT] if lp == 7 else []},
        )
        self.staking = patcher.start()
        self.addCleanup(patcher.stop)

    def _sign_in(self):
        user = get_user_model().objects.create_user(
            username="idle@example.com", email="idle@example.com", password="x"
        )
        self.client.force_login(user)

    def _get(self, lp="7,8"):
        return self.client.get(reverse("idle_farms"), {"lp": lp})

    def test_core_views_staking_url(self):
        assert reverse("idle_farms") == "/staking/idle/"

    def test_core_views_staking_anonymous_is_refused(self):
        response = self._get()
        assert response.status_code == 403
        assert response.json() == {"error": "account"}
        self.staking.assert_not_called()

    def test_core_views_staking_any_account_gets_the_farmable_ids(self):
        self._sign_in()
        response = self._get()
        assert response.status_code == 200
        assert response.json() == {"farmable": [7]}
        assert "no-cache" in response["Cache-Control"]
        assert [call.args[0] for call in self.staking.call_args_list] == [7, 8]

    def test_core_views_staking_bad_lp_is_400(self):
        self._sign_in()
        response = self._get("7,abc")
        assert response.status_code == 400
        assert response.json() == {"error": "lp"}
        assert self.client.get(reverse("idle_farms")).status_code == 400
        self.staking.assert_not_called()

    def test_core_views_staking_throttled_is_429(self):
        self._sign_in()
        with mock.patch.object(IdleFarmsRateThrottle, "allow_request", return_value=False):
            response = self._get()
        assert response.status_code == 429
        assert response.json() == {"error": "throttled"}
        self.staking.assert_not_called()

    def test_core_views_staking_engine_failure_is_503(self):
        self._sign_in()
        self.staking.side_effect = client.BackendError("down")
        response = self._get()
        assert response.status_code == 503
        assert response.json() == {"error": "unavailable"}

    def test_core_views_staking_post_is_405(self):
        self._sign_in()
        assert self.client.post(reverse("idle_farms")).status_code == 405

    def test_core_views_staking_throttle_scope(self):
        assert IdleFarmsRateThrottle.scope == "idlefarms"
