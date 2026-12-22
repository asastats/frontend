"""Testing module for :py:mod:`api.tokens` module."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

OBTAIN = "/api/v2/token/"
REFRESH = "/api/v2/token/refresh/"
PEER = "203.0.113.7"


@pytest.fixture(autouse=True)
def _own_counts():
    cache.clear()
    yield
    cache.clear()


def _post(client, path, data, peer=PEER, sent=""):
    """Post as nginx passes it on: it appends the peer to what the client sent."""
    return client.post(
        path,
        data,
        content_type="application/json",
        HTTP_X_REAL_IP=peer,
        HTTP_X_FORWARDED_FOR=f"{sent}, {peer}" if sent else peer,
    )


def _refresh_issued(user, when):
    token = RefreshToken.for_user(user)
    token["iat"] = int(when.timestamp())
    return str(token)


@pytest.fixture
def reader(db):
    return User.objects.create_user("reader", password="correct horse")


class TestApiTokensRefresh:
    """Testing class for refreshing an API token."""

    def test_api_tokens_refresh_refuses_a_token_issued_before_the_cutoff(
        self, client, reader
    ):
        old = _refresh_issued(reader, timezone.now() - timedelta(days=30))
        assert _post(client, REFRESH, {"refresh": old}).status_code == 200
        call_command("revoke_api_tokens", reader.pk)
        returned = _post(client, REFRESH, {"refresh": old})
        assert returned.status_code == 401
        assert returned.json()["code"] == "token_revoked"

    def test_api_tokens_refresh_works_for_a_token_issued_after_the_cutoff(
        self, client, reader
    ):
        reader.profile.api_tokens_valid_from = timezone.now() - timedelta(hours=1)
        reader.profile.save()
        returned = _post(client, REFRESH, {"refresh": str(RefreshToken.for_user(reader))})
        assert returned.status_code == 200
        assert set(returned.json()) == {"access", "refresh"}

    @pytest.mark.parametrize("gone", ["deleted", "inactive"])
    def test_api_tokens_refresh_refuses_an_account_that_is_gone(
        self, client, reader, gone
    ):
        token = str(RefreshToken.for_user(reader))
        if gone == "deleted":
            reader.delete()
        else:
            User.objects.filter(pk=reader.pk).update(is_active=False)
        assert _post(client, REFRESH, {"refresh": token}).status_code == 401


class TestApiTokensLimits:
    """Testing class for the limits of the token endpoints."""

    def test_api_tokens_limit_per_address_ignores_a_made_up_header(self, client, reader):
        codes = [
            _post(
                client,
                OBTAIN,
                {"username": f"reader{number}", "password": "guess"},
                sent=f"198.51.100.{number}",
            ).status_code
            for number in range(12)
        ]
        assert codes == [401] * 10 + [429] * 2

    def test_api_tokens_limit_per_account_across_addresses(self, client, reader):
        codes = [
            _post(
                client,
                OBTAIN,
                {"username": " Reader" if number % 2 else "reader", "password": "guess"},
                peer=f"198.51.100.{number}",
            ).status_code
            for number in range(22)
        ]
        assert codes == [401] * 20 + [429] * 2

    @pytest.mark.parametrize("body", ["[]", '["username"]', '"text"', "{}"])
    def test_api_tokens_limit_leaves_a_malformed_body_to_the_serializer(
        self, client, reader, body
    ):
        assert _post(client, OBTAIN, body).status_code == 400

    def test_api_tokens_obtain_still_works(self, client, reader):
        returned = _post(
            client, OBTAIN, {"username": "reader", "password": "correct horse"}
        )
        assert returned.status_code == 200
        assert set(returned.json()) == {"access", "refresh"}
