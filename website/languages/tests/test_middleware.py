"""Testing module for :py:mod:`languages.middleware` module."""

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.http import HttpResponse
from django.utils import translation

from languages.middleware import UserLanguageMiddleware


def respond(request):
    return HttpResponse(translation.get_language())


class UnreadUser:
    @property
    def is_authenticated(self):
        raise AssertionError("the user was read")


def _request(rf, settings, path="/", user=None, session=True):
    request = rf.get(path)
    if session:
        request.COOKIES[settings.SESSION_COOKIE_NAME] = "x"
    request.user = user or AnonymousUser()
    return request


@pytest.mark.django_db
class TestLanguagesMiddlewareUserLanguageMiddleware:
    """Testing class for :py:class:`languages.middleware.UserLanguageMiddleware`."""

    def _user(self, language):
        user = User.objects.create(username="languagesmiddleware")
        user.profile.language = language
        user.profile.save()
        return user

    # # __call__
    def test_languages_middleware_uses_the_saved_language(self, rf, settings):
        request = _request(rf, settings, user=self._user("hr"))
        with translation.override("en"):
            assert UserLanguageMiddleware(respond)(request).content == b"hr"
        assert request.LANGUAGE_CODE == "hr"

    def test_languages_middleware_ignores_a_language_not_offered(self, rf, settings):
        request = _request(rf, settings, user=self._user("zu"))
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"de"

    def test_languages_middleware_empty_saved_language_follows_browser(
        self, rf, settings
    ):
        request = _request(rf, settings, user=self._user(""))
        with translation.override("fr"):
            assert UserLanguageMiddleware(respond)(request).content == b"fr"

    def test_languages_middleware_leaves_anonymous_requests_alone(self, rf, settings):
        request = _request(rf, settings)
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"de"

    def test_languages_middleware_without_session_cookie_skips_user(
        self, rf, settings
    ):
        request = _request(rf, settings, session=False)
        request.user = UnreadUser()
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"de"

    def test_languages_middleware_api_is_english(self, rf, settings):
        request = _request(rf, settings, path="/api/v2/asas/1/", user=self._user("hr"))
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"en"
        assert request.LANGUAGE_CODE == "en"

    def test_languages_middleware_api_follows_lang(self, rf, settings):
        request = _request(rf, settings, path="/api/v2/asas/1/?lang=hr")
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"hr"
        assert request.LANGUAGE_CODE == "hr"

    def test_languages_middleware_api_unknown_lang_is_english(self, rf, settings):
        request = _request(rf, settings, path="/api/v2/asas/1/?lang=zu")
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"en"

    def test_languages_middleware_api_schema_ignores_lang(self, rf, settings):
        request = _request(rf, settings, path="/api/v2/schema/redoc/?lang=hr")
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"en"

    def test_languages_middleware_wallet_sign_in_follows_the_reader(
        self, rf, settings
    ):
        request = _request(rf, settings, path="/api/v2/wallet/nonce/", user=self._user("hr"))
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"hr"

    def test_languages_middleware_widgets_follow_the_reader(self, rf, settings):
        request = _request(rf, settings, path="/widgets/pnl/x/", user=self._user("hr"))
        with translation.override("de"):
            assert UserLanguageMiddleware(respond)(request).content == b"hr"

    def test_languages_middleware_copies_saved_language_to_cookie(self, rf, settings):
        request = _request(rf, settings, user=self._user("hr"))
        response = UserLanguageMiddleware(respond)(request)
        cookie = response.cookies[settings.LANGUAGE_COOKIE_NAME]
        assert cookie.value == "hr"
        assert cookie["max-age"] == settings.LANGUAGE_COOKIE_AGE

    def test_languages_middleware_replaces_a_different_cookie(self, rf, settings):
        request = _request(rf, settings, user=self._user("hr"))
        request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = "de"
        response = UserLanguageMiddleware(respond)(request)
        assert response.cookies[settings.LANGUAGE_COOKIE_NAME].value == "hr"

    def test_languages_middleware_keeps_a_matching_cookie(self, rf, settings):
        request = _request(rf, settings, user=self._user("hr"))
        request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = "hr"
        response = UserLanguageMiddleware(respond)(request)
        assert settings.LANGUAGE_COOKIE_NAME not in response.cookies

    @pytest.mark.parametrize("language", ["", "zu"])
    def test_languages_middleware_no_cookie_without_offered_saved_language(
        self, rf, settings, language
    ):
        request = _request(rf, settings, user=self._user(language))
        response = UserLanguageMiddleware(respond)(request)
        assert settings.LANGUAGE_COOKIE_NAME not in response.cookies

    def test_languages_middleware_no_cookie_for_anonymous(self, rf, settings):
        response = UserLanguageMiddleware(respond)(_request(rf, settings))
        assert settings.LANGUAGE_COOKIE_NAME not in response.cookies

    def test_languages_middleware_api_sets_no_cookie(self, rf, settings):
        request = _request(rf, settings, path="/api/v2/asas/1/", user=self._user("hr"))
        response = UserLanguageMiddleware(respond)(request)
        assert settings.LANGUAGE_COOKIE_NAME not in response.cookies


@pytest.mark.django_db
class TestLanguagesMiddlewareSettings:
    """The language middleware's place in ``settings.MIDDLEWARE``."""

    def test_languages_locale_middleware_after_session_before_common(self, settings):
        middleware = settings.MIDDLEWARE
        locale = middleware.index("django.middleware.locale.LocaleMiddleware")
        assert (
            middleware.index("django.contrib.sessions.middleware.SessionMiddleware")
            < locale
            < middleware.index("django.middleware.common.CommonMiddleware")
        )

    def test_languages_user_language_middleware_after_authentication(self, settings):
        middleware = settings.MIDDLEWARE
        assert middleware.index("languages.middleware.UserLanguageMiddleware") == (
            middleware.index("django.contrib.auth.middleware.AuthenticationMiddleware")
            + 1
        )

    def test_languages_api_ignores_accept_language(self, client):
        response = client.get("/api/v2/", headers={"accept-language": "de"})
        assert response["Content-Language"] == "en"
