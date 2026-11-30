"""Django management command listing the notices, newest first."""

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Notice


class Command(BaseCommand):
    help = "List the notices, newest first; --all includes ended ones."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="include ended notices")

    def handle(self, *args, **options):
        """Write one line per notice."""
        now = timezone.now()
        notices = Notice.objects.all()
        if not options["all"]:
            notices = notices.exclude(ends__lte=now)
        for notice in notices:
            state = (
                "ended"
                if notice.ends and notice.ends <= now
                else "waiting" if notice.starts > now else "showing"
            )
            ends = notice.ends.strftime("%Y-%m-%d %H:%M") if notice.ends else "-"
            pushed = " pushed" if notice.pushed_at else ""
            self.stdout.write(
                f"{notice.pk}\t{state}{pushed}\t{notice.audience}\tends {ends}\t"
                f"{notice.text}" + (f" [{notice.link}]" if notice.link else "")
            )
