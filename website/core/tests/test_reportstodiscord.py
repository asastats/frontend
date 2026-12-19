"""Testing module for :py:mod:`core.management.commands.reportstodiscord`."""

from io import StringIO
from unittest import mock

import pytest
import requests
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command

from assetfeedback.models import AssetFeedback
from core.management.commands.reportstodiscord import MAX_POSTS, MAX_TEXT
from languages.models import TranslationReport

URL = "https://discord.test/api/webhooks/1/secret-token"
POST = "core.management.commands.reportstodiscord.requests.post"

pytestmark = pytest.mark.django_db


@pytest.fixture
def discord(settings):
    settings.REPORTS_DISCORD_WEBHOOK_URL = URL
    with mock.patch(POST, return_value=mock.Mock(ok=True)) as mocked:
        yield mocked


def _asset_report(**kwargs):
    return AssetFeedback.objects.create(
        **{"asset_id": 505, "kind": "staking", "details": "a pool", **kwargs}
    )


def _translation_report(**kwargs):
    user, _ = User.objects.get_or_create(username="secretreader")
    return TranslationReport.objects.create(
        **{"reporter": user, "language": "hr", "page": "/faq/", "note": "n", **kwargs}
    )


def _contents(discord):
    return [call.kwargs["json"]["content"] for call in discord.call_args_list]


class TestCoreReportsToDiscordCommand:
    """Testing class for the ``reportstodiscord`` management command."""

    def test_core_reportstodiscord_posts_every_open_report_once(self, discord):
        _asset_report(link="https://example.com/pool")
        _asset_report(status=AssetFeedback.Status.ACCEPTED)
        _translation_report(note="Wrong word")
        _translation_report(handled=True)
        call_command("reportstodiscord")
        asset, translation = _contents(discord)
        assert "asset 505 (web)" in asset and "a pool" in asset
        assert "https://example.com/pool" in asset
        assert "hr" in translation and "/faq/\nWrong word" in translation
        assert discord.call_args.args == (URL,)
        call_command("reportstodiscord")
        assert discord.call_count == 2

    def test_core_reportstodiscord_leaves_personal_data_out(self, discord):
        _asset_report(contact="me@example.com", reporter_address="VW55KZ3NF4")
        _translation_report()
        call_command("reportstodiscord")
        contents = _contents(discord)
        assert "Left for us: contact and address" in contents[0]
        for private in ("me@example.com", "VW55KZ3NF4", "secretreader"):
            assert private not in "".join(contents)

    def test_core_reportstodiscord_names_the_app_as_source(self, discord):
        _asset_report(source=AssetFeedback.Source.APP)
        call_command("reportstodiscord")
        (content,) = _contents(discord)
        assert "asset 505 (app)" in content and "a pool" in content

    def test_core_reportstodiscord_readers_cannot_format_or_ping(self, discord):
        _asset_report(details="``` @everyone " + "x" * 3000)
        call_command("reportstodiscord")
        payload = discord.call_args.kwargs["json"]
        assert payload["allowed_mentions"] == {"parse": []}
        assert payload["content"].count("```") == 2
        assert MAX_TEXT < len(payload["content"]) <= 2000

    def test_core_reportstodiscord_failed_report_waits_without_naming_the_url(
        self, discord
    ):
        first, second = _asset_report(), _asset_report()
        discord.side_effect = [
            mock.Mock(ok=True),
            requests.ConnectionError(f"cannot reach {URL}"),
        ]
        with pytest.raises(CommandError) as error:
            call_command("reportstodiscord")
        assert str(error.value) == "Discord did not take the report: ConnectionError"
        first.refresh_from_db()
        second.refresh_from_db()
        assert (first.posted, second.posted) == (True, False)
        discord.side_effect = [mock.Mock(ok=False, status_code=429)]
        with pytest.raises(CommandError, match="HTTP 429"):
            call_command("reportstodiscord")

    def test_core_reportstodiscord_posts_a_flood_in_portions(self, discord):
        for _ in range(MAX_POSTS + 2):
            _asset_report()
        call_command("reportstodiscord")
        assert discord.call_count == MAX_POSTS
        call_command("reportstodiscord")
        assert discord.call_count == MAX_POSTS + 2

    def test_core_reportstodiscord_does_nothing_without_a_webhook(
        self, discord, settings
    ):
        settings.REPORTS_DISCORD_WEBHOOK_URL = ""
        report = _asset_report()
        call_command("reportstodiscord")
        with pytest.raises(CommandError):
            call_command("reportstodiscord", "--test")
        report.refresh_from_db()
        assert not discord.called and not report.posted

    def test_core_reportstodiscord_test_posts_no_report(self, discord):
        report, out = _asset_report(), StringIO()
        call_command("reportstodiscord", "--test", stdout=out)
        report.refresh_from_db()
        assert out.getvalue() == "Posted.\n" and not report.posted
        assert _contents(discord) == ["Test: reader reports arrive here."]
