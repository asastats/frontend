"""Django management command adding a notice to the bar on every page (#33, #34)."""

from datetime import datetime, timezone as dt_timezone

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone

from core.models import Notice
from core.views_notices import clear_cache


def _moment(value):
    """Return an aware datetime from "YYYY-MM-DD" or "YYYY-MM-DD HH:MM" (UTC).

    :param value: the date as typed
    :type value: str
    :return: :class:`datetime.datetime`
    """
    for form in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, form).replace(tzinfo=dt_timezone.utc)
        except ValueError:
            continue
    raise CommandError(f"Not a date: {value!r} (use YYYY-MM-DD or 'YYYY-MM-DD HH:MM')")


def push_notice(notice):
    """Push `notice` to every opted-in reader it is meant for.

    :param notice: the notice to push
    :type notice: :class:`core.models.Notice`
    :return: how many browsers and phones were reached
    :rtype: int
    """
    from widgets.inhouse.alerts.push import notify  # noqa: PLC0415 - optional app

    users = (
        get_user_model()
        .objects.filter(
            Q(push_subscriptions__isnull=False) | Q(native_push_devices__isnull=False)
        )
        .select_related("profile")
        .distinct()
    )
    payload = {
        "title": "ASA Stats",
        "body": notice.text,
        "tag": f"notice-{notice.pk}",
        "url": notice.link or "/",
    }
    sent = 0
    for user in users:
        if notice.reaches(getattr(user, "profile", None)):
            sent += notify(user, payload)
    notice.pushed_at = timezone.now()
    notice.save(update_fields=["pushed_at"])
    return sent


class Command(BaseCommand):
    help = "Add a notice to the bar on every page; --push also sends it."

    def add_arguments(self, parser):
        parser.add_argument("text", help="plain text, at most 500 characters")
        parser.add_argument(
            "--audience", choices=Notice.Audience.values, default="everyone"
        )
        parser.add_argument("--link", default="", help="a path on this site, like /dao/")
        parser.add_argument("--starts", help="UTC, YYYY-MM-DD or 'YYYY-MM-DD HH:MM'")
        parser.add_argument("--ends", help="UTC, YYYY-MM-DD or 'YYYY-MM-DD HH:MM'")
        parser.add_argument(
            "--push", action="store_true", help="push it to opted-in readers now"
        )

    def handle(self, *args, **options):
        """Create the notice, clear the cache and push it if asked."""
        text = options["text"].strip()
        if not text:
            raise CommandError("The text is empty.")
        if len(text) > Notice._meta.get_field("text").max_length:
            raise CommandError("The text is longer than 500 characters.")
        try:
            link = Notice.clean_link(options["link"])
        except ValidationError as error:
            raise CommandError(error.messages[0]) from error
        starts = _moment(options["starts"]) if options["starts"] else timezone.now()
        ends = _moment(options["ends"]) if options["ends"] else None
        if ends is not None and ends <= starts:
            raise CommandError("The notice would end before it starts.")
        if options["push"] and starts > timezone.now():
            raise CommandError("A notice that starts later can't be pushed now.")

        notice = Notice.objects.create(
            text=text, link=link, audience=options["audience"], starts=starts, ends=ends
        )
        clear_cache()
        self.stdout.write(f"Notice {notice.pk} added for {notice.get_audience_display()}")
        if options["push"]:
            self.stdout.write(f"Pushed to {push_notice(notice)} browsers and phones")
