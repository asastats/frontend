"""Resolving a reader's layout, and how the cache is keyed on it.

:func:`utils.layouts.layout_for_user` answers "which layout does this reader
get". :class:`TestCacheIsKeyedOnTheLayout` is why that answer may now be
rendered into the page, and :class:`TestCachedPageIsSharedWithinOneLayout` is
why nothing *else* about the reader may be.

**The address page's cache entry is shared between readers on the same
layout.** ``cache_page`` is a *view* decorator, so it runs inside the middleware
stack. ``SessionMiddleware`` adds ``Vary: Cookie`` in its ``process_response``,
which happens *after* ``learn_cache_key`` has already recorded which headers to
key on -- so the entry is stored without varying on the cookie, and the
``Vary: Cookie`` visible on the finished response plays no part in the lookup.
Two readers, two sessions, one cache entry.

The layout escapes that because :meth:`core.views.BaseAddressView.dispatch`
folds it into the cache *key prefix* rather than hoping a header will do it.
That is a deliberate choice over ``vary_on_cookie``, which would key on the
whole cookie and give every session its own entry -- correct, and useless.

Everything else about a reader still has to arrive off the cache. That is the
constraint :class:`core.views.SwapEntryView` was built around, and the reason
its per-user config is a separate non-cached partial.

Two traps to know about before changing any of this:

* **The settings module decides whether the bug is even visible.**
  ``config.settings.development`` uses ``DummyCache``, under which nothing is
  cached and every reader looks correctly isolated. ``frontend/pytest.ini``
  pins ``--ds=config.settings.automated_tests`` (LocMemCache) so the suite sees
  real caching -- a probe run outside that rootdir does not, and will happily
  report that there is no problem.
* **Anonymous-then-authenticated proves nothing.** That pair passes even with
  a leak, because the first request populates the entry and the second is a
  different reader only by luck of ordering. Two *signed-in* readers is the
  case that discriminates.
"""

import json
from pathlib import Path
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.test import Client, RequestFactory

import core.views
from core.views import BaseAddressView
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from utils.layouts import layout_for_user

ADDRESS = "VW55KZ3NF4GDOWI7IPWLGZDFWNXWKSRD5PETRLDABZVU5XPKRJJRK3CBSU"

ASASTATSER = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
INTRO = SUBSCRIPTION_TIER_PERMISSIONS["Intro"]

#: The real bundle payload, so the page renders its full asset list rather than
#: a trimmed stand-in that might not reach the position component at all.
SAMPLE = Path(__file__).parent.parent.parent / "utils/tests/sample_serialized_540A5.json"


@pytest.fixture(scope="module")
def payload():
    """The captured serialized account payload."""
    return json.loads(SAMPLE.read_text())


def _render_patches(payload):
    """Return the collaborator patches an address-page render needs.

    Three of these reach outside the process -- the export status and the
    capabilities context processor both call the API on :8001, and the banner
    picks a sponsor -- and none of them has anything to do with layout. The
    capabilities call is memoized, so without patching it only the test that
    happens to run on a cold cache fails, which is worse than all of them
    failing.

    :param payload: serialized account payload to serve
    :type payload: dict
    :return: tuple of context managers
    """
    return (
        mock.patch("core.views.fetch_and_serialize_account", return_value=payload),
        mock.patch("core.views.check_export_status", return_value={}),
        mock.patch("core.views.weighted_randomized_banner", return_value=None),
        mock.patch("core.context_processors.fetch_capabilities", return_value={}),
    )


def _user(username, permission=0, layout=""):
    """Create a user whose profile carries ``permission`` and ``layout``.

    :return: :class:`User`
    """
    user = get_user_model().objects.create(username=username, email=f"{username}@e.com")
    user.set_password("12345o")
    user.save()
    user.profile.permission = permission
    user.profile.preferred_layout = layout
    user.profile.save()
    return user


def _client_for(user):
    """Return a logged-in client for ``user``.

    The permission provider is patched out because ``login`` triggers a votes
    and permission refresh that would otherwise overwrite the tier under test.

    :return: :class:`Client`
    """
    client = Client()
    with mock.patch("core.models.get_permission_provider") as provider:
        provider.return_value.earned_permission.return_value = 0
        provider.return_value.votes_and_permission.return_value = [
            0,
            user.profile.permission,
        ]
        client.login(username=user.username, password="12345o")
    return client


