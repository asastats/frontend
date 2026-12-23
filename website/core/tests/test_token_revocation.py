"""Testing module for the reader's own "Revoke all tokens" on `/profile/api/`."""

from datetime import timedelta
from io import StringIO

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import ApiKey, Profile
from utils.constants.users import (
    API_TOKENS_REVOKED_MESSAGE,
    API_TOKENS_SHARED_ERROR,
    SUBSCRIPTION_TIER_PERMISSIONS,
)


@pytest.fixture(autouse=True)
def _own_counts():
    cache.clear()
    yield
    cache.clear()


def _user(username, tier="Professional"):
    """Return a user whose profile has `tier`."""
    user = User.objects.create(username=username)
    Profile.objects.filter(user=user).update(
        permission=SUBSCRIPTION_TIER_PERMISSIONS[tier]
    )
    return User.objects.get(pk=user.pk)


def _pair(user, ago=0):
    """Return the refresh and access token of a pair obtained `ago` seconds ago."""
    refresh = RefreshToken.for_user(user)
    access = refresh.access_token
    for token in (refresh, access):
        token["iat"] = int(timezone.now().timestamp()) - ago
    return str(refresh), str(access)


def _asked(header):
    """Return the API's answer to a caller with this `Authorization` header."""
    return Client().get(reverse("api_v2_settings"), HTTP_AUTHORIZATION=header)


def _refreshed(refresh):
    return Client().post(
        "/api/v2/token/refresh/", {"refresh": refresh}, content_type="application/json"
    )


@pytest.fixture
def reader(client, db):
    user = _user("revoking_reader")
    client.force_login(user)
    return user


REVOKE = "profile_api_tokens_revoke"


class TestCoreRevokeTokens:
    """What the button does to the reader's credentials."""

    def test_core_revoke_tokens_refuses_every_earlier_pair(self, client, reader):
        pairs = [_pair(reader, ago=ago) for ago in (5, 86400 * 300)]
        for _, access in pairs:
            assert _asked(f"Bearer {access}").status_code == 200

        response = client.post(reverse(REVOKE), follow=True)

        assert response.redirect_chain == [(reverse("profile_api"), 302)]
        assert str(API_TOKENS_REVOKED_MESSAGE) in response.content.decode()
        for refresh, access in pairs:
            refused = _asked(f"Bearer {access}")
            assert refused.status_code == 401
            assert refused.json()["code"] == "token_revoked"
            assert _refreshed(refresh).status_code == 401

    def test_core_revoke_tokens_accepts_a_pair_obtained_afterwards(self, client, reader):
        client.post(reverse(REVOKE))
        Profile.objects.filter(user=reader).update(
            jwt_valid_from=timezone.now() - timedelta(seconds=2)
        )
        page = client.get(reverse("profile_api"), {"refresh": "yes"})
        assert _asked(f"Bearer {page.context['access']}").status_code == 200
        assert _refreshed(page.context["refresh"]).status_code == 200

    def test_core_revoke_tokens_leaves_server_keys_alone(self, client, reader):
        _, secret = ApiKey.issue(reader.profile, "price bot")
        client.post(reverse(REVOKE))
        assert _asked(f"Api-Key {secret}").status_code == 200

    def test_core_revoke_tokens_leaves_other_accounts_alone(self, client, reader):
        other = _user("somebody_else")
        _, access = _pair(other, ago=5)
        client.post(reverse(REVOKE))
        assert _asked(f"Bearer {access}").status_code == 200
        assert Profile.objects.get(user=other).jwt_valid_from is None

    def test_core_revoke_tokens_writes_nothing_else(self, client, reader):
        before = Profile.objects.filter(user=reader).values().get()
        client.post(reverse(REVOKE))
        after = Profile.objects.filter(user=reader).values().get()
        assert {name for name in after if after[name] != before[name]} == {
            "jwt_valid_from"
        }


