"""Testing module for :py:mod:`languages.models` module."""

import pytest
from django.contrib.auth.models import User

from languages.models import TranslationReport


@pytest.mark.django_db
class TestLanguagesModelsTranslationReport:
    """Testing class for :py:class:`languages.models.TranslationReport`."""

    def test_languages_models_translationreport_str_and_order(self):
        user = User.objects.create(username="languagesmodels")
        first = TranslationReport.objects.create(
            reporter=user, language="hr", page="/faq/", note="a"
        )
        second = TranslationReport.objects.create(
            reporter=user, language="de", page="/about/", note="b"
        )
        assert str(first) == "hr /faq/"
        assert list(TranslationReport.objects.all()) == [second, first]
        assert not first.handled
