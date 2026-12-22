"""The API's token endpoints: revocation reaches refresh tokens, and guessing is limited.

See docs/logbook.md.
"""

import hashlib

from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt import views
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from api.authentication import RevocableJWTAuthentication
from api.vestige import VestigeRateThrottle


class TokenRateThrottle(VestigeRateThrottle):
    """Per-IP throttle of both token endpoints."""

    scope = "token"


class TokenAccountRateThrottle(SimpleRateThrottle):
    """Per-account throttle, for guesses that come from many addresses.

    :var TokenAccountRateThrottle.scope: throttle scope key for the rate lookup
    :type TokenAccountRateThrottle.scope: str
    """

    scope = "token-account"

    def get_cache_key(self, request, view):
        """Return the cache key of the account named in the request.

        :param request: incoming DRF request
        :type request: :class:`rest_framework.request.Request`
        :param view: view being throttled
        :type view: :class:`rest_framework.views.APIView`
        :var name: username as sent
        :type name: str
        :return: str or None
        """
        # A JSON body may be a list; the serializer refuses it with a 400
        name = request.data.get("username") if hasattr(request.data, "get") else None
        if not name:
            return None

        # Hashed: names are personal and may hold anything a cache key can't
        ident = hashlib.sha256(str(name).strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}


class RevocableTokenRefreshSerializer(TokenRefreshSerializer):
    """`TokenRefreshSerializer` that honours `Profile.api_tokens_valid_from`."""

    def validate(self, attrs):
        """Refuse a deleted account's token and one issued before the account's cutoff.

        :param attrs: request's fields
        :type attrs: dict
        :return: dict
        """
        RevocableJWTAuthentication().get_user(self.token_class(attrs["refresh"]))
        return super().validate(attrs)


class TokenObtainPairView(views.TokenObtainPairView):
    """The library's view, limited per address and per account.

    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    throttle_classes = (TokenRateThrottle, TokenAccountRateThrottle)


class TokenRefreshView(views.TokenRefreshView):
    """The library's view, which refuses revoked accounts, limited per address.

    :var serializer_class: serializer that checks the account's cutoff
    :type serializer_class: :class:`RevocableTokenRefreshSerializer`
    :var throttle_classes: collection of DRF throttle classes
    :type throttle_classes: tuple
    """

    serializer_class = RevocableTokenRefreshSerializer
    throttle_classes = (TokenRateThrottle,)