def _render(user, payload):
    """Return the rendered address page for ``user`` (None for signed out).

    :return: str
    """
    p1, p2, p3, p4 = _render_patches(payload)
    with p1, p2, p3, p4:
        client = _client_for(user) if user else Client()
        return client.get(f"/{ADDRESS}").content.decode()


class TestLayoutResolution:
    """Who gets which layout, before anything renders it."""

    def test_anonymous_reader_gets_the_default(self):
        """Nothing to read and no tier to check, so nothing to decide."""
        assert layout_for_user(AnonymousUser()) == "classic"

    @pytest.mark.django_db
    def test_signed_in_reader_gets_their_choice(self):
        user = _user("layoutctx-1", permission=ASASTATSER, layout="dynamic")

        assert layout_for_user(user) == "dynamic"

    @pytest.mark.django_db
    def test_signed_in_reader_without_a_choice_gets_the_default(self):
        user = _user("layoutctx-3", permission=ASASTATSER)

        assert layout_for_user(user) == "classic"

    def test_a_user_with_no_profile_gets_the_default(self):
        """Signed in, but the profile row is missing.

        Rare and not impossible: a user created outside the signal that makes
        profiles -- a fixture, a data migration, a manual insert. The address
        page is the busiest on the site and must not 500 for them, so "no
        profile to ask" resolves the same way "nobody is asking" does.
        """

        class _Profileless:
            is_authenticated = True

        assert layout_for_user(_Profileless()) == "classic"

    def test_a_request_without_a_user_gets_the_default(self):
        """`AuthenticationMiddleware` absent, or a bare `RequestFactory`.

        The view passes `getattr(request, "user", None)`, so this is the value
        it hands over. Raising here would turn a middleware ordering change into
        a 500 on the address page.
        """
        assert layout_for_user(None) == "classic"

    @pytest.mark.django_db
    def test_lapsed_tier_falls_back(self):
        """The gate is re-checked on read, not only when the choice is saved."""
        user = _user("layoutctx-2", permission=0, layout="dynamic")

        assert layout_for_user(user) == "classic"


class TestCachedViewCarriesOnlyTheLayout:
    """The layout is the *only* reader-derived value this context may carry.

    It may carry that one because the cache key accounts for it. Nothing else
    about the reader is in the key, so nothing else may be in the context --
    their addresses, their router, their tier all belong to whoever asks next.
    """

    def _context(self, payload, layout="classic"):
        """Build the view's context directly, bypassing dispatch.

        :return: dict
        """
        view = BaseAddressView()
        view.request = RequestFactory().get(f"/{ADDRESS}")
        view.args = (ADDRESS,)
        view.kwargs = {}
        view.addresses = ADDRESS
        view.layout = layout
        p1, p2, p3, p4 = _render_patches(payload)
        with p1, p2, p3, p4:
            return view.get_context_data()

    def test_the_context_carries_the_layout(self, payload):
        assert self._context(payload, "dynamic")["layout"] == "dynamic"

    def test_the_context_carries_the_compact_flag(self, payload):
        assert self._context(payload, "dynamic-compact")["compact"] is True

    def test_the_compact_flag_is_false_for_a_full_layout(self, payload):
        assert self._context(payload, "dynamic")["compact"] is False

    def test_the_context_carries_nothing_else_about_the_reader(self, payload):
        """A `RequestFactory` request has no `.user`, and that must be fine.

        The assertion is the absence of an `AttributeError`. Reading the user
        inside `get_context_data` is precisely how per-reader state gets into a
        shared entry; the layout is resolved once in `dispatch`, where it can
        also reach the cache key, and never here.
        """
        context = self._context(payload)

        assert context["url_value"] == ADDRESS


