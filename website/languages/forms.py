"""Module containing the language choice and the wrong-translation report forms."""

from django import forms
from django.utils.translation import gettext_lazy as _

from languages.models import TranslationReport
from languages.services import offered_codes


class LanguageForm(forms.Form):
    """The chosen language and the page to go back to."""

    language = forms.CharField(max_length=16)
    next = forms.CharField(max_length=500, required=False)

    def clean_language(self):
        """Return the language if the site offers it.

        :var code: the submitted code
        :type code: str
        :raises forms.ValidationError: for a language the site does not offer
        :return: str
        """
        code = self.cleaned_data["language"]
        if code not in offered_codes():
            raise forms.ValidationError(_("This language is not offered."))
        return code


class TranslationReportForm(forms.ModelForm):
    """What is wrong, on which page."""

    class Meta:
        """The note and the page; the language and reporter come from the request."""

        model = TranslationReport
        fields = ["page", "note"]
        widgets = {
            "page": forms.HiddenInput,
            "note": forms.Textarea(attrs={"rows": 4, "class": "textarea w-full"}),
        }
        labels = {"note": _("What is wrong, and what should it say?")}