class TestCoreRevokeTokensRequest:
    """Who can press the button, and how."""

    def test_core_revoke_tokens_is_post_only(self, client, reader):
        assert client.get(reverse(REVOKE)).status_code == 405
        assert Profile.objects.get(user=reader).jwt_valid_from is None

    def test_core_revoke_tokens_needs_a_sign_in(self, client, db):
        response = client.post(reverse(REVOKE))
        assert response.status_code == 302
        assert "/accounts/login/" in response["Location"]

    def test_core_revoke_tokens_needs_the_pages_own_form(self, reader):
        """Another site can't press it for the reader."""
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(reader)
        assert strict.post(reverse(REVOKE)).status_code == 403
        assert Profile.objects.get(user=reader).jwt_valid_from is None

    def test_core_revoke_tokens_refuses_an_account_the_site_runs_on(
        self, client, reader, settings
    ):
        """The widgets' and the phone app's tokens would go with one click."""
        settings.API_LIVE_SHARED_TOKEN_USER_IDS = frozenset({reader.pk})
        _, access = _pair(reader, ago=5)

        response = client.post(reverse(REVOKE), follow=True)

        assert response.context["tokens_shared"] == API_TOKENS_SHARED_ERROR
        assert _asked(f"Bearer {access}").status_code == 200
        assert Profile.objects.get(user=reader).jwt_valid_from is None


class TestCoreRevokeTokensPage:
    """The token section of `/profile/api/`."""

    @pytest.mark.parametrize("tier", ("Asastatser", "Professional"))
    def test_core_revoke_tokens_page_offers_the_button(self, client, db, tier):
        client.force_login(_user(f"page_{tier}", tier))
        content = client.get(reverse("profile_api")).content.decode()
        assert f'action="{reverse(REVOKE)}"' in content
        assert '<details class="border-t' in content
        assert 'id="id_tokens_shared"' not in content

    def test_core_revoke_tokens_page_gives_a_shared_account_the_reason(
        self, client, reader, settings
    ):
        settings.API_LIVE_SHARED_TOKEN_USER_IDS = frozenset({reader.pk})
        content = client.get(reverse("profile_api")).content.decode()
        assert 'id="id_tokens_shared"' in content
        assert reverse(REVOKE) not in content

    def test_core_revoke_tokens_page_with_tokens_stays_out_of_the_browsers_cache(
        self, client, reader
    ):
        """Or "Back" shows them on a shared computer, even after signing out."""
        shown = client.get(reverse("profile_api"), {"refresh": "yes"})
        assert "no-store" in shown["Cache-Control"]
        assert "Cache-Control" not in client.get(reverse("profile_api"))

    def test_core_revoke_tokens_page_no_longer_promises_that_a_new_pair_revokes(
        self, client, reader
    ):
        """Two pairs, and the first still works: what the page says is true."""
        first = client.get(reverse("profile_api"), {"refresh": "yes"})
        second = client.get(reverse("profile_api"), {"refresh": "yes"})
        assert first.context["access"] != second.context["access"]
        assert _asked(f"Bearer {first.context['access']}").status_code == 200
        content = second.content.decode()
        assert "invalidates" not in content
        assert "doesn&#x27;t replace the tokens above" in content or (
            "doesn't replace the tokens above" in content
        )


class TestCoreRevokeApiTokensCommand:
    """The administrator's command beside the reader's own cutoff."""

    def _run(self, user, *options):
        out = StringIO()
        call_command("revoke_api_tokens", user.pk, *options, stdout=out)
        return out.getvalue()

    def test_core_revoke_api_tokens_refuses_an_unknown_account(self, reader):
        with pytest.raises(CommandError, match="no user with id"):
            call_command("revoke_api_tokens", reader.pk + 1)

    def test_core_revoke_api_tokens_refuses_an_account_without_a_profile(self, reader):
        reader.profile.delete()
        with pytest.raises(CommandError, match="has no profile"):
            call_command("revoke_api_tokens", reader.pk)

    def test_core_revoke_api_tokens_restore_with_nothing_to_restore(self, reader):
        assert "nothing to restore" in self._run(reader, "--restore")

    def test_core_revoke_api_tokens_shows_both_moments(self, client, reader):
        assert self._run(reader, "--show").count("none") == 2
        client.post(reverse(REVOKE))
        own = Profile.objects.get(user=reader).jwt_valid_from
        assert f"own cutoff {own}" in self._run(reader, "--show")

    def test_core_revoke_api_tokens_restore_keeps_the_readers_own(self, client, reader):
        _, access = _pair(reader, ago=5)
        client.post(reverse(REVOKE))
        self._run(reader)
        output = self._run(reader, "--restore")
        profile = Profile.objects.get(user=reader)
        assert profile.api_tokens_valid_from is None
        assert "Except token pairs from before" in output
        assert _asked(f"Bearer {access}").status_code == 401

    def test_core_revoke_api_tokens_restore_without_a_cutoff_of_their_own(self, reader):
        _, access = _pair(reader, ago=5)
        self._run(reader)
        assert _asked(f"Bearer {access}").status_code == 401
        assert "Except" not in self._run(reader, "--restore")
        assert _asked(f"Bearer {access}").status_code == 200
