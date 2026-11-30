"""Testing module for :py:mod:`core.views_consensus`."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from api import client
from core.views_consensus import MAX_ADDRESSES, ConsensusRateThrottle

ADDRESS1 = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
ADDRESS2 = "VKENBO5W2DZAZFQR45SOQO6IMWS5UMVZCHLPEACNOII7BDJTGBZKSEL4Y4"
BUNDLE = "C" * 40
VIEWS = "core.views_consensus"
ACCOUNTS = [{"address": ADDRESS1, "online": True}]


class ConsensusViewTest(TestCase):
    """The consensus line's answer, by who is asking and for what."""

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
            f"{VIEWS}.client.account_consensus", return_value={"accounts": ACCOUNTS}
        )
        self.engine = patcher.start()
        self.addCleanup(patcher.stop)

    def _sign_in(self):
        user = get_user_model().objects.create_user(
            username="cons@example.com", email="cons@example.com", password="x"
        )
        self.client.force_login(user)

    def _get(self, value):
        return self.client.get(reverse("consensus", args=[value]))

    def test_core_views_consensus_url(self):
        assert reverse("consensus", args=[BUNDLE]) == f"/consensus/{BUNDLE}/"
        assert reverse("consensus", args=[ADDRESS1]) == f"/consensus/{ADDRESS1}/"

    def test_core_views_consensus_anonymous_gets_no_proposals(self):
        response = self._get(ADDRESS1.lower())
        assert response.status_code == 200
        assert response.json() == {"accounts": ACCOUNTS, "signed_in": False}
        assert "no-cache" in response["Cache-Control"]
        self.engine.assert_called_once_with([ADDRESS1], proposals=False)
        self.check_bundle_addresses.assert_not_called()
        self.check_forbidden_addresses.assert_called_once_with(ADDRESS1)

    def test_core_views_consensus_signed_in_bundle_gets_proposals(self):
        self._sign_in()
        response = self._get(BUNDLE.lower())
        assert response.json()["signed_in"] is True
        self.engine.assert_called_once_with([ADDRESS1, ADDRESS2], proposals=True)
        self.check_bundle_addresses.assert_called_once_with(BUNDLE)

    def test_core_views_consensus_cached_per_page_and_signed_in_state(self):
        self._get(ADDRESS1)
        self._get(ADDRESS1)
        assert self.engine.call_count == 1
        self._sign_in()
        self._get(ADDRESS1)
        assert self.engine.call_count == 2

    def test_core_views_consensus_bundle_is_cut_at_the_limit(self):
        self.addresses = " ".join([ADDRESS1] * (MAX_ADDRESSES + 5))
        self._get(BUNDLE)
        assert len(self.engine.call_args.args[0]) == MAX_ADDRESSES

    def test_core_views_consensus_unknown_pages_are_404(self):
        assert self._get("A" * 58).status_code == 404
        self.addresses = None
        assert self._get(BUNDLE).status_code == 404
        self.addresses = f"{ADDRESS1} {ADDRESS2}"
        self.may_view_bundle.side_effect = lambda user, addresses: False
        response = self._get(BUNDLE)
        assert response.status_code == 404
        assert response.json() == {"error": "unknown"}
        self.engine.assert_not_called()

    def test_core_views_consensus_throttled_is_429(self):
        with mock.patch.object(ConsensusRateThrottle, "allow_request", return_value=False):
            response = self._get(ADDRESS1)
        assert response.status_code == 429
        self.engine.assert_not_called()

    def test_core_views_consensus_engine_failure_is_503_and_not_cached(self):
        for failure in (client.BackendError("down"), None):
            self.engine.side_effect = failure
            self.engine.return_value = {}
            if failure is None:
                self.engine.side_effect = None
            response = self._get(ADDRESS1)
            assert response.status_code == 503
            assert response.json() == {"error": "unavailable"}
        self.engine.side_effect = None
        self.engine.return_value = {"accounts": ACCOUNTS}
        assert self._get(ADDRESS1).status_code == 200

    def test_core_views_consensus_post_is_405(self):
        assert self.client.post(reverse("consensus", args=[ADDRESS1])).status_code == 405

    def test_core_views_consensus_throttle_scope(self):
        assert ConsensusRateThrottle.scope == "consensus"