@pytest.mark.django_db
class TestCacheIsKeyedOnTheLayout:
    """Two layouts, two entries -- and no path between them.

    The failure this replaces: the layout was a registry entry that rendered
    the same page, so choosing the new design changed nothing on screen. A
    layout that does not reach the markup is not a layout, and a layout that
    reaches the markup without reaching the cache key is a leak.
    """

    def test_readers_on_different_layouts_get_different_pages(self, payload):
        """The whole point. If these ever match, the layout stopped mattering."""
        cache.clear()
        money = _user("layoutkey-1", permission=ASASTATSER, layout="dynamic")
        classic = _user("layoutkey-2", permission=ASASTATSER, layout="classic")

        assert _render(money, payload) != _render(classic, payload)

    def test_a_subscribers_page_is_not_served_to_a_free_reader(self, payload):
        """A warmed paid entry must be unreachable from below the gate.

        The subscriber goes first *on purpose*: their render populates the
        `layout-dynamic` entry, and the free reader must miss it rather
        than inherit it. This is the shared-cache bug's shape, closed by
        construction -- the key prefix is built from the *normalized* layout, so
        an unentitled reader resolves to `classic` before a key exists.
        """
        cache.clear()
        subscriber = _user("layoutkey-3", permission=ASASTATSER, layout="dynamic")
        free = _user("layoutkey-4", permission=0, layout="dynamic")
        paid_html = _render(subscriber, payload)
        free_html = _render(free, payload)

        assert paid_html != free_html
        # Not compared with the anonymous page any more. It used to be, and that
        # assertion was the shared-cache bug written down as a requirement: a
        # signed-in free reader may export and an anonymous visitor may not, so
        # the two pages differ by the CSV export link and now key differently.
        # See TestCacheIsKeyedOnEntitlementToo below.
        assert free_html == _render(
            _user("layoutkey-4b", permission=0, layout="dynamic"), payload
        )

    def test_a_lapsed_subscriber_drops_back_to_the_default_page(self, payload):
        """Their saved choice survives; the page it resolves to does not.

        Compared against a reader of the same tier with no saved choice, not
        against the anonymous page. The anonymous page differs by the CSV export
        link now -- see TestCacheIsKeyedOnEntitlementToo -- and comparing with
        it would confuse "fell back to design 1" with "was treated as signed
        out", which are very different failures.
        """
        cache.clear()
        lapsed = _user("layoutkey-5", permission=INTRO, layout="dynamic-compact")
        plain = _user("layoutkey-5b", permission=INTRO, layout="")

        assert _render(lapsed, payload) == _render(plain, payload)
        assert lapsed.profile.preferred_layout == "dynamic-compact"

    def test_the_default_page_is_still_the_untouched_one(self, payload):
        """Design 1 is `frontend-before` plus the fold, and nothing else.

        Named here because the cache key is the mechanism that lets designs 2
        and 3 exist without a single line of theirs reaching this page.
        """
        cache.clear()
        html = _render(None, payload)

        assert "data-pid" not in html
        assert "js/pins.js" not in html
        assert "js/showmore.js" in html


