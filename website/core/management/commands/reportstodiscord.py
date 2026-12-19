"""Django management command posting new reader reports to a Discord channel."""

import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from assetfeedback.models import AssetFeedback
from languages.models import TranslationReport

#: Reports posted in one run; the rest waits for the next one.
MAX_POSTS = 10
MAX_TEXT = 1700
TIMEOUT = 15
#: Discord's SUPPRESS_EMBEDS: no previews of links readers send.
SUPPRESS_EMBEDS = 4


def quoted(text):
    """Return readers' text as a code block it cannot leave.

    :param text: text a reader wrote
    :type text: str
    :return: str
    """
    text = text.replace("`", "'")
    if len(text) > MAX_TEXT:
        text = f"{text[:MAX_TEXT]} ..."
    return f"```\n{text}\n```"


def asset_message(report):
    """Return the message for an asset report, personal fields only as yes or no.

    :param report: report to post
    :type report: :class:`assetfeedback.models.AssetFeedback`
    :var left: names of the personal fields the reader filled
    :type left: list
    :var lines: lines of the message
    :type lines: list
    :return: str
    """
    left = [
        name
        for name, value in (
            ("contact", report.contact),
            ("address", report.reporter_address),
        )
        if value
    ]
    lines = [
        f"**Asset report {report.pk}**: {report.get_kind_display()}, "
        f"asset {report.asset_id} ({report.source})"
    ]
    if left:
        lines.append(f"Left for us: {' and '.join(left)}")
    lines.append(quoted("\n".join(filter(None, (report.link, report.details)))))
    return "\n".join(lines)


def translation_message(report):
    """Return the message for a translation report, without the reporter.

    :param report: report to post
    :type report: :class:`languages.models.TranslationReport`
    :return: str
    """
    return (
        f"**Translation report {report.pk}**: {report.language}\n"
        f"{quoted(report.page + chr(10) + report.note)}"
    )


def post(content):
    """Send `content` to the channel.

    :param content: message to post
    :type content: str
    :var reason: what went wrong, never the URL: whoever has it can post
    :type reason: str
    """
    try:
        response = requests.post(
            settings.REPORTS_DISCORD_WEBHOOK_URL,
            json={
                "content": content,
                "allowed_mentions": {"parse": []},
                "flags": SUPPRESS_EMBEDS,
            },
            timeout=TIMEOUT,
        )
        if response.ok:
            return
        reason = f"HTTP {response.status_code}"
    except requests.RequestException as error:
        reason = type(error).__name__
    raise CommandError(f"Discord did not take the report: {reason}")


class Command(BaseCommand):
    help = "Post open reports not posted yet to Discord; silent without a webhook."

    def add_arguments(self, parser):
        """Add the command's arguments."""
        parser.add_argument(
            "--test", action="store_true", help="only post a test message"
        )

    def handle(self, *args, **options):
        """Post the reports, oldest first, and mark each one once Discord has it."""
        if not settings.REPORTS_DISCORD_WEBHOOK_URL:
            if options["test"]:
                raise CommandError("REPORTS_DISCORD_WEBHOOK_URL is not set.")
            return

        if options["test"]:
            post("Test: reader reports arrive here.")
            self.stdout.write("Posted.")
            return

        pending = [
            (report, message(report))
            for reports, message in (
                (
                    AssetFeedback.objects.filter(status=AssetFeedback.Status.NEW),
                    asset_message,
                ),
                (TranslationReport.objects.filter(handled=False), translation_message),
            )
            for report in reports.filter(posted=False).order_by("pk")[:MAX_POSTS]
        ]
        for report, content in pending[:MAX_POSTS]:
            post(content)
            report.posted = True
            report.save(update_fields=["posted"])
