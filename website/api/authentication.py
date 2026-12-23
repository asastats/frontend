"""Authentication for the public API, with revocation a stateless JWT lacks.

`rest_framework_simplejwt` verifies a token by signature and expiry alone, so a
leaked credential stays valid until it expires. Comparing the token's `iat`
against `Profile.api_tokens_valid_from` and `Profile.jwt_valid_from` buys
per-account revocation for two attribute reads, on a profile this path already
loads.
"""

from datetime import datetime, timedelta, timezone

from django.utils import timezone as django_timezone
from django.utils.translation import gettext
from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

from utils.constants.users import SERVER_KEY_PREFIX

#: `Authorization: Api-Key <key>`; compared case-insensitively.
API_KEY_KEYWORD = "Api-Key"
#: `last_used` is written at most this often per key.
API_KEY_LAST_USED_EVERY = timedelta(hours=1)


class RevocableJWTAuthentication(JWTAuthentication):
    """`JWTAuthentication` that honours the profile's two cutoffs."""

    def get_user(self, validated_token):
        """Return the token's user, unless the token has been revoked.

        **Refused as authentication, not as permission.** A revoked credential
        is a caller we no longer believe is who the token says, so this is the
        401 that tells an integration to re-issue rather than the 403 that
        tells it to buy a subscription it already has.

        :param validated_token: the token simplejwt has already verified
        :type validated_token: :class:`rest_framework_simplejwt.tokens.Token`
        :var cutoffs: moments before which this account's tokens are refused
        :type cutoffs: list of :class:`datetime.datetime`
        :return: the authenticated user
        """
        user = super().get_user(validated_token)

        profile = getattr(user, "profile", None)
        cutoffs = [
            moment
            for name in ("api_tokens_valid_from", "jwt_valid_from")
            if (moment := getattr(profile, name, None)) is not None
        ]
        if not cutoffs:
            return user

        # A token that cannot say when it was issued is refused once a cutoff
        # exists. Every token simplejwt mints carries `iat`, so this is
        # unreachable - and failing closed is the safe direction, because the
        # alternative makes omitting a claim a way around revocation.
        issued = validated_token.payload.get("iat")
        if issued is None:
            raise self._revoked()

        if datetime.fromtimestamp(issued, tz=timezone.utc) < max(cutoffs):
            raise self._revoked()

        return user

    @staticmethod
    def _revoked():
        """Return the error raised for a revoked token.

        Worded for the integration reading it: the token is dead and a new one
        from the profile page will work, which is true because re-issuing
        produces an `iat` after the cutoff.
        """
        from rest_framework_simplejwt.exceptions import AuthenticationFailed

        return AuthenticationFailed(
            gettext(
                "This API token has been revoked. Issue a new one from your "
                "profile's API token page."
            ),
            code="token_revoked",
        )


class ApiKeyAuthentication(BaseAuthentication):
    """Server API keys that do not expire (#60, `core.models.ApiKey`).

    Revoked keys and unknown keys are 401; a key whose account's tier lost
    server keys is 403 and works again on renewal. See docs/logbook.md.
    """

    def authenticate(self, request):
        """Return `(user, key)` for an `Api-Key` header, else None.

        :param request: DRF request object
        :type request: :class:`rest_framework.request.Request`
        :return: tuple or None
        """
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != API_KEY_KEYWORD.lower().encode():
            return None

        if len(parts) != 2:
            raise AuthenticationFailed(
                gettext("Send the key as `Authorization: %(keyword)s <key>`.")
                % {"keyword": API_KEY_KEYWORD}
            )

        try:
            secret = parts[1].decode()
        except UnicodeDecodeError as error:
            raise self._unknown() from error

        if not secret.startswith(SERVER_KEY_PREFIX):
            raise self._unknown()

        return self.authenticate_key(secret)

    def authenticate_key(self, secret):
        """Return `(user, key)` for `secret`, or raise.

        :param secret: the full server key
        :type secret: str
        :return: tuple
        """
        from core.models import ApiKey

        try:
            key = ApiKey.objects.select_related("profile__user").get(
                key_hash=ApiKey.hashed(secret)
            )
        except ApiKey.DoesNotExist as error:
            raise self._unknown() from error

        profile = key.profile
        user = profile.user
        if user is None or not user.is_active:
            raise self._unknown()

        cutoff = profile.api_tokens_valid_from
        if cutoff is not None and key.created < cutoff:
            raise AuthenticationFailed(
                gettext(
                    "This server key has been revoked. Create a new one from your "
                    "profile's API token page."
                ),
                code="token_revoked",
            )

        if not profile.can_use_server_keys():
            raise PermissionDenied(
                gettext(
                    "Server keys come with Professional and Cluster subscriptions. "
                    "This key works again once the subscription is renewed."
                )
            )

        now = django_timezone.now()
        if key.last_used is None or now - key.last_used >= API_KEY_LAST_USED_EVERY:
            ApiKey.objects.filter(pk=key.pk).update(last_used=now)
            key.last_used = now

        return user, key

    def authenticate_header(self, request):
        """Return the `WWW-Authenticate` value for a 401.

        :param request: DRF request object
        :type request: :class:`rest_framework.request.Request`
        :return: str
        """
        return API_KEY_KEYWORD

    @staticmethod
    def _unknown():
        """Return the error raised for a key that authenticates nobody."""
        return AuthenticationFailed(
            gettext("Unknown or revoked server key."), code="token_not_valid"
        )


class ApiKeyAuthenticationScheme(OpenApiAuthenticationExtension):
    """Document `ApiKeyAuthentication` in the OpenAPI schema."""

    target_class = "api.authentication.ApiKeyAuthentication"
    name = "serverKey"

    def get_security_definition(self, auto_schema):
        """Return the scheme: the whole `Authorization` header value.

        :param auto_schema: drf-spectacular's schema generator for the view
        :return: dict
        """
        return {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": (
                f"`{API_KEY_KEYWORD} <key>`: a server key from your profile's "
                "API token page (Professional and Cluster). It does not expire."
            ),
        }


class RevocableJWTScheme(SimpleJWTScheme):
    """Document `RevocableJWTAuthentication` as the `Bearer` JWT scheme."""

    target_class = "api.authentication.RevocableJWTAuthentication"