@pytest.mark.django_db
class TestCachedPageIsSharedWithinOneLayout:
    """The constraint that keeps everything *else* per-reader off this page.

    Not a wish -- a demonstration of current behaviour. Anything besides the
    layout rendered into an address template is handed to the next reader on
    that layout, so the pins and the saved order live in `localStorage` and
    never reach the server.

    If these tests ever fail, the caching changed. That is good news, not a
    regression: check whether the view gained ``vary_on_cookie`` or moved to
    middleware-level caching, and if so more per-reader state can be rendered
    inline after all. Do not "fix" them by weakening the assertion.
    """

    def test_two_readers_on_one_layout_share_one_entry(self, payload):
        """The discriminating case: two *signed-in* readers, in order.

        Their sessions differ, their profiles differ, and the second is served
        the first's bytes. An anonymous-then-authenticated pair would pass here
        even with a leak present, which is why that pairing is not the test.
        """
        cache.clear()
        first = _user("layoutiso-2", INTRO)
        second = _user("layoutiso-3", INTRO)
        p1, p2, p3, p4 = _render_patches(payload)
        with p1, p2, p3, p4:
            client_one = _client_for(first)
            first_html = client_one.get(f"/{ADDRESS}").content.decode()
            client_two = _client_for(second)
            second_html = client_two.get(f"/{ADDRESS}").content.decode()

        assert (
            client_one.cookies["sessionid"].value != client_two.cookies["sessionid"].value
        ), "the two clients shared a session; the test proves nothing"
        assert first_html == second_html, (
            "the address page no longer shares a cache entry between readers on "
            "one layout -- see this class's docstring before changing anything"
        )

    def test_the_vary_header_does_not_key_the_entry(self, payload):
        """`Vary: Cookie` is on the response and plays no part in the lookup.

        This is the whole trap in one assertion. ``cache_page`` is a view
        decorator, so ``learn_cache_key`` runs before ``SessionMiddleware``
        appends ``Vary: Cookie`` -- the header is on the finished response, and
        reading it as evidence of per-reader keying is exactly the mistake this
        module exists to stop someone repeating. It is also why the layout is
        folded into the key prefix instead of being varied on.
        """
        cache.clear()
        first = _user("layoutvary-1", INTRO)
        second = _user("layoutvary-2", INTRO)
        p1, p2, p3, p4 = _render_patches(payload)
        with p1, p2, p3, p4:
            one = _client_for(first).get(f"/{ADDRESS}")
            two = _client_for(second).get(f"/{ADDRESS}")

        assert "Cookie" in one.headers.get("Vary", "")
        assert one.content == two.content, "Vary now keys the entry; see the docstring"

    def test_the_page_still_renders_entries(self, payload):
        """Guards the equality assertions from passing on an empty page.

        Two identical error pages would satisfy every comparison above.
        Counted on `.fitem` rather than `.position`: design 1 is the untouched
        old page and has no position component -- that belongs to the
        dynamic designs.
        """
        cache.clear()
        html = _render(None, payload)

        assert html.count('class="fitem') > 1

    def test_the_suite_runs_with_caching_switched_on(self):
        """Guards the guard.

        ``config.settings.development`` uses ``DummyCache``, under which every
        test in this class passes vacuously and the page looks perfectly
        isolated. ``frontend/pytest.ini`` pins the automated-test settings for
        this reason; a probe run outside that rootdir does not get them.
        """
        from django.conf import settings

        backend = settings.CACHES["default"]["BACKEND"]

        assert (
            "dummy" not in backend.lower()
        ), f"caching is disabled ({backend}); this module cannot detect anything"


@pytest.mark.django_db
class TestCacheIsKeyedOnEntitlementToo:
    """The layout is not the only per-reader thing this page renders.

    The header carries a Historic data link and a CSV export link, each behind
    its own gate. Keyed on the layout alone, an anonymous visitor and a
    signed-in reader shared one entry -- both resolve to `classic` -- so
    whichever asked first decided what everyone saw until it expired: an
    anonymous request hid the export link from every signed-in reader, and a
    signed-in one offered it to visitors who cannot use it.

    The reader who warms the entry goes *first* in each test on purpose. That
    is the only order in which the bug shows: with the wrong key the second
    reader inherits the first one's page, and an assertion that rendered them
    the other way round would pass against it.
    """

    def test_an_anonymous_page_is_not_served_to_a_signed_in_reader(self, payload):
        """The reported symptom, in the order that produces it."""
        cache.clear()
        anonymous = _render(None, payload)
        signed_in = _render(_user("entkey-1", permission=0), payload)

        assert "CSV export" not in anonymous
        assert "CSV export" in signed_in, (
            "the signed-in reader was served the anonymous page, so the export "
            "link they are entitled to is missing"
        )

    def test_a_signed_in_page_is_not_served_to_an_anonymous_visitor(self, payload):
        """The same leak in the other direction, which is the worse one.

        Offering an export link to somebody who cannot use it sends them to a
        page that turns them away.
        """
        cache.clear()
        signed_in = _render(_user("entkey-2", permission=0), payload)
        anonymous = _render(None, payload)

        assert "CSV export" in signed_in
        assert "CSV export" not in anonymous

    def test_readers_who_see_the_same_page_still_share_an_entry(self, payload):
        """The key must separate by entitlement, not by reader.

        Two readers with the same answers to both gates get one entry between
        them -- otherwise this is session-keyed caching with extra steps, which
        is what folding the gates into the prefix exists to avoid.
        """
        cache.clear()
        first = _user("entkey-3", permission=0)
        second = _user("entkey-4", permission=0)

        assert _render(first, payload) == _render(second, payload)

    def test_the_historic_gate_separates_entries_as_well(self, payload):
        """Two gates, both in the key.

        A free reader may export and may not open the widget; a subscriber may
        do both. They differ by the Historic data link alone, which is enough to
        need separate entries.
        """
        cache.clear()
        free = _render(_user("entkey-5", permission=0), payload)
        subscriber = _render(_user("entkey-6", permission=ASASTATSER), payload)

        assert "Historic data" not in free
        assert "Historic data" in subscriber

    def test_the_pnl_gate_is_in_the_key(self, mocker):
        """The P&L button and its processing or ready state sit behind a third gate."""
        from core.views import BaseAddressView

        view = BaseAddressView()
        view.addresses = ADDRESS
        request = mocker.MagicMock()
        mocker.patch("core.views.export_access", return_value=True)
        mocker.patch("core.views.historic_access", return_value=False)
        gate = mocker.patch("core.views.pnl_access", return_value=True)

        assert view._entitlement_key(request) == "e1h0p1"
        gate.return_value = False
        assert view._entitlement_key(request) == "e1h0p0"
        gate.assert_called_with(request.user.profile, 1)


