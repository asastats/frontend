"""Testing module for :py:mod:`languages.views` module."""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from languages.models import TranslationReport
from languages.views import safe_next


@pytest.fixture
def signed_in(client, db):
    user = User.objects.create(username="languagesviews")
    client.force_login(user)
    return user


class TestLanguagesViewsSafeNext:
    """Testing class for :py:func:`languages.views.safe_next`."""

    # # safe_next
    def test_languages_views_safe_next_keeps_a_local_page(self, rf):
        assert safe_next(rf.get("/"), "/faq/?a=1") == "/faq/?a=1"

    def test_languages_views_safe_next_refuses_another_site_or_nothing(self, rf):
        assert safe_next(rf.get("/"), "https://evil.example/") == "/"
        assert safe_next(rf.get("/"), "//evil.example/") == "/"
        assert safe_next(rf.get("/"), "") == "/"


@pytest.mark.django_db
class TestLanguagesViewsChoose:
    """Testing class for :py:func:`languages.views.choose`."""

    # # choose
    def test_languages_views_choose_sets_the_cookie_and_goes_back(
        self, client, settings
    ):
        response = client.post(
            reverse("languages:choose"), {"language": "hr", "next": "/faq/"}
        )
        assert response.status_code == 302 and response["Location"] == "/faq/"
        assert response.cookies[settings.LANGUAGE_COOKIE_NAME].value == "hr"

    def test_languages_views_choose_saves_it_on_the_profile(self, client, signed_in):
        client.post(reverse("languages:choose"), {"language": "de"})
        signed_in.profile.refresh_from_db()
        assert signed_in.profile.language == "de"

    def test_languages_views_choose_refuses_a_language_not_offered(
        self, client, settings
    ):
        response = client.post(
            reverse("languages:choose"), {"language": "zu", "next": "/faq/"}
        )
        assert response["Location"] == "/faq/"
        assert settings.LANGUAGE_COOKIE_NAME not in response.cookies

    def test_languages_views_choose_refuses_another_site(self, client):
        response = client.post(
            reverse("languages:choose"),
            {"language": "hr", "next": "https://evil.example/"},
        )
        assert response["Location"] == "/"

    def test_languages_views_choose_needs_no_csrf_token(self, settings):
        from django.test import Client

        response = Client(enforce_csrf_checks=True).post(
            reverse("languages:choose"), {"language": "hr"}
        )
        assert response.status_code == 302

    def test_languages_views_choose_refuses_get(self, client):
        assert client.get(reverse("languages:choose")).status_code == 405

    def test_languages_views_choose_cookie_then_page_in_that_language(self, client):
        client.post(reverse("languages:choose"), {"language": "de"})
        assert '<html lang="de"' in client.get(reverse("faq")).content.decode()


@pytest.mark.django_db
class TestLanguagesViewsReport:
    """Testing class for :py:func:`languages.views.report`."""

    # # report
    def test_languages_views_report_needs_sign_in(self, client):
        assert client.get(reverse("languages:report")).status_code == 302

    def test_languages_views_report_form_keeps_the_page(self, client, signed_in):
        response = client.get(reverse("languages:report"), {"page": "/faq/"})
        assert 'value="/faq/"' in response.content.decode()

    def test_languages_views_report_saves_with_language_and_goes_back(
        self, client, signed_in
    ):
        response = client.post(
            reverse("languages:report"),
            {"page": "/faq/", "note": "Wrong word"},
            headers={"accept-language": "hr"},
        )
        assert response["Location"] == "/faq/"
        report = TranslationReport.objects.get()
        assert (report.reporter, report.language, report.note) == (
            signed_in,
            "hr",
            "Wrong word",
        )

    def test_languages_views_report_keeps_no_foreign_page(self, client, signed_in):
        client.post(
            reverse("languages:report"),
            {"page": "https://evil.example/", "note": "x"},
        )
        assert TranslationReport.objects.get().page == "/"

    def test_languages_views_report_without_a_note_shows_the_form_again(
        self, client, signed_in
    ):
        response = client.post(reverse("languages:report"), {"page": "/", "note": ""})
        assert response.status_code == 200 and not TranslationReport.objects.exists()


