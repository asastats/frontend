"""Testing module for :py:mod:`api.authentication`.

A revocation that does not revoke is worse than none, because it would be
trusted. So each test below states which direction it closes, and the pair
"revoked is refused" / "re-issued is accepted" is the one that matters: a
mechanism that refused everything would pass the first alone.
"""

from datetime import datetime, timedelta, timezone

import pytest
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import AccessToken

from api.authentication import RevocableJWTAuthentication


class _Profile:
    """The two attributes the authentication class reads."""

    def __init__(self, cutoff=None, own=None):
        self.api_tokens_valid_from = cutoff
        self.jwt_valid_from = own


class _User:
    """A user with - or without - a profile."""

    pk = 7

    def __init__(self, profile=None):
        if profile is not None:
            self.profile = profile


def _token(issued_at=None):
    """Return a token carrying `issued_at` as its `iat`."""
    token = AccessToken()
    token["user_id"] = _User.pk
    if issued_at is not None:
        token.payload["iat"] = int(issued_at.timestamp())
    return token


@pytest.fixture
def auth(mocker):
    """Return the class with simplejwt's own user lookup stubbed out.

    `super().get_user` is the library's business - user exists, user is active
    - and is covered by its own suite. What is under test is the layer added
    on top of it.
    """
    instance = RevocableJWTAuthentication()
    mocker.patch(
        "api.authentication.JWTAuthentication.get_user",
        side_effect=lambda token: instance._user,
    )
    return instance


class TestRevocableJWTAuthentication:
    """Revocation by `iat`, in both directions."""

    def test_api_authentication_accepts_a_token_when_nothing_is_revoked(self, auth):
        """The overwhelmingly common case must cost nothing and change nothing."""
        auth._user = _User(_Profile(cutoff=None))

        assert auth.get_user(_token(datetime.now(timezone.utc))) is auth._user

    def test_api_authentication_refuses_a_token_issued_before_the_cutoff(self, auth):
        """**The point of the mechanism.**

        A leaked credential stays signature-valid until it expires, and the
        only other kill switch - rotating `SIMPLE_JWT_KEY` - would take
        `WIDGETS_API_TOKEN` and the published mobile app's token with it.
        """
        now = datetime.now(timezone.utc)
        auth._user = _User(_Profile(cutoff=now))

        with pytest.raises(AuthenticationFailed) as raised:
            auth.get_user(_token(now - timedelta(seconds=1)))

        # simplejwt renders `detail` and `code` as a dict, which is also the
        # body an integration receives - so this pins the wire shape, not just
        # that something was raised.
        assert raised.value.detail["code"] == "token_revoked"
        assert "revoked" in str(raised.value.detail["detail"])

    def test_api_authentication_accepts_a_token_issued_after_the_cutoff(self, auth):
        """**The other direction, and the one that makes this recoverable.**

        Re-issuing from the profile API page produces an `iat` after the
        cutoff, so the account holder fixes their own integration without us.
        Without this test, refusing everything would look like success.
        """
        now = datetime.now(timezone.utc)
        auth._user = _User(_Profile(cutoff=now))

        assert auth.get_user(_token(now + timedelta(seconds=1))) is auth._user

    @pytest.mark.parametrize("cutoff,own", ((None, 0), (-60, 0), (0, -60), (0, 0)))
    def test_api_authentication_the_later_of_the_two_cutoffs_counts(
        self, auth, cutoff, own
    ):
        """The reader's own button and the administrator's command, in any order."""
        now = datetime.now(timezone.utc)
        auth._user = _User(
            _Profile(
                *(
                    None if seconds is None else now + timedelta(seconds=seconds)
                    for seconds in (cutoff, own)
                )
            )
        )

        with pytest.raises(AuthenticationFailed):
            auth.get_user(_token(now - timedelta(seconds=1)))
        assert auth.get_user(_token(now + timedelta(seconds=1))) is auth._user

    def test_api_authentication_refuses_a_token_with_no_issued_at(self, auth):
        """Fails closed, because the alternative is a way around revocation.

        Every token simplejwt mints carries `iat`, so this is unreachable in
        practice - which is exactly why the direction it fails in should be
        pinned rather than left to whoever edits this next.
        """
        now = datetime.now(timezone.utc)
        auth._user = _User(_Profile(cutoff=now))
        token = _token()
        token.payload.pop("iat", None)

        with pytest.raises(AuthenticationFailed):
            auth.get_user(token)

    def test_api_authentication_survives_a_user_with_no_profile(self, auth):
        """A broken account must not turn into a 500 in the auth layer.

        `CanAccessApiPermission` already refuses a profile-less user on its own
        terms; this layer only has to not raise first.
        """
        auth._user = _User(profile=None)

        assert auth.get_user(_token(datetime.now(timezone.utc))) is auth._user


