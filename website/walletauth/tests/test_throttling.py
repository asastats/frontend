"""Testing module for :py:mod:`walletauth.throttling` module."""

import pytest
from django.core.cache import cache
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from walletauth.throttling import (
    WalletAuthRateThrottle,
    WalletLoginRateThrottle,
)


class TestWalletAuthRateThrottle:
    """Testing class for :class:`WalletAuthRateThrottle` throttle."""

    # # configuration
    def test_walletauth_throttle_is_user_rate_throttle(self):
        assert issubclass(WalletAuthRateThrottle, UserRateThrottle)

    def test_walletauth_throttle_scope(self):
        assert WalletAuthRateThrottle.scope == "walletauth"

    # # get_rate
    def test_walletauth_throttle_rate_none_when_unconfigured(self, mocker):
        mocker.patch.object(WalletAuthRateThrottle, "THROTTLE_RATES", {})
        assert WalletAuthRateThrottle().get_rate() is None

    def test_walletauth_throttle_rate_from_settings(self, mocker):
        mocker.patch.object(
            WalletAuthRateThrottle, "THROTTLE_RATES", {"walletauth": "30/min"}
        )
        assert WalletAuthRateThrottle().get_rate() == "30/min"


class TestWalletLoginRateThrottle:
    """Testing class for :class:`WalletLoginRateThrottle` throttle."""

    # # configuration
    def test_login_throttle_is_anon_rate_throttle(self):
        assert issubclass(WalletLoginRateThrottle, AnonRateThrottle)

    def test_login_throttle_scope(self):
        assert WalletLoginRateThrottle.scope == "walletauth-login"

    # # get_rate
    def test_login_throttle_rate_none_when_unconfigured(self, mocker):
        mocker.patch.object(WalletLoginRateThrottle, "THROTTLE_RATES", {})
        assert WalletLoginRateThrottle().get_rate() is None

    def test_login_throttle_rate_from_settings(self, mocker):
        mocker.patch.object(
            WalletLoginRateThrottle, "THROTTLE_RATES", {"walletauth-login": "10/min"}
        )
        assert WalletLoginRateThrottle().get_rate() == "10/min"

    # # get_ident
    @pytest.mark.django_db
    def test_login_throttle_counts_the_address_nginx_appended(self, client):
        """A made-up X-Forwarded-For does not start a new count (`NUM_PROXIES`)."""
        cache.clear()
        codes = [
            client.post(
                "/api/v2/wallet/login/nonce/",
                {"address": "A" * 58, "chain": "algorand"},
                content_type="application/json",
                HTTP_X_FORWARDED_FOR=f"198.51.100.{number}, 203.0.113.7",
            ).status_code
            for number in range(8)
        ]
        cache.clear()
        assert codes == [400] * 5 + [429] * 3
