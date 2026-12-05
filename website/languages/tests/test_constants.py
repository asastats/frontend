"""Testing module for the translated constants of :py:mod:`utils.constants.core`."""

from django.utils import translation

from utils.constants.core import ADDRESS_LAYOUTS, ASASTATS_SLOGANS
from utils.helpers import random_slogan
from utils.layouts import layout_name


class TestLanguagesTranslatedConstants:
    """The slogans and layout names follow the reader's language."""

    def test_languages_constants_random_slogan_is_in_the_active_language(self):
        with translation.override("hr"):
            croatian = {str(slogan) for slogan in ASASTATS_SLOGANS}
            assert random_slogan() in croatian
        with translation.override("hr"):
            assert str(ASASTATS_SLOGANS[0]) == "Svi tvoji Algorand tokeni na jednoj nadzornoj ploči"

    def test_languages_constants_layout_names_and_summaries_translate(self):
        with translation.override("de"):
            assert layout_name("classic") == "Klassisch"
            assert str(ADDRESS_LAYOUTS["dynamic"]["summary"]).startswith("Gruppiert")
        with translation.override("ja"):
            assert layout_name("dynamic-compact") == "ダイナミック・コンパクト"
        assert layout_name("dynamic") == "Dynamic"