# # server keys (#60)
def _keyed_user(username, tier="Professional"):
    """Return a user whose profile has `tier`, and a server key's secret."""
    from django.contrib.auth.models import User

    from core.models import ApiKey, Profile
    from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

    user = User.objects.create(username=username)
    Profile.objects.filter(user=user).update(
        permission=SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
    )
    key, secret = ApiKey.issue(Profile.objects.get(user=user), "bot")
    if tier != "Professional":
        permission = SUBSCRIPTION_TIER_PERMISSIONS.get(tier, 0)
        Profile.objects.filter(user=user).update(permission=permission)
    return user, key, secret


def _keyed_request(header):
    """Return a DRF request carrying `header` as its Authorization."""
    from rest_framework.request import Request
    from rest_framework.test import APIRequestFactory

    kwargs = {"HTTP_AUTHORIZATION": header} if header is not None else {}
    return Request(APIRequestFactory().get("/api/v2/asas/", **kwargs))


class TestApiKeyAuthentication:
    """Testing class for :class:`api.authentication.ApiKeyAuthentication`."""

    def test_api_authentication_apikey_is_a_default_authentication_class(self):
        from django.conf import settings

        classes = settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
        assert classes[0] == "api.authentication.RevocableJWTAuthentication"
        assert "api.authentication.ApiKeyAuthentication" in classes

    @pytest.mark.parametrize("header", (None, "", "Bearer abc.def.ghi", "Basic eA=="))
    def test_api_authentication_apikey_leaves_other_headers_alone(self, header):
        from api.authentication import ApiKeyAuthentication

        assert ApiKeyAuthentication().authenticate(_keyed_request(header)) is None

    @pytest.mark.parametrize("header", ("Api-Key", "Api-Key a b"))
    def test_api_authentication_apikey_refuses_a_malformed_header(self, header):
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication

        with pytest.raises(Failed, match="Authorization: Api-Key <key>"):
            ApiKeyAuthentication().authenticate(_keyed_request(header))

    def test_api_authentication_apikey_refuses_undecodable_bytes(self, mocker):
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication

        mocker.patch(
            "api.authentication.get_authorization_header",
            return_value=b"Api-Key \xff\xfe",
        )
        with pytest.raises(Failed, match="Unknown or revoked"):
            ApiKeyAuthentication().authenticate(_keyed_request(None))

    def test_api_authentication_apikey_refuses_a_key_without_the_prefix(self):
        """Refused before any database read."""
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication

        with pytest.raises(Failed, match="Unknown or revoked"):
            ApiKeyAuthentication().authenticate(_keyed_request("Api-Key xyz"))

    @pytest.mark.django_db
    def test_api_authentication_apikey_refuses_an_unknown_key(self):
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication

        with pytest.raises(Failed, match="Unknown or revoked"):
            ApiKeyAuthentication().authenticate(_keyed_request("Api-Key asak_nope"))

    @pytest.mark.django_db
    def test_api_authentication_apikey_accepts_a_valid_key(self):
        from api.authentication import ApiKeyAuthentication

        user, key, secret = _keyed_user("keyed_ok")
        result_user, result_key = ApiKeyAuthentication().authenticate(
            _keyed_request(f"Api-Key {secret}")
        )
        assert result_user == user
        assert result_key == key
        assert result_user.profile.can_use_server_keys()

    @pytest.mark.django_db
    def test_api_authentication_apikey_keyword_is_case_insensitive(self):
        from api.authentication import ApiKeyAuthentication

        user, _, secret = _keyed_user("keyed_case")
        result_user, _ = ApiKeyAuthentication().authenticate(
            _keyed_request(f"api-key {secret}")
        )
        assert result_user == user

    @pytest.mark.django_db
    def test_api_authentication_apikey_refuses_an_inactive_user(self):
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication

        user, _, secret = _keyed_user("keyed_inactive")
        user.is_active = False
        user.save()
        with pytest.raises(Failed, match="Unknown or revoked"):
            ApiKeyAuthentication().authenticate(_keyed_request(f"Api-Key {secret}"))

    @pytest.mark.django_db
    def test_api_authentication_apikey_refuses_a_key_older_than_the_cutoff(self):
        """`revoke_api_tokens` kills server keys too ..."""
        from rest_framework.exceptions import AuthenticationFailed as Failed

        from api.authentication import ApiKeyAuthentication
        from core.models import Profile

        user, key, secret = _keyed_user("keyed_cutoff")
        Profile.objects.filter(user=user).update(
            api_tokens_valid_from=key.created + timedelta(seconds=1)
        )
        with pytest.raises(Failed, match="has been revoked"):
            ApiKeyAuthentication().authenticate(_keyed_request(f"Api-Key {secret}"))

    @pytest.mark.django_db
    def test_api_authentication_apikey_accepts_a_key_newer_than_the_cutoff(self):
        """... and a key created after it works, so the holder recovers alone."""
        from api.authentication import ApiKeyAuthentication
        from core.models import Profile

        user, key, secret = _keyed_user("keyed_after")
        Profile.objects.filter(user=user).update(
            api_tokens_valid_from=key.created - timedelta(seconds=1)
        )
        result_user, _ = ApiKeyAuthentication().authenticate(
            _keyed_request(f"Api-Key {secret}")
        )
        assert result_user == user

    @pytest.mark.django_db
    @pytest.mark.parametrize("tier", ("Trial", "Intro", "Asastatser"))
    def test_api_authentication_apikey_is_forbidden_below_professional(self, tier):
        """403, not 401: the key stays valid for when the subscription renews."""
        from rest_framework.exceptions import PermissionDenied

        from api.authentication import ApiKeyAuthentication
        from core.models import ApiKey

        _, key, secret = _keyed_user(f"keyed_{tier}", tier=tier)
        with pytest.raises(PermissionDenied, match="renewed"):
            ApiKeyAuthentication().authenticate(_keyed_request(f"Api-Key {secret}"))
        assert ApiKey.objects.filter(pk=key.pk).exists()

    @pytest.mark.django_db
    def test_api_authentication_apikey_records_last_used_at_most_hourly(self, mocker):
        from django.utils import timezone as dj_timezone

        from api.authentication import ApiKeyAuthentication
        from core.models import ApiKey

        _, key, secret = _keyed_user("keyed_used")
        start = dj_timezone.now()
        now = mocker.patch("api.authentication.django_timezone.now")
        auth = ApiKeyAuthentication()
        request = _keyed_request(f"Api-Key {secret}")

        now.return_value = start
        auth.authenticate(request)
        assert ApiKey.objects.get(pk=key.pk).last_used == start

        now.return_value = start + timedelta(minutes=59)
        auth.authenticate(request)
        assert ApiKey.objects.get(pk=key.pk).last_used == start

        now.return_value = start + timedelta(hours=1)
        auth.authenticate(request)
        assert ApiKey.objects.get(pk=key.pk).last_used == start + timedelta(hours=1)

    def test_api_authentication_apikey_authenticate_header(self):
        from api.authentication import ApiKeyAuthentication

        assert ApiKeyAuthentication().authenticate_header(None) == "Api-Key"

    def test_api_authentication_apikey_schema_names_the_header(self):
        from api.authentication import ApiKeyAuthenticationScheme

        definition = ApiKeyAuthenticationScheme(None).get_security_definition(None)
        assert definition["type"] == "apiKey"
        assert definition["in"] == "header"
        assert definition["name"] == "Authorization"
        assert "Api-Key" in definition["description"]


class TestApiKeyThroughAView:
    """The default classes answer a real DRF view with the right status."""

    @staticmethod
    def _view():
        from rest_framework.response import Response
        from rest_framework.views import APIView

        class _Echo(APIView):
            def get(self, request):
                return Response({"user": request.user.username})

        return _Echo.as_view()

    @staticmethod
    def _get(header):
        from rest_framework.test import APIRequestFactory

        return APIRequestFactory().get("/x/", HTTP_AUTHORIZATION=header)

    @pytest.mark.django_db
    def test_api_authentication_apikey_view_serves_a_valid_key(self):
        _, _, secret = _keyed_user("view_ok")
        response = self._view()(self._get(f"Api-Key {secret}"))
        assert response.status_code == 200
        assert response.data == {"user": "view_ok"}

    @pytest.mark.django_db
    def test_api_authentication_apikey_view_401_for_an_unknown_key(self):
        response = self._view()(self._get("Api-Key asak_unknown"))
        assert response.status_code == 401

    @pytest.mark.django_db
    def test_api_authentication_apikey_view_403_after_a_downgrade(self):
        _, _, secret = _keyed_user("view_down", tier="Asastatser")
        response = self._view()(self._get(f"Api-Key {secret}"))
        assert response.status_code == 403
