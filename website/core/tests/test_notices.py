"""Testing module for staff notices (#33, #34): model, view and commands."""

from datetime import timedelta
from io import StringIO
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from core.models import Notice
from core.views_notices import CACHE_KEY, active_notices
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from widgets.inhouse.alerts.models import NativePushDevice, PushSubscription

URL = "/notices/active/"
NOTIFY = "widgets.inhouse.alerts.push.notify"
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


def _user(name, permission=0, votes=0):
    user = get_user_model().objects.create_user(
        username=name, email=f"{name}@example.com", password="x"
    )
    user.profile.permission = permission
    user.profile.votes = votes
    user.profile.save()
    return user


def _notice(audience="everyone", **fields):
    return Notice.objects.create(text=f"{audience} notice", audience=audience, **fields)


def _texts(client=None):
    response = (client or Client()).get(URL)
    assert response.status_code == 200
    return [notice["text"] for notice in response.json()["notices"]]


def _call(*args):
    out = StringIO()
    call_command(*args, stdout=out)
    return out.getvalue()


class TestNoticeModel:
    def test_str(self):
        assert str(_notice()) == f"{Notice.objects.get().pk} everyone everyone notice"

    @pytest.mark.parametrize("link", ["", "  ", "/dao/", "/subscriptions/#cluster"])
    def test_clean_link_accepts_site_paths(self, link):
        assert Notice.clean_link(link) == link.strip()

    @pytest.mark.parametrize(
        "link", ["dao/", "//evil.example/", "/\\evil", "https://x.example/", "/a b"]
    )
    def test_clean_link_refuses_anything_else(self, link):
        with pytest.raises(ValidationError):
            Notice.clean_link(link)

    def test_clean_link_of_none_is_empty(self):
        assert Notice.clean_link(None) == ""

    def test_everyone_reaches_signed_out_readers(self):
        assert Notice(audience="everyone").reaches(None)
        assert not Notice(audience="governors").reaches(None)
        assert not Notice(audience="intro").reaches(None)

    def test_governors_are_profiles_with_votes(self):
        notice = Notice(audience="governors")
        assert notice.reaches(_user("gov", votes=1).profile)
        assert not notice.reaches(
            _user("rich", permission=SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]).profile
        )

    @pytest.mark.parametrize("tier", ["Intro", "Asastatser", "Professional", "Cluster"])
    def test_tier_audience_is_that_tier_and_up(self, tier):
        notice = Notice(audience=tier.lower())
        floor = SUBSCRIPTION_TIER_PERMISSIONS[tier]
        assert notice.reaches(_user("at", permission=floor).profile)
        assert not notice.reaches(_user("below", permission=floor - 1).profile)


class TestNoticesView:
    def test_url_name(self):
        assert reverse("notices") == URL

    def test_never_cached_json(self):
        _notice(link="/dao/")
        response = Client().get(URL)
        assert "no-store" in response["Cache-Control"]
        notice = Notice.objects.get()
        assert response.json() == {
            "notices": [{"id": notice.pk, "text": notice.text, "link": "/dao/"}]
        }

    def test_post_is_refused(self):
        assert Client().post(URL).status_code == 405

    def test_each_reader_gets_only_their_audience(self):
        for audience in ("everyone", "governors", "asastatser"):
            _notice(audience)
        assert _texts() == ["everyone notice"]

        client = Client()
        client.force_login(_user("gov", votes=5))
        assert set(_texts(client)) == {"everyone notice", "governors notice"}

        client = Client()
        client.force_login(
            _user("sub", permission=SUBSCRIPTION_TIER_PERMISSIONS["Professional"])
        )
        assert set(_texts(client)) == {"everyone notice", "asastatser notice"}

    def test_waiting_and_ended_notices_are_not_shown(self):
        now = timezone.now()
        _notice(starts=now + timedelta(hours=1))
        _notice(ends=now - timedelta(seconds=1))
        _notice("intro")
        Notice.objects.filter(audience="intro").update(audience="everyone", text="on")
        assert _texts() == ["on"]

    def test_active_notices_are_cached_and_dropped_once_ended(self):
        notice = _notice(ends=timezone.now() + timedelta(hours=1))
        assert _texts() == ["everyone notice"]
        assert cache.get(CACHE_KEY) == [notice]
        Notice.objects.all().delete()
        assert _texts() == ["everyone notice"]
        notice.ends = timezone.now() - timedelta(seconds=1)
        cache.set(CACHE_KEY, [notice], 60)
        assert _texts() == []

    def test_active_notices_newest_first(self):
        now = timezone.now()
        old = _notice(starts=now - timedelta(days=2))
        new = _notice(starts=now - timedelta(days=1))
        assert active_notices() == [new, old]


