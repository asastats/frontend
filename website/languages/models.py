"""Module containing reports of wrong translations."""

from django.contrib.auth.models import User
from django.db import models


class TranslationReport(models.Model):
    """A signed-in reader's note that a page's translation is wrong."""

    reporter = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="translation_reports"
    )
    language = models.CharField(max_length=16)
    page = models.CharField(max_length=500)
    note = models.TextField(max_length=1000)
    handled = models.BooleanField(default=False)
    posted = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Newest first."""

        ordering = ["-created"]

    def __str__(self):
        """Return the language and page.

        :return: str
        """
        return f"{self.language} {self.page}"
