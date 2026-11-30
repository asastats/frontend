"""Testing module for :py:mod:`core.views_watchlist`."""

import json
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from api.client import BackendError
from core.views_watchlist import (
    WatchlistRateThrottle,
    change_since,
    priced,
)
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

VIEWS = "core.views_watchlist"
USDC = {"id": 31566704, "unit": "USDC", "name": "USDC", "verified": True}
NOW = 1_800_000_000


def _candle(t, o, c):
    return {"t": t, "o": o, "h": max(o, c), "l": min(o, c), "c": c, "n": 1}


class ChangeSinceTest(TestCase):
    """The 24h move read from hourly candles with gaps."""

    def test_core_views_watchlist_change_from_the_candle_before_a_day_ago(self):
        then = NOW - 86400
        candles = [_candle(then - 7200, 1.0, 2.0), _candle(then + 3600, 2.0, 3.0)]
        # the price in force a day ago is the earlier candle's close
        assert change_since(candles, 3.0, NOW) == 50.0

    def test_core_views_watchlist_change_from_the_open_of_the_hour_a_day_ago(self):
        then = NOW - 86400
        candles = [_candle(then - 1800, 4.0, 5.0)]
        assert change_since(candles, 5.0, NOW) == 25.0

    def test_core_views_watchlist_no_change_inside_the_window_reads_the_first_open(self):
        candles = [_candle(NOW - 600, 2.0, 1.0)]
        assert change_since(candles, 1.0, NOW) == -50.0

    def test_core_views_watchlist_nothing_to_compare_is_none(self):
        assert change_since([], 1.0, NOW) is None
        assert change_since([_candle(NOW, 1.0, 1.0)], None, NOW) is None
        assert change_since([_candle(NOW, 0, 1.0)], 1.0, NOW) is None


class PricedTest(TestCase):
    """Prices in batches, the move from the row chart's candles."""

    def setUp(self):
        cache.clear()

    def test_core_views_watchlist_priced_batches_ids_and_shares_the_chart_cache(self):
        entries = [{"id": i, "unit": f"U{i}", "name": ""} for i in range(1, 103)]
        with (
            mock.patch(
                f"{VIEWS}.client.prices_latest",
                side_effect=lambda ids, quote: [
                    {"asset_id": i, "price": None if i == 2 else 2.0} for i in ids
                ],
            ) as latest,
            mock.patch(
                f"{VIEWS}.cached_candles",
                return_value={"candles": [_candle(NOW - 90000, 1.0, 1.0)], "as_of": NOW},
            ) as candles,
        ):
            rows = priced(entries, "usd")
        assert [len(call.args[0]) for call in latest.call_args_list] == [100, 2]
        assert rows[0] == {
            "id": 1,
            "unit": "U1",
            "name": "",
            "price": 2.0,
            "change": 100.0,
        }
        assert rows[1]["price"] is None and rows[1]["change"] is None
        candles.assert_any_call(
            1, {"interval": "1h", "quote": "usd", "limit": 168, "fill": "false"}
        )

    def test_core_views_watchlist_priced_without_history_has_no_move(self):
        with (
            mock.patch(
                f"{VIEWS}.client.prices_latest",
                return_value=[{"asset_id": 7, "price": 1.5}],
            ),
            mock.patch(f"{VIEWS}.cached_candles", side_effect=BackendError("404")),
        ):
            rows = priced([{"id": 7, "unit": "X", "name": "X"}], "algo")
        assert rows[0]["price"] == 1.5
        assert rows[0]["change"] is None