class TestBaseTemplate:
    def test_every_page_has_the_empty_notices_box_and_script(self):
        _notice()
        html = Client().get(reverse("about")).content.decode()
        assert 'id="id-notices"' in html
        assert f'data-notices-url="{URL}"' in html
        assert "js/notices.js" in html
        assert "everyone notice" not in html


class TestNoticeAdd:
    def test_adds_a_notice_and_clears_the_cache(self):
        cache.set(CACHE_KEY, [], 60)
        out = _call(
            "noticeadd", " Voting is open ", "--audience", "governors", "--link", "/dao/",
            "--ends", "2099-12-07 12:22",
        )
        notice = Notice.objects.get()
        assert out == f"Notice {notice.pk} added for Governors\n"
        assert (notice.text, notice.audience, notice.link) == (
            "Voting is open", "governors", "/dao/",
        )
        assert notice.ends.isoformat() == "2099-12-07T12:22:00+00:00"
        assert notice.pushed_at is None
        assert cache.get(CACHE_KEY) is None

    def test_starts_takes_a_plain_date(self):
        _call("noticeadd", "Later", "--starts", "2099-01-02")
        assert Notice.objects.get().starts.isoformat() == "2099-01-02T00:00:00+00:00"

    @pytest.mark.parametrize(
        "args, message",
        [
            (["  "], "empty"),
            (["x" * 501], "longer than 500"),
            (["x", "--link", "https://x.example/"], "path on this site"),
            (["x", "--ends", "tomorrow"], "Not a date"),
            (["x", "--starts", "2099-01-02", "--ends", "2099-01-01"], "end before"),
            (["x", "--starts", "2099-01-02", "--push"], "can't be pushed"),
        ],
    )
    def test_refuses_bad_input(self, args, message):
        with pytest.raises(CommandError, match=message):
            _call("noticeadd", *args)
        assert not Notice.objects.exists()

    def test_push_reaches_opted_in_readers_of_the_audience_only(self):
        gov = _user("gov", votes=1)
        PushSubscription.objects.create(
            user=gov, endpoint="https://push.example/1", p256dh="k", auth="a"
        )
        NativePushDevice.objects.create(user=gov, token="t1", platform="android")
        plain = _user("plain")
        PushSubscription.objects.create(
            user=plain, endpoint="https://push.example/2", p256dh="k", auth="a"
        )
        _user("gov-without-push", votes=1)

        with mock.patch(NOTIFY, return_value=2) as notify:
            out = _call("noticeadd", "Vote", "--audience", "governors", "--push")
        notice = Notice.objects.get()
        notify.assert_called_once_with(
            gov,
            {"title": "ASA Stats", "body": "Vote", "tag": f"notice-{notice.pk}", "url": "/"},
        )
        assert out.endswith("Pushed to 2 browsers and phones\n")
        assert notice.pushed_at is not None

    def test_push_to_everyone_opens_the_link(self):
        reader = _user("reader")
        PushSubscription.objects.create(
            user=reader, endpoint="https://push.example/1", p256dh="k", auth="a"
        )
        with mock.patch(NOTIFY, return_value=1) as notify:
            _call("noticeadd", "News", "--link", "/features/", "--push")
        assert notify.call_args.args[1]["url"] == "/features/"


class TestNoticeListAndEnd:
    def test_list_shows_states_and_hides_ended_unless_all(self):
        now = timezone.now()
        _notice(link="/dao/", pushed_at=now)
        _notice("governors", starts=now + timedelta(days=1), ends=now + timedelta(days=2))
        _notice("intro", ends=now - timedelta(days=1))
        out = _call("noticelist")
        assert "showing pushed\teveryone\tends -\teveryone notice [/dao/]" in out
        assert "waiting\tgovernors\tends " in out
        assert "intro" not in out
        assert "ended\tintro" in _call("noticelist", "--all")

    def test_end_ends_now_and_clears_the_cache(self):
        notice = _notice()
        cache.set(CACHE_KEY, [notice], 60)
        assert _call("noticeend", str(notice.pk)) == f"Notice {notice.pk} ended\n"
        notice.refresh_from_db()
        assert notice.ends <= timezone.now()
        assert cache.get(CACHE_KEY) is None
        assert _texts() == []

    def test_end_of_an_unknown_notice(self):
        with pytest.raises(CommandError, match="No notice 99"):
            _call("noticeend", "99")
