"""Django's password texts that its own catalogues miss in some of our languages.

Copied verbatim from django/contrib/auth/password_validation.py; a test keeps them
equal. Never called: it only has to be read by makemessages.
"""

from django.utils.translation import gettext_noop, ngettext


def _django_msgids():
    gettext_noop(
        "Your password can’t be too similar to your other personal information."
    )
    gettext_noop("The password is too similar to the %(verbose_name)s.")
    ngettext(
        "Your password must contain at least %(min_length)d character.",
        "Your password must contain at least %(min_length)d characters.",
        1,
    )
    ngettext(
        "This password is too short. It must contain at least %d character.",
        "This password is too short. It must contain at least %d characters.",
        1,
    )
    gettext_noop("Your password can’t be a commonly used password.")
    gettext_noop("This password is too common.")
    gettext_noop("Your password can’t be entirely numeric.")
    gettext_noop("This password is entirely numeric.")