@pytest.mark.django_db
class TestCacheIsKeyedOnTheHoldings:
    """A page rendered under one set of holdings is never handed out as another.

    **This is what makes the live refresh's reload mean anything.** The widget
    answers a changed holdings fingerprint with a reload, because an
    out-of-band swap can only reach a row the reader's page already has -- a
    bought asset has nowhere to arrive and a sold one is never mentioned. A
    reload served out of the entry that prompted it would show the same stale
    rows and send the reader round the loop for nothing.

    The dynamic layout throughout, because it is the one that renders the
    attribute and the only one the live refresh polls on.
    """

    def test_a_page_is_rerendered_when_its_holdings_change(self, payload, mocker):
        """The account transacted, so the entry rendered before it must not be
        the one the reload is answered with."""
        cache.clear()
        reader = _user("holdingskey-1", permission=ASASTATSER, layout="dynamic")
        fingerprint = mocker.patch(
            "core.views.cached_live_holdings", return_value="beef1234"
        )
        before = _render(reader, payload)

        fingerprint.return_value = "cafe5678"
        after = _render(reader, payload)

        assert 'data-holdings="beef1234"' in before
        assert 'data-holdings="cafe5678"' in after

    def test_readers_still_share_an_entry_while_the_holdings_stand(self, payload, mocker):
        """**A price move is not a re-render.** This is most blocks for most
        pages, so a key that followed anything block-volatile would defeat the
        cache entirely and make every reader pay for a full page build.
        """
        cache.clear()
        one = _user("holdingskey-2", permission=ASASTATSER, layout="dynamic")
        two = _user("holdingskey-3", permission=ASASTATSER, layout="dynamic")
        mocker.patch("core.views.cached_live_holdings", return_value="beef1234")
        built = mocker.spy(BaseAddressView, "get_context_data")

        _render(one, payload)
        _render(two, payload)

        assert built.call_count == 1

    def test_an_unreadable_redis_still_renders_the_page(self, payload, mocker):
        """**The address page does not render from this key.** It renders from
        the engine's API, so a Redis that will not answer must cost a live
        reader their reload signal and nothing else -- which is the behaviour
        that existed before any of this.
        """
        cache.clear()
        reader = _user("holdingskey-4", permission=ASASTATSER, layout="dynamic")
        mocker.patch("core.views.redis_instance", side_effect=ConnectionError("down"))

        assert 'data-holdings=""' in _render(reader, payload)

    def test_an_unwatched_page_keys_exactly_as_it_did(self, payload, mocker):
        """Every page nobody watches has no fingerprint at all, and the whole
        mechanism costs it one Redis field lookup."""
        cache.clear()
        reader = _user("holdingskey-5", permission=ASASTATSER, layout="dynamic")
        mocker.patch("core.views.cached_live_holdings", return_value="")

        assert 'data-holdings=""' in _render(reader, payload)


