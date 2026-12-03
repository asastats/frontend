"""Module containing the command that lists and closes wrong-translation reports."""

from django.core.management.base import BaseCommand, CommandError

from languages.models import TranslationReport


class Command(BaseCommand):
    """List open translation reports or close one."""

    help = "List open translation reports, all with --all, or close one with --close ID."

    def add_arguments(self, parser):
        """Add the command's arguments.

        :param parser: the command's argument parser
        :type parser: :class:`argparse.ArgumentParser`
        """
        parser.add_argument("--close", type=int, metavar="ID", help="report to close")
        parser.add_argument("--all", action="store_true", help="include closed reports")

    def handle(self, close, all, **options):
        """Close a report or print the list.

        :param close: id of the report to close, or None to list
        :type close: int or None
        :param all: whether closed reports are listed too
        :type all: bool
        :param options: remaining command options
        :type options: dict
        :var reports: the reports to list
        :type reports: :class:`django.db.models.QuerySet`
        :var report: a report being listed
        :type report: :class:`languages.models.TranslationReport`
        :var note: the note on one line
        :type note: str
        """
        if close is not None:
            if not TranslationReport.objects.filter(pk=close).update(handled=True):
                raise CommandError(f"No translation report {close}.")
            self.stdout.write(f"Translation report {close} closed.")
            return
        reports = (
            TranslationReport.objects.all()
            if all
            else TranslationReport.objects.filter(handled=False)
        )
        self.stdout.write("id\tcreated\tlanguage\tpage\thandled\tnote")
        for report in reports:
            note = " ".join(report.note.split())
            self.stdout.write(
                f"{report.pk}\t{report.created:%Y-%m-%d %H:%M}\t{report.language}\t"
                f"{report.page}\t{report.handled}\t{note}"
            )