class WatchlistViewTest(TestCase):
    """Reading, adding and removing, by who is asking."""

    def setUp(self):
        cache.clear()
        patcher = mock.patch(
            f"{VIEWS}.client.prices_latest",
            side_effect=lambda ids, quote: [{"asset_id": i, "price": 1.0} for i in ids],
        )
        self.latest = patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch(
            f"{VIEWS}.cached_candles", return_value={"candles": [], "as_of": NOW}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch(f"{VIEWS}.client.fetch_asset_matches", return_value=[USDC])
        self.matches = patcher.start()
        self.addCleanup(patcher.stop)

    def _sign_in(self, permission=0, watchlist=None):
        user = get_user_model().objects.create_user(
            username="watch@example.com", email="watch@example.com", password="x"
        )
        user.profile.permission = permission
        user.profile.watchlist = watchlist or []
        user.profile.save()
        self.client.force_login(user)
        return user.profile

    def _post(self, name, body):
        return self.client.post(
            reverse(name), data=json.dumps(body), content_type="application/json"
        )

    def test_core_views_watchlist_urls(self):
        assert reverse("watchlist") == "/watchlist/assets/"
        assert reverse("watchlist_remove") == "/watchlist/remove/"
        assert reverse("watchlist_search") == "/watchlist/search/"
        assert reverse("profile_watchlist") == "/profile/watchlist/"

    def test_core_views_watchlist_anonymous_reader_is_told_quietly(self):
        response = self.client.get(reverse("watchlist"))
        assert response.status_code == 200
        assert response.json() == {"signed_in": False}
        self.latest.assert_not_called()

    def test_core_views_watchlist_anonymous_reader_cannot_write_or_search(self):
        assert self._post("watchlist", {"asset_id": 1}).status_code == 403
        assert self._post("watchlist_remove", {"asset_id": 1}).status_code == 403
        assert self.client.get(reverse("watchlist_search"), {"q": "U"}).status_code == 403
        self.matches.assert_not_called()

    def test_core_views_watchlist_get_prices_the_list_in_the_quote(self):
        self._sign_in(watchlist=[{"id": 5, "unit": "FIVE", "name": "Five"}])
        response = self.client.get(reverse("watchlist"), {"quote": "eur"})
        body = response.json()
        assert response.status_code == 200
        assert response["Cache-Control"].startswith("max-age=0")
        assert body["signed_in"] is True
        assert body["size"] == 10
        assert body["quote"] == "eur"
        assert body["csrf"]
        assert body["assets"] == [
            {"id": 5, "unit": "FIVE", "name": "Five", "price": 1.0, "change": None}
        ]
        self.latest.assert_called_once_with([5], "eur")

    def test_core_views_watchlist_get_refuses_an_unknown_quote(self):
        self._sign_in()
        assert self.client.get(reverse("watchlist"), {"quote": "btc"}).status_code == 400

    def test_core_views_watchlist_get_engine_failure_is_503(self):
        self._sign_in(watchlist=[{"id": 5, "unit": "FIVE", "name": "Five"}])
        self.latest.side_effect = BackendError("down")
        with self.assertLogs(VIEWS, level="ERROR"):
            assert self.client.get(reverse("watchlist")).status_code == 503

    def test_core_views_watchlist_get_and_search_are_throttled(self):
        self._sign_in()
        with mock.patch.object(
            WatchlistRateThrottle, "allow_request", return_value=False
        ):
            assert self.client.get(reverse("watchlist")).status_code == 429
            response = self.client.get(reverse("watchlist_search"), {"q": "U"})
            assert response.status_code == 429

    def test_core_views_watchlist_add_stores_the_engine_unit_and_name(self):
        profile = self._sign_in()
        response = self._post("watchlist", {"asset_id": USDC["id"]})
        assert response.status_code == 200
        profile.refresh_from_db()
        assert profile.watchlist == [{"id": USDC["id"], "unit": "USDC", "name": "USDC"}]
        self.matches.assert_called_once_with(str(USDC["id"]), ["assets:lookup"])

    def test_core_views_watchlist_add_twice_keeps_one(self):
        entry = {"id": USDC["id"], "unit": "USDC", "name": "USDC"}
        profile = self._sign_in(watchlist=[entry])
        response = self._post("watchlist", {"asset_id": USDC["id"]})
        assert response.status_code == 200
        assert response.json()["assets"] == [entry]
        self.matches.assert_not_called()
        profile.refresh_from_db()
        assert profile.watchlist == [entry]

    def test_core_views_watchlist_add_past_the_tier_size_is_refused(self):
        full = [{"id": i, "unit": "", "name": ""} for i in range(1, 11)]
        self._sign_in(watchlist=full)
        response = self._post("watchlist", {"asset_id": USDC["id"]})
        assert response.status_code == 409
        assert response.json() == {"error": "limit", "size": 10}

    def test_core_views_watchlist_intro_watches_more(self):
        full = [{"id": i, "unit": "", "name": ""} for i in range(1, 11)]
        self._sign_in(SUBSCRIPTION_TIER_PERMISSIONS["Intro"], watchlist=full)
        response = self._post("watchlist", {"asset_id": USDC["id"]})
        assert response.status_code == 200
        assert response.json()["size"] == 25

    def test_core_views_watchlist_add_refuses_bad_ids_and_bodies(self):
        self._sign_in()
        for body in ({"asset_id": 0}, {"asset_id": True}, {"asset_id": "x"}, {}, [1]):
            assert self._post("watchlist", body).status_code == 400
        response = self.client.post(
            reverse("watchlist"), data="{", content_type="application/json"
        )
        assert response.status_code == 400
        assert self._post("watchlist", {"asset_id": 2**64}).status_code == 400

    def test_core_views_watchlist_add_unknown_asset_is_404(self):
        self._sign_in()
        self.matches.return_value = [{"id": 1, "unit": "OTHER"}]
        assert self._post("watchlist", {"asset_id": 2}).status_code == 404

    def test_core_views_watchlist_add_engine_failure_is_503(self):
        self._sign_in()
        self.matches.side_effect = BackendError("down")
        with self.assertLogs(VIEWS, level="ERROR"):
            assert self._post("watchlist", {"asset_id": 2}).status_code == 503

    def test_core_views_watchlist_add_trims_long_unit_and_name(self):
        profile = self._sign_in()
        self.matches.return_value = [{"id": 9, "unit": "U" * 40, "name": None}]
        self._post("watchlist", {"asset_id": 9})
        profile.refresh_from_db()
        assert profile.watchlist == [{"id": 9, "unit": "U" * 16, "name": ""}]

    def test_core_views_watchlist_remove(self):
        keep = {"id": 1, "unit": "A", "name": "A"}
        profile = self._sign_in(watchlist=[keep, {"id": 2, "unit": "B", "name": "B"}])
        response = self._post("watchlist_remove", {"asset_id": 2})
        assert response.status_code == 200
        assert response.json() == {"assets": [keep], "size": 10}
        profile.refresh_from_db()
        assert profile.watchlist == [keep]
        # an id not on the list is not an error
        assert self._post("watchlist_remove", {"asset_id": 3}).status_code == 200
        assert self._post("watchlist_remove", {"asset_id": "x"}).status_code == 400

    def test_core_views_watchlist_search(self):
        self._sign_in()
        self.matches.return_value = [USDC, {"id": 0, "unit": "ALGO"}] + [
            {"id": i, "unit": None, "name": None} for i in range(1, 20)
        ]
        body = self.client.get(reverse("watchlist_search"), {"q": " usd "}).json()
        self.matches.assert_called_once_with("usd", ["assets:lookup"])
        assert body["assets"][0] == {
            "id": USDC["id"],
            "unit": "USDC",
            "name": "USDC",
            "verified": True,
        }
        assert len(body["assets"]) == 10
        assert all(asset["id"] for asset in body["assets"])

    def test_core_views_watchlist_search_empty_query_asks_nothing(self):
        self._sign_in()
        assert self.client.get(reverse("watchlist_search")).json() == {"assets": []}
        self.matches.assert_not_called()

    def test_core_views_watchlist_search_engine_failure_is_503(self):
        self._sign_in()
        self.matches.side_effect = BackendError("down")
        with self.assertLogs(VIEWS, level="ERROR"):
            response = self.client.get(reverse("watchlist_search"), {"q": "U"})
        assert response.status_code == 503

    def test_core_views_watchlist_page_needs_an_account(self):
        response = self.client.get(reverse("profile_watchlist"))
        assert response.status_code == 302
        assert response["Location"].startswith("/accounts/login/")

    def test_core_views_watchlist_page_renders_the_section(self):
        self._sign_in()
        response = self.client.get(reverse("profile_watchlist"))
        html = response.content.decode()
        assert response.status_code == 200
        assert 'id="watchlist"' in html
        assert "data-watchlist-page" in html
        assert 'data-watchlist="/watchlist/assets/"' in html
        assert "js/watchlist" in html
        assert 'aria-current="page"' in html


def test_core_views_watchlist_both_address_designs_carry_the_section():
    from django.template.loader import get_template

    for name in ("address.html", "address_dynamic.html"):
        source = Path(get_template(name).origin.name).read_text()
        assert '{% include "snippets/watchlist.html" %}' in source
        # after pricechart.js, whose quoteFor it reads
        assert source.index("js/pricechart.js") < source.index("js/watchlist.js")
