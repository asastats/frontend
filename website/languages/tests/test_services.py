"""Testing module for :py:mod:`languages.services` module."""

from languages.services import is_english_only, language_info, offered, offered_codes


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
        assert offered_codes() == {"en", "hr", "de", "es", "fr", "zh-hans", "uk"}

    # # is_english_only
    def test_languages_services_is_english_only_api_and_widgets(self):
        assert is_english_only("/api/v2/asas/1/")
        assert is_english_only("/widgets/price/")

    def test_languages_services_is_english_only_not_site_pages(self):
        assert not is_english_only("/faq/")
        assert not is_english_only("/apiary/")