@pytest.mark.django_db
class TestCacheIsKeyedOnTheFiat:
    """The reader's fiat is rendered into the page, so it is in the key."""

    @pytest.fixture(autouse=True)
    def eur_rate(self, mocker):
        return mocker.patch("utils.fiat.latest_rates", return_value={"EUR": 0.5})

    @staticmethod
    def _fiat_user(username, code):
        user = _user(username, permission=INTRO)
        user.profile.fiat = code
        user.profile.save()
        return user

    def test_a_eur_page_is_not_served_to_a_usd_reader(self, payload):
        cache.clear()
        eur_html = _render(self._fiat_user("fiatkey-1", "EUR"), payload)
        usd_html = _render(self._fiat_user("fiatkey-2", "USD"), payload)

        assert 'data-fiat="EUR" data-fiat-rate="0.5"' in eur_html
        assert 'data-fiat="USD" data-fiat-rate="1.0"' in usd_html
        assert eur_html != usd_html

    def test_readers_on_one_fiat_still_share_an_entry(self, payload):
        cache.clear()
        first = _render(self._fiat_user("fiatkey-3", "EUR"), payload)
        second = _render(self._fiat_user("fiatkey-4", "EUR"), payload)

        assert first == second

    def test_without_a_published_rate_a_eur_reader_gets_the_usd_page(
        self, payload, eur_rate
    ):
        cache.clear()
        eur_rate.return_value = {}
        eur_html = _render(self._fiat_user("fiatkey-5", "EUR"), payload)
        usd_html = _render(self._fiat_user("fiatkey-6", "USD"), payload)

        assert eur_html == usd_html

    def test_the_eur_page_labels_its_figures_in_eur(self, payload):
        cache.clear()
        html = _render(self._fiat_user("fiatkey-7", "EUR"), payload)

        assert " EUR/ALGO" in html
        assert " USD/ALGO" not in html

    def test_the_dynamic_page_offers_the_readers_fiat(self, payload):
        cache.clear()
        user = _user("fiatkey-8", permission=ASASTATSER, layout="dynamic")
        user.profile.fiat = "EUR"
        user.profile.save()
        html = _render(user, payload)

        assert '<button type="button" data-ccy="EUR" aria-pressed="false">EUR</button>' in html
        assert " EUR/ALGO" in html
        assert " USD/ALGO" not in html


@pytest.mark.django_db
class TestCacheIsKeyedOnTheTooltips:
    """The reader's tooltip setting is rendered into the page, so it is in the key."""

    MARKER = "<span hidden data-tooltips-off></span>"

    @staticmethod
    def _tips_user(username, show, layout=""):
        user = _user(username, permission=ASASTATSER, layout=layout)
        user.profile.show_tooltips = show
        user.profile.save()
        return user

    def test_a_page_without_tooltips_is_not_served_to_a_reader_with_them(self, payload):
        cache.clear()
        off_html = _render(self._tips_user("tipskey-1", False), payload)
        on_html = _render(self._tips_user("tipskey-2", True), payload)

        assert self.MARKER in off_html
        assert self.MARKER not in on_html

    def test_a_page_with_tooltips_is_not_served_to_a_reader_without_them(self, payload):
        cache.clear()
        on_html = _render(self._tips_user("tipskey-3", True), payload)
        off_html = _render(self._tips_user("tipskey-4", False), payload)

        assert self.MARKER not in on_html
        assert self.MARKER in off_html

    def test_readers_without_tooltips_still_share_an_entry(self, payload):
        cache.clear()
        first = _render(self._tips_user("tipskey-5", False), payload)
        second = _render(self._tips_user("tipskey-6", False), payload)

        assert first == second

    def test_a_signed_out_reader_gets_tooltips(self, payload):
        cache.clear()

        assert self.MARKER not in _render(None, payload)

    def test_the_dynamic_page_carries_the_marker_too(self, payload):
        cache.clear()
        html = _render(self._tips_user("tipskey-7", False, layout="dynamic"), payload)

        assert self.MARKER in html

    def test_a_reader_without_a_profile_gets_tooltips(self):
        user = mock.Mock(is_authenticated=True, spec=["is_authenticated"])

        assert core.views._shows_tooltips(user) is True

    def test_no_user_at_all_gets_tooltips(self):
        assert core.views._shows_tooltips(None) is True