@pytest.mark.django_db
class TestLanguagesBaseTemplate:
    """The language parts of ``base.html``: ``<html lang>``, footer switch, report link."""

    def test_languages_base_template_follows_accept_language(self, client):
        content = client.get(reverse("faq"), headers={"accept-language": "de"})
        assert '<html lang="de"' in content.content.decode()

    def test_languages_base_template_default_is_english(self, client):
        assert '<html lang="en"' in client.get(reverse("faq")).content.decode()

    def test_languages_base_template_footer_switch_marks_the_current(self, client):
        content = client.get(
            reverse("faq"), headers={"accept-language": "hr"}
        ).content.decode()
        assert 'id="id-language-switch"' in content
        assert 'id="id-language-hr" lang="hr"' in content
        assert 'value="zh-hans" id="id-language-zh-hans"' in content
        assert ">Hrvatski</button>" in content and ">Español</button>" in content
        assert content.count('aria-current="true"') >= 1
        assert 'name="next" value="/faq/"' in content

    def test_languages_base_template_footer_switch_has_two_rows(self, client):
        content = client.get(reverse("faq")).content.decode()
        form = content.split('id="id-language-switch"', 1)[1].split("</form>", 1)[0]
        assert form.count("<ul ") == 2
        assert form.count('name="language"') == 15

    def test_languages_base_template_saved_language_beats_the_browser(
        self, client, signed_in
    ):
        signed_in.profile.language = "uk"
        signed_in.profile.save()
        content = client.get(reverse("faq"), headers={"accept-language": "de"})
        assert '<html lang="uk"' in content.content.decode()

    def test_languages_base_template_report_link_signed_in_not_english(
        self, client, signed_in
    ):
        content = client.get(
            reverse("faq"), headers={"accept-language": "hr"}
        ).content.decode()
        assert 'id="id-report-translation"' in content
        assert "/language/report/?page=/faq/" in content

    def test_languages_base_template_no_report_link_in_english(self, client, signed_in):
        content = client.get(reverse("faq")).content.decode()
        assert 'id="id-report-translation"' not in content

    def test_languages_base_template_no_report_link_anonymous(self, client):
        content = client.get(
            reverse("faq"), headers={"accept-language": "hr"}
        ).content.decode()
        assert 'id="id-report-translation"' not in content

    def test_languages_base_template_loads_the_catalogue_before_site_js(self, client):
        content = client.get(
            reverse("faq"), headers={"accept-language": "fr"}
        ).content.decode()
        catalogue = content.index('src="/jsi18n/?l=fr"')
        assert catalogue < content.index("js/site.js")

    def test_languages_settings_page_has_its_own_switch(self, client, signed_in):
        content = client.get(reverse("profile_settings")).content.decode()
        assert 'id="id-section-language"' in content
        assert 'id="id-language-settings-de"' in content
        assert 'id="id-language-switch-settings"' in content


@pytest.mark.django_db
class TestLanguagesLegalPages:
    """Translated legal pages say that the English version prevails (decision D4)."""

    @pytest.mark.parametrize("page", ["terms", "disclaimer"])
    def test_languages_legal_page_translated_says_english_prevails(self, client, page):
        content = client.get(
            reverse(page), headers={"accept-language": "hr"}
        ).content.decode()
        assert 'id="id-english-prevails"' in content

    @pytest.mark.parametrize("page", ["terms", "disclaimer"])
    def test_languages_legal_page_english_has_no_notice(self, client, page):
        assert 'id="id-english-prevails"' not in client.get(reverse(page)).content.decode()


@pytest.mark.django_db
class TestLanguagesPrivacyPolicy:
    """Without nginx, Django renders the policy in the reader's language."""

    def test_languages_privacy_policy_follows_the_language_cookie(self, client, settings):
        client.cookies[settings.LANGUAGE_COOKIE_NAME] = "hr"
        content = client.get("/auth_privacy.html").content.decode()
        assert '<html lang="hr"' in content
        assert 'id="id-english-prevails"' in content

    def test_languages_privacy_policy_english_by_default(self, client):
        content = client.get("/auth_privacy.html").content.decode()
        assert '<html lang="en"' in content
        assert "a third cookie remembers it for a year" in content

    def test_languages_cookie_lasts_a_year(self, client, settings):
        response = client.post(reverse("languages:choose"), {"language": "de", "next": "/faq/"})
        assert response.cookies[settings.LANGUAGE_COOKIE_NAME]["max-age"] == 60 * 60 * 24 * 365


@pytest.mark.django_db
class TestLanguagesJavaScriptCatalog:
    """The ``/jsi18n/`` catalogue."""

    def test_languages_javascript_catalog_serves_gettext(self, client):
        response = client.get("/jsi18n/?l=de", headers={"accept-language": "de"})
        assert response.status_code == 200
        assert "django.gettext" in response.content.decode()


@pytest.mark.django_db
class TestLanguagesSwitchQuery:
    """The switch never echoes the query string."""

    def test_languages_switch_next_drops_the_query(self, client):
        content = client.get(reverse("faq"), {"ticket": "SECRET"}).content.decode()
        assert 'name="next" value="/faq/"' in content and "SECRET" not in content
