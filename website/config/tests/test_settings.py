"""Testing module for website's settings modules."""

from pathlib import Path

import pytest
from django.conf import settings


class TestChannelLayerSettings:
    """Testing class for the channel layer's Redis connection settings."""

    def test_channel_layer_read_timeout_outlasts_the_blocking_receive(self):
        # channels_redis waits on BZPOPMIN for 5 s; redis-py 8 reads for 5 s by default
        host = settings.CHANNEL_LAYERS["default"]["CONFIG"]["hosts"][0]
        assert host["socket_timeout"] > 5
        assert host["address"] == settings.CHANNEL_LAYER_ADDRESS


class TestProductionSettings:
    """Testing class for the production module, read as text: it needs the server's environment."""

    @pytest.mark.parametrize(
        "name",
        ["SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "LANGUAGE_COOKIE_SECURE"],
    )
    def test_production_cookies_travel_over_https_only(self, name):
        module = Path(__file__).parents[1] / "settings" / "production.py"
        assert f"\n{name} = True\n" in module.read_text()
