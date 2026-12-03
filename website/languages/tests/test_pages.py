"""Every main page renders in every offered language (PLAN.md §8, docs/logbook.md)."""

import re

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from django.urls import reverse

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

PUBLIC_PAGES = [
    "index",
    "about",
    "tokenomics",
    "faq",
    "disclaimer",
    "terms",
    "features",
    "methodology",
    "subscriptions",
    "desk_display",
    "nft_market",
    "account_deletion",
    "dao_index",
    "account_login",
    "account_signup",
    "account_reset_password",
]
SIGNED_IN_PAGES = [
    "home",
    "profile",
    "profile_account",
    "profile_api",
    "profile_appearance",
    "profile_settings",
    "profile_authorize",
    "profile_addresses",
]
#: Widget pages, for a valid address (an invalid one redirects).
WIDGET_PAGES = ["historic", "pnl", "asastats", "haystack", "folks", "hogswap", "dustsweep"]
WIDGET_ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
LANGUAGES = [code for code, _ in settings.LANGUAGES]
# Template or msgstr syntax that reached the reader: a broken msgstr or an unclosed tag.
LEAK = re.compile(r"\{%|%\}|\{\{|\}\}|\{#|#\}|%\(\w+\)[sd]")
SCRIPT = re.compile(r"<script\b.*?</script>", re.S)
# Single-quoted attributes hold JSON (hx-headers, hx-config), whose braces are not template syntax.
JSON_ATTRIBUTE = re.compile(r"='[^']*'")


def leaks(html):
    return sorted(set(LEAK.findall(JSON_ATTRIBUTE.sub("", SCRIPT.sub("", html)))))


@pytest.fixture
def signed_in(client, db):
    """A reader every profile page lets in: the top tier, an unauthorized address."""
    user = User.objects.create(username="languagespages")
    user.profile.address = "A" * 58
    user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]
    user.profile.save()
    client.force_login(user)
    return user


class TestLanguagesPages:
    """Testing class for the main pages rendered in every offered language."""

    @pytest.mark.parametrize("language", LANGUAGES)
    @pytest.mark.parametrize("name", PUBLIC_PAGES)
    def test_languages_pages_public_page_renders_in_language(
        self, client, db, name, language
    ):
        client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
        response = client.get(reverse(name))
        assert response.status_code == 200
        html = response.content.decode()
        assert f'<html lang="{language}"' in html
        assert leaks(html) == []

    @pytest.mark.parametrize("language", LANGUAGES)
    @pytest.mark.parametrize("name", SIGNED_IN_PAGES)
    def test_languages_pages_profile_page_renders_in_language(
        self, client, signed_in, name, language
    ):
        client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
        response = client.get(reverse(name))
        assert response.status_code == 200
        html = response.content.decode()
        assert f'<html lang="{language}"' in html
        assert leaks(html) == []

    @pytest.mark.parametrize("language", LANGUAGES)
    @pytest.mark.parametrize("name", WIDGET_PAGES)
    def test_languages_pages_widget_page_renders_in_language(
        self, client, signed_in, name, language
    ):
        client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
        response = client.get(reverse(name, args=[WIDGET_ADDRESS]))
        assert response.status_code == 200
        html = response.content.decode()
        assert f'<html lang="{language}"' in html
        assert leaks(html) == []

    def test_languages_pages_leaks_finds_template_and_placeholder_syntax(self):
        assert leaks("<p>{% translate 'x' %} %(name)s</p>") == ["%(name)s", "%}", "{%"]
        assert leaks("<script>if (a) {{}}</script><p>fine</p>") == []
        assert leaks("""<div hx-config='{"ws": {"a": 1}}'>{{ x }}</div>""") == ["{{", "}}"]
