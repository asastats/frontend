"""Testing module for :py:mod:`languages.forms` module."""

from languages.forms import LanguageForm


class TestLanguagesFormsLanguageForm:
    """Testing class for :py:class:`languages.forms.LanguageForm`."""

    # # clean_language
    def test_languages_forms_language_form_accepts_an_offered_language(self):
        form = LanguageForm({"language": "hr", "next": "/faq/"})
        assert form.is_valid() and form.cleaned_data["language"] == "hr"

    def test_languages_forms_language_form_refuses_a_language_not_offered(self):
        assert not LanguageForm({"language": "zu"}).is_valid()
