"""Module containing the languages app configuration."""

from django.apps import AppConfig


class LanguagesConfig(AppConfig):
    """Configuration of the site's language choice and translation reports."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "languages"
