"""Testing module for :py:mod:`languages.context_processors` module."""

from django.utils import translation

from languages.context_processors import languages


class TestLanguagesContextProcessors:
    """Testing class for :py:func:`languages.context_processors.languages`."""

    # # languages
    def test_languages_context_processors_choices_and_current(self, rf):
        with translation.override("de"):
            context = languages(rf.get("/"))
        assert context["language_current"] == "de"
        assert {info["code"] for info in context["language_choices"]} == {
            "en",
            "hr",
            "de",
            "es",
            "fr",
            "zh-hans",
            "uk",
            "nl",
            "pl",
            "it",
            "pt-br",
            "ja",
            "ko",
            "id",
            "tr",
            "ru",
        }

    def test_languages_context_processors_rows_split_choices_in_two(self, rf):
        context = languages(rf.get("/"))
        first, second = context["language_rows"]
        assert first + second == context["language_choices"]
        assert len(first) - len(second) in (0, 1)
