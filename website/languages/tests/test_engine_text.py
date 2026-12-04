"""Testing module for :py:mod:`languages.templatetags.engine_text` and its generator."""

import importlib.util
from pathlib import Path

from django.template import Context, Template
from django.utils import translation

from languages.templatetags.engine_text import engine_field, engine_phrase, engine_text

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "engine_msgids.py"


def _script():
    spec = importlib.util.spec_from_file_location("engine_msgids_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestLanguagesEngineText:
    """Testing class for the engine text filters."""

    # # engine_text
    def test_languages_engine_text_translates_a_known_msgid(self, mocker):
        mocker.patch(
            "languages.templatetags.engine_text.gettext", return_value="Ulog u Pactu"
        )
        assert engine_text("Pact farm") == "Ulog u Pactu"

    def test_languages_engine_text_passes_other_values_through(self):
        assert engine_text("") == ""
        assert engine_text(None) is None
        with translation.override("hr"):
            assert engine_text("Not a phrase anybody marked") == (
                "Not a phrase anybody marked"
            )

    # # engine_phrase
    def test_languages_engine_phrase_without_phrase_falls_back_to_engine_text(
        self, mocker
    ):
        mocked = mocker.patch(
            "languages.templatetags.engine_text.engine_text", return_value="x"
        )
        assert engine_phrase("Pact farm", "") == "x"
        mocked.assert_called_once_with("Pact farm")

    def test_languages_engine_phrase_fills_the_translated_msgid(self, mocker):
        mocker.patch(
            "languages.templatetags.engine_text.gettext", return_value="Ponuda na {0}"
        )
        phrase = {"msgid": "Bid on {0}", "args": ["Algogems"]}
        assert engine_phrase("Bid on Algogems", phrase) == "Ponuda na Algogems"

    def test_languages_engine_phrase_picks_the_plural_by_count(self, mocker):
        mocked = mocker.patch(
            "languages.templatetags.engine_text.ngettext",
            return_value="Istječe za {0} dana",
        )
        phrase = {
            "msgid": "Expires in {0} day",
            "plural": "Expires in {0} days",
            "count": 3,
            "args": ["3"],
        }
        assert engine_phrase("Expires in 3 days", phrase) == "Istječe za 3 dana"
        mocked.assert_called_once_with("Expires in {0} day", "Expires in {0} days", 3)

    def test_languages_engine_phrase_keeps_the_english_on_a_broken_translation(
        self, mocker
    ):
        mocker.patch(
            "languages.templatetags.engine_text.gettext", return_value="{1} {0}"
        )
        phrase = {"msgid": "Bid on {0}", "args": ["Algogems"]}
        assert engine_phrase("Bid on Algogems", phrase) == "Bid on Algogems"

    # # engine_field
    def test_languages_engine_field_in_a_template_with_a_missing_phrase(self):
        template = Template('{% load engine_text %}{{ program|engine_field:"name" }}')
        rendered = template.render(Context({"program": {"name": "Cometa farm"}}))
        assert rendered == "Cometa farm"

    def test_languages_engine_field_reads_the_phrase(self, mocker):
        mocker.patch(
            "languages.templatetags.engine_text.gettext", return_value="Ponuda na {0}"
        )
        item = {"name": "Bid on X", "name_phrase": {"msgid": "Bid on {0}", "args": ["X"]}}
        assert engine_field(item, "name") == "Ponuda na X"

    def test_languages_engine_field_for_a_missing_field_or_item(self):
        assert engine_field({"type": "Balance"}, "name") == ""
        assert engine_field(None, "name") == ""


class TestLanguagesEngineMsgidsScript:
    """Testing class for `scripts/engine_msgids.py`."""

    def test_engine_msgids_script_collects_marked_calls_only(self, tmp_path):
        (tmp_path / "core").mkdir()
        (tmp_path / "core" / "data.py").write_text(
            "from utils.i18n import gettext_noop, ngettext_noop\n"
            'A = gettext_noop("Pact farm")\n'
            'B = ngettext_noop("{0} day", "{0} days")\n'
            'C = "Not marked"\n'
            'D = gettext_noop("Pact farm")\n'
        )
        (tmp_path / "core" / "tests").mkdir()
        (tmp_path / "core" / "tests" / "test_data.py").write_text(
            'gettext_noop("Only in a test")\n'
        )
        script = _script()
        phrases = script.marked_phrases(tmp_path)
        assert phrases == [("Pact farm", None), ("{0} day", "{0} days")]
        text = script.render(phrases)
        assert "    gettext_noop('Pact farm')\n" in text
        assert "    ngettext('{0} day', '{0} days', 1)\n" in text

    def test_engine_msgids_module_imports(self):
        module = importlib.import_module("languages.engine_msgids")
        assert callable(module._engine_msgids)
