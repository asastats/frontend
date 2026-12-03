"""Testing module for server API keys (#60): model, profile limits, page."""

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.urls import reverse

from core.models import ApiKey, Profile
from utils.constants.users import (
    SERVER_KEY_COUNT_ERROR,
    SERVER_KEY_NAME_ERROR,
    SERVER_KEY_NOT_FOUND_ERROR,
    SERVER_KEY_PREFIX,
    SERVER_KEY_REVOKED_MESSAGE,
    SERVER_KEY_SHOWN,
    SERVER_KEY_TIER_ERROR,
    SERVER_KEYS_PER_TIER,
    SUBSCRIPTION_TIER_PERMISSIONS,
)


def _user(username, tier="Professional"):
    """Return a user whose profile has `tier`."""
    user = User.objects.create(username=username)
    Profile.objects.filter(user=user).update(
        permission=SUBSCRIPTION_TIER_PERMISSIONS.get(tier, 0)
    )
    return User.objects.get(pk=user.pk)


class TestServerKeysPerTier:
    """Professional 2, Cluster 5, nobody else (user, 2026-11-30)."""

    def test_core_server_keys_per_tier_constant(self):
        assert SERVER_KEYS_PER_TIER == {"Professional": 2, "Cluster": 5}

    @pytest.mark.parametrize(
        "permission,limit",
        (
            (0, 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 5),
        ),
    )
    def test_core_server_keys_limit_and_use_follow_the_tier(self, permission, limit):
        profile = Profile(permission=permission)
        assert profile.server_keys_limit() == limit
        assert profile.can_use_server_keys() is (limit > 0)


@pytest.mark.django_db
class TestApiKeyModel:
    """Testing class for :class:`core.models.ApiKey`."""

    def test_core_apikey_issue_stores_only_the_hash(self):
        profile = _user("model_issue").profile
        key, secret = ApiKey.issue(profile, "price bot")

        assert secret.startswith(SERVER_KEY_PREFIX)
        assert len(secret) >= 40
        assert key.key_hash == ApiKey.hashed(secret) != secret
        assert len(key.key_hash) == 64
        assert key.shown == secret[:SERVER_KEY_SHOWN]
        assert key.name == "price bot"
        assert key.last_used is None
        assert secret not in {key.name, key.shown, key.key_hash}

    def test_core_apikey_issue_gives_different_secrets(self):
        profile = _user("model_two").profile
        _, first = ApiKey.issue(profile, "a")
        _, second = ApiKey.issue(profile, "b")
        assert first != second

    def test_core_apikey_hashed_is_sha256_hex(self):
        assert ApiKey.hashed("abc") == (
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        )

    def test_core_apikey_str(self):
        key, _ = ApiKey.issue(_user("model_str").profile, "bot")
        assert str(key) == f"bot ({key.shown}...)"

    def test_core_apikey_ordering_is_oldest_first(self):
        profile = _user("model_order").profile
        first, _ = ApiKey.issue(profile, "first")
        second, _ = ApiKey.issue(profile, "second")
        assert list(ApiKey.objects.filter(profile=profile)) == [first, second]

    def test_core_apikey_goes_with_the_account(self):
        user = _user("model_cascade")
        ApiKey.issue(user.profile, "bot")
        user.delete()
        assert not ApiKey.objects.exists()


