"""Django management command ending a notice now."""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import Notice
from core.views_notices import clear_cache


class Command(BaseCommand):
    help = "End a notice now; it leaves the bar within a page load."

    def add_arguments(self, parser):
        parser.add_argument("notice_id", type=int)

    def handle(self, *args, **options):
        """Set the notice's end to now and clear the cache."""
        updated = Notice.objects.filter(pk=options["notice_id"]).update(
            ends=timezone.now()
        )
        if not updated:
            raise CommandError(f"No notice {options['notice_id']}")
        clear_cache()
        self.stdout.write(f"Notice {options['notice_id']} ended")
