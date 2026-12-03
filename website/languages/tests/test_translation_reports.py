"""Testing module for :py:mod:`languages.management.commands.translation_reports`."""

import pytest
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command

from languages.models import TranslationReport


@pytest.fixture
def report(db):
    user = User.objects.create(username="translationreports")
    return TranslationReport.objects.create(
        reporter=user, language="hr", page="/faq/", note="Wrong\nword"
    )


class TestLanguagesTranslationReportsCommand:
    """Testing class for the ``translation_reports`` management command."""

    # # handle
    def test_languages_translation_reports_lists_open_reports_on_one_line(
        self, report, capsys
    ):
        call_command("translation_reports")
        out = capsys.readouterr().out
        assert f"{report.pk}\t" in out and "\thr\t/faq/\tFalse\tWrong word" in out

    def test_languages_translation_reports_close_hides_it_unless_all(
        self, report, capsys
    ):
        call_command("translation_reports", close=report.pk)
        assert f"Translation report {report.pk} closed." in capsys.readouterr().out
        call_command("translation_reports")
        assert "Wrong word" not in capsys.readouterr().out
        call_command("translation_reports", all=True)
        assert "Wrong word" in capsys.readouterr().out

    def test_languages_translation_reports_close_unknown_raises(self, db):
        with pytest.raises(CommandError):
            call_command("translation_reports", close=999)
