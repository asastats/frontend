"""Testing module for :py:mod:`languages.services` module."""

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.http import HttpResponse

from languages.services import (
    api_language,
    is_english_only,
    language_from_scope,
    language_info,
    offered,
    offered_codes,
    set_language_cookie,
)
from utils.constants.apiv2 import LANG_PARAMETER


class TestLanguagesServices:
    """Testing class for :py:mod:`languages.services` module."""

    # # language_info
    def test_languages_services_language_info_own_and_english_name(self):
        assert language_info("de") == {
            "code": "de",
            "name_local": "Deutsch",
            "name": "German",
        }

    def test_languages_services_language_info_unknown_code_is_its_own_name(self):
        assert language_info("xx")["name_local"] == "xx"

    # # offered
    def test_languages_services_offered_sorted_by_own_name(self, settings):
        settings.LANGUAGES = [("hr", "Croatian"), ("en", "English"), ("de", "German")]
        assert [info["code"] for info in offered()] == ["de", "en", "hr"]

    def test_languages_services_offered_first_wave(self):
        assert offered_codes() == {"en", "hr", "de", "es", "fr", "zh-hans", "uk", "nl", "pl", "it", "pt-br", "ja", "ko", "id", "tr", "ru"}

    # # set_language_cookie
    def test_languages_services_set_language_cookie_uses_settings(self, settings):
        settings.LANGUAGE_COOKIE_SAMESITE = "Lax"
        response = HttpResponse()
        set_language_cookie(response, "de")
        cookie = response.cookies[settings.LANGUAGE_COOKIE_NAME]
        assert cookie.value == "de"
        assert cookie["max-age"] == settings.LANGUAGE_COOKIE_AGE
        assert cookie["path"] == settings.LANGUAGE_COOKIE_PATH
        assert cookie["samesite"] == "Lax"

    # # api_language
    @pytest.mark.parametrize(
        "lang,code",
        [
            ("hr", "hr"),
            ("zh-hans", "zh-hans"),
            ("pt_BR", "pt-br"),
            (" DE ", "de"),
            ("zu", "en"),
            ("", "en"),
            (None, "en"),
        ],
    )
    def test_languages_services_api_language(self, lang, code):
        assert api_language("/api/v2/asas/1/", lang) == code

    def test_languages_services_api_language_schema_is_english(self):
        assert api_language("/api/v2/schema/", "hr") == "en"

    def test_languages_services_api_language_parameter_lists_offered(self):
        listed = LANG_PARAMETER.description.split(": one of ")[1].split(".")[0]
        assert set(listed.split(", ")) == offered_codes()

    # # is_english_only
    def test_languages_services_is_english_only_api(self):
        assert is_english_only("/api/v2/asas/1/")

    def test_languages_services_is_english_only_not_wallet_sign_in(self):
        assert not is_english_only("/api/v2/wallet/nonce/")

    def test_languages_services_is_english_only_not_widgets(self):
        assert not is_english_only("/widgets/pnl/x/")

    def test_languages_services_is_english_only_not_site_pages(self):
        assert not is_english_only("/faq/")
        assert not is_english_only("/apiary/")


def _scope(user=None, cookie=None, header=None):
    scope = {"user": user or AnonymousUser(), "cookies": {}, "headers": []}
    if cookie:
        scope["cookies"]["django_language"] = cookie
    if header:
        scope["headers"].append((b"accept-language", header.encode()))
    return scope


@pytest.mark.django_db
class TestLanguagesServicesLanguageFromScope:
    """Testing class for :py:func:`languages.services.language_from_scope`."""

    def _user(self, language):
        user = User.objects.create(username="languagesscope")
        user.profile.language = language
        user.profile.save()
        return user

    def test_languages_services_language_from_scope_saved_language_first(self):
        scope = _scope(self._user("hr"), cookie="de", header="fr")
        assert language_from_scope(scope) == "hr"

    def test_languages_services_language_from_scope_unoffered_saved_falls_through(self):
        assert language_from_scope(_scope(self._user("xx"), cookie="de")) == "de"

    def test_languages_services_language_from_scope_cookie_over_header(self):
        assert language_from_scope(_scope(cookie="uk", header="fr")) == "uk"

    def test_languages_services_language_from_scope_unoffered_cookie_falls_through(self):
        assert language_from_scope(_scope(cookie="xx", header="es")) == "es"

    def test_languages_services_language_from_scope_header_in_order(self):
        assert language_from_scope(_scope(header="xx, *;q=0.9, de-AT;q=0.8, fr;q=0.5")) == "de"

    def test_languages_services_language_from_scope_default(self, settings):
        assert language_from_scope({}) == settings.LANGUAGE_CODE
        assert language_from_scope(_scope(header="xx")) == settings.LANGUAGE_CODE