@pytest.mark.django_db
class TestProfileApiPageServerKeys:
    """The "Server keys" section of `/profile/api/`."""

    def _page(self, client, tier="Professional", username="page_user"):
        user = _user(username, tier)
        client.force_login(user)
        return user

    def test_core_server_keys_page_offers_the_form_to_professional(self, client):
        self._page(client)
        response = client.get(reverse("profile_api"))
        content = response.content.decode()
        assert response.status_code == 200
        assert 'id="server-keys"' in content
        assert 'id="id_server_key_form"' in content
        assert "0 of 2" in content
        assert 'id="id_new_key"' not in content

    def test_core_server_keys_page_points_asastatser_to_subscriptions(self, client):
        self._page(client, tier="Asastatser")
        content = client.get(reverse("profile_api")).content.decode()
        assert 'id="server-keys"' in content
        assert 'id="id_server_key_form"' not in content
        assert "come with" in content
        assert reverse("subscriptions") in content

    def test_core_server_keys_page_lists_a_downgraded_readers_keys(self, client):
        """They can still revoke what they made on Professional."""
        user = self._page(client, tier="Asastatser")
        key, secret = ApiKey.issue(user.profile, "old bot")
        content = client.get(reverse("profile_api")).content.decode()
        assert "old bot" in content
        assert reverse("profile_api_key_revoke", args=[key.pk]) in content
        assert secret not in content

    def test_core_server_keys_create_shows_the_secret_once(self, client):
        user = self._page(client)
        response = client.post(reverse("profile_api"), {"name": "  price bot  "})
        content = response.content.decode()
        key = ApiKey.objects.get(profile=user.profile)

        assert response.status_code == 200
        assert "no-store" in response["Cache-Control"]
        assert key.name == "price bot"
        assert 'id="id_new_key"' in content
        secret = content.split('id="id_new_key">')[1].split("<")[0]
        assert ApiKey.hashed(secret) == key.key_hash
        assert "1 of 2" in content

        later = client.get(reverse("profile_api")).content.decode()
        assert secret not in later
        assert key.shown in later

    def test_core_server_keys_create_cuts_a_long_name(self, client):
        user = self._page(client)
        client.post(reverse("profile_api"), {"name": "x" * 80})
        assert ApiKey.objects.get(profile=user.profile).name == "x" * 50

    def test_core_server_keys_create_needs_a_name(self, client):
        user = self._page(client)
        response = client.post(reverse("profile_api"), {"name": "   "}, follow=True)
        assert str(SERVER_KEY_NAME_ERROR) in response.content.decode()
        assert not ApiKey.objects.filter(profile=user.profile).exists()

    def test_core_server_keys_create_stops_at_the_limit(self, client):
        user = self._page(client)
        ApiKey.issue(user.profile, "a")
        ApiKey.issue(user.profile, "b")
        page = client.get(reverse("profile_api")).content.decode()
        assert 'id="id_server_key_form"' not in page
        assert "You hold all 2 keys" in page

        response = client.post(reverse("profile_api"), {"name": "c"}, follow=True)
        assert SERVER_KEY_COUNT_ERROR % {"limit": 2} in response.content.decode()
        assert ApiKey.objects.filter(profile=user.profile).count() == 2

    def test_core_server_keys_cluster_holds_five(self, client):
        user = self._page(client, tier="Cluster")
        for index in range(6):
            client.post(reverse("profile_api"), {"name": f"k{index}"})
        assert ApiKey.objects.filter(profile=user.profile).count() == 5

    def test_core_server_keys_create_refused_below_professional(self, client):
        user = self._page(client, tier="Asastatser")
        response = client.post(reverse("profile_api"), {"name": "bot"}, follow=True)
        assert str(SERVER_KEY_TIER_ERROR) in response.content.decode()
        assert not ApiKey.objects.filter(profile=user.profile).exists()

    def test_core_server_keys_create_redirects_below_asastatser(self, client):
        user = self._page(client, tier="Intro")
        response = client.post(reverse("profile_api"), {"name": "bot"})
        assert response.status_code == 302
        assert not ApiKey.objects.filter(profile=user.profile).exists()

    def test_core_server_keys_revoke_deletes_the_key(self, client):
        user = self._page(client)
        key, _ = ApiKey.issue(user.profile, "bot")
        other, _ = ApiKey.issue(user.profile, "keep")
        response = client.post(
            reverse("profile_api_key_revoke", args=[key.pk]), follow=True
        )
        assert str(SERVER_KEY_REVOKED_MESSAGE) in response.content.decode()
        assert list(ApiKey.objects.filter(profile=user.profile)) == [other]

    def test_core_server_keys_revoke_leaves_other_accounts_keys(self, client):
        owner = _user("page_owner")
        key, _ = ApiKey.issue(owner.profile, "theirs")
        self._page(client)
        response = client.post(
            reverse("profile_api_key_revoke", args=[key.pk]), follow=True
        )
        assert str(SERVER_KEY_NOT_FOUND_ERROR) in response.content.decode()
        assert ApiKey.objects.filter(pk=key.pk).exists()

    def test_core_server_keys_revoke_is_post_only(self, client):
        user = self._page(client)
        key, _ = ApiKey.issue(user.profile, "bot")
        response = client.get(reverse("profile_api_key_revoke", args=[key.pk]))
        assert response.status_code == 405
        assert ApiKey.objects.filter(pk=key.pk).exists()

    def test_core_server_keys_revoke_needs_a_sign_in(self, client):
        key, _ = ApiKey.issue(_user("page_anon").profile, "bot")
        response = client.post(reverse("profile_api_key_revoke", args=[key.pk]))
        assert response.status_code == 302
        assert "/accounts/login/" in response["Location"]
        assert ApiKey.objects.filter(pk=key.pk).exists()


@pytest.mark.django_db
class TestServerKeyOnTheApi:
    """A key reaches a real `/api/v2/` endpoint, and the schema names it."""

    def test_core_server_keys_settings_endpoint_serves_a_key(self, client):
        _, secret = ApiKey.issue(_user("api_ok").profile, "bot")
        response = client.get(
            reverse("api_v2_settings"), HTTP_AUTHORIZATION=f"Api-Key {secret}"
        )
        assert response.status_code == 200

    def test_core_server_keys_settings_endpoint_403_after_downgrade(self, client):
        user = _user("api_down")
        _, secret = ApiKey.issue(user.profile, "bot")
        Profile.objects.filter(user=user).update(
            permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        )
        response = client.get(
            reverse("api_v2_settings"), HTTP_AUTHORIZATION=f"Api-Key {secret}"
        )
        assert response.status_code == 403
        assert "renewed" in response.json()["detail"]

    def test_core_server_keys_settings_endpoint_401_after_revoke(self, client):
        user = _user("api_revoked")
        key, secret = ApiKey.issue(user.profile, "bot")
        client.force_login(user)
        client.post(reverse("profile_api_key_revoke", args=[key.pk]))
        client.logout()
        response = client.get(
            reverse("api_v2_settings"), HTTP_AUTHORIZATION=f"Api-Key {secret}"
        )
        assert response.status_code == 401

    def test_core_server_keys_settings_endpoint_401_for_a_used_then_revoked_key(
        self, client
    ):
        cache.clear()
        user = _user("api_used_revoked")
        key, secret = ApiKey.issue(user.profile, "bot")
        header = {"HTTP_AUTHORIZATION": f"Api-Key {secret}"}
        assert client.get(reverse("api_v2_settings"), **header).status_code == 200
        client.force_login(user)
        client.post(reverse("profile_api_key_revoke", args=[key.pk]))
        client.logout()
        assert client.get(reverse("api_v2_settings"), **header).status_code == 401

    def test_core_server_keys_schema_lists_the_server_key_scheme(self, client):
        response = client.get(reverse("api_schema"), {"format": "json"})
        assert response.status_code == 200
        schemes = response.json()["components"]["securitySchemes"]
        assert schemes["serverKey"]["name"] == "Authorization"
        assert "jwtAuth" in schemes