@pytest.mark.django_db
class TestCacheIsKeyedOnDirectPrices:
    """Direct-pools-only prices change the payload, so they are in the key."""

    MARKER = "Priced from direct ALGO pools only."

    @staticmethod
    def _direct_user(username, direct, permission=ASASTATSER, layout=""):
        user = _user(username, permission=permission, layout=layout)
        user.profile.direct_prices = direct
        user.profile.save()
        return user

    def test_a_direct_page_is_not_served_to_a_routed_reader(self, payload):
        cache.clear()
        direct_html = _render(self._direct_user("directkey-1", True), payload)
        routed_html = _render(self._direct_user("directkey-2", False), payload)

        assert self.MARKER in direct_html
        assert self.MARKER not in routed_html

    def test_direct_readers_still_share_an_entry(self, payload):
        cache.clear()
        first = _render(self._direct_user("directkey-3", True), payload)
        second = _render(self._direct_user("directkey-4", True), payload)

        assert first == second

    def test_below_asastatser_the_setting_is_ignored(self, payload):
        cache.clear()
        html = _render(self._direct_user("directkey-5", True, permission=INTRO), payload)

        assert self.MARKER not in html

    def test_the_dynamic_page_carries_the_label_too(self, payload):
        cache.clear()
        html = _render(self._direct_user("directkey-6", True, layout="dynamic"), payload)

        assert self.MARKER in html

    def test_the_engine_is_asked_for_direct_prices(self, payload):
        cache.clear()
        user = self._direct_user("directkey-7", True)
        p1, p2, p3, p4 = _render_patches(payload)
        with p1 as mocked, p2, p3, p4:
            _client_for(user).get(f"/{ADDRESS}")

        assert mocked.call_args.kwargs["direct"] is True

    def test_signed_out_and_profileless_readers_get_routed_prices(self):
        user = mock.Mock(is_authenticated=True, spec=["is_authenticated"])

        assert core.views._uses_direct_prices(user) is False
        assert core.views._uses_direct_prices(None) is False


@pytest.mark.django_db
class TestCacheIsKeyedOnTheAppClient:
    """The ASA Stats app and a browser never share an address page entry."""

    APP_UA = "Mozilla/5.0 (Linux; Android 16; wv) ASAStatsApp/1.1.0 (android)"

    def _render_as(self, payload, user_agent):
        p1, p2, p3, p4 = _render_patches(payload)
        with p1, p2, p3, p4:
            client = Client(HTTP_USER_AGENT=user_agent)
            return client.get(f"/{ADDRESS}").content.decode()

    def test_an_app_page_is_not_served_to_a_browser(self, payload):
        cache.clear()
        assert 'class="in-app' in self._render_as(payload, self.APP_UA)

        assert "in-app" not in _render(None, payload)

    def test_a_browser_page_is_not_served_to_the_app(self, payload):
        cache.clear()
        assert "in-app" not in _render(None, payload)

        assert 'class="in-app' in self._render_as(payload, self.APP_UA)


@pytest.mark.django_db
class TestBrowserCacheForSignedInReaders:
    """The browser must revalidate a signed-in reader's page (B2, 2026-10-31)."""

    def _get(self, user, payload):
        p1, p2, p3, p4 = _render_patches(payload)
        with p1, p2, p3, p4:
            client = _client_for(user) if user else Client()
            return client.get(f"/{ADDRESS}")

    def test_signed_in_page_is_private_and_still_shared_on_the_server(
        self, payload, mocker
    ):
        cache.clear()
        one = _user("browsercache-1", permission=ASASTATSER, layout="dynamic")
        two = _user("browsercache-2", permission=ASASTATSER, layout="dynamic")
        mocker.patch("core.views.cached_live_holdings", return_value="cafe")
        built = mocker.spy(BaseAddressView, "get_context_data")

        first = self._get(one, payload)
        second = self._get(two, payload)

        for response in (first, second):
            assert "private" in response["Cache-Control"]
            assert "max-age=0" in response["Cache-Control"]
        assert built.call_count == 1

    def test_anonymous_page_keeps_the_browser_cache(self, payload):
        cache.clear()
        response = self._get(None, payload)

        assert "private" not in response.get("Cache-Control", "")
