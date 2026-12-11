"""No page may throw while it loads.

An uncaught exception in a page script is not a local failure. jQuery runs
every ``$(fn)`` callback off one Deferred, and a callback that throws abandons
the rest of the queue -- so one broken line in a shared script silently
disables every page script registered after it, across the whole site.

That is exactly what the Materialize-to-DaisyUI migration produced twice, in
``mainSite``, which runs on every page:

* ``$('.sidenav').sidenav()`` -- a jQuery plugin installed by Materialize
  rather than a call on the ``M`` object, so the ``typeof M`` guards elsewhere
  in site.js did not cover it;
* ``isDark()`` reading ``document.getElementById("footer").dataset``, where
  ``#footer`` belongs to the Materialize base and is absent from the DaisyUI
  one.

Either way ``mainSite`` threw before its last line, so copy-to-clipboard and
the swap gate never bound -- and on the home page ``mainHome``, registered
after it, never ran at all: sorting and filtering were inert while the page
looked perfectly healthy. Nothing appeared in any log, and every other
assertion on those pages still passed.

Watching the console is the cheapest way to notice. These tests visit the
pages a signed-in and a signed-out visitor sees and fail on anything thrown.

Every route that answers a whole page is visited: one that is not in `PAGES` or
`NOT_VISITED` fails `test_every_page_is_visited`.
"""

from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import resolve, reverse

from config.tests.test_malformed_requests import ROUTES, reader  # noqa: F401
from config.tests.test_route_access import _path
from core.models import BundleName

from .base import FunctionalTest
from .test_address_page import ADDRESS, ADDRESS2, BUNDLE, _sample_payload

TOP = 10**13
#: Seconds a page's own requests get after it has loaded.
SETTLE = 1

#: Route name and its arguments, for a visitor who is signed out.
SIGNED_OUT = [
    ("index",),
    ("sitemap",),
    ("about",),
    ("tokenomics",),
    ("subscriptions",),
    ("faq",),
    ("features",),
    ("disclaimer",),
    ("methodology",),
    ("terms",),
    ("asm_privacy",),
    ("account_deletion",),
    ("desk_display",),
    ("nft_market",),
    ("html_file", "/auth_privacy.html"),
    ("holders", "/holders/393537671/"),
    ("swagger-ui",),
    ("redoc",),
    ("dao_index",),
    ("dao_governors",),
    ("dao_session", "/dao/session/2/"),
    ("address", f"/{ADDRESS}"),
    ("bundle", f"/{BUNDLE}"),
    ("app_auth_return",),
    ("account_login",),
    ("account_signup",),
    ("account_inactive",),
    ("account_email_verification_sent",),
    ("account_confirm_email", "/accounts/confirm-email/0/"),
    ("account_reset_password",),
    ("account_reset_password_done",),
    ("account_reset_password_from_key", "/accounts/password/reset/key/0-0/"),
    ("account_reset_password_from_key_done",),
    ("socialaccount_login_cancelled",),
]
#: The same for an owner of a bundle at the highest tier.
SIGNED_IN = [
    ("index",),
    ("home",),
    ("profile",),
    ("profile_account",),
    ("deactivate_profile",),
    ("profile_api",),
    ("profile_watchlist",),
    ("profile_reports",),
    ("profile_appearance",),
    ("profile_settings",),
    ("profile_addresses",),
    ("profile_link_address",),
    ("bundlename_add",),
    ("bundlename_edit", "/profile/{name}/"),
    ("bundlename_delete", "/profile/{name}/delete/"),
    ("subscriptions",),
    ("report", "/language/report/"),
    ("holders", "/holders/393537671/"),
    ("account_email",),
    ("account_change_password",),
    ("account_reauthenticate",),
    ("socialaccount_connections",),
    ("address", f"/{ADDRESS}"),
    ("bundle", f"/{BUNDLE}"),
    ("export_address", f"/export/{ADDRESS}/"),
    ("export_bundle", "/export/{canonical}/"),
    ("historic", f"/widgets/historic/{BUNDLE}"),
    ("pnl", f"/widgets/pnl/{BUNDLE}"),
    ("alerts", f"/widgets/alerts/{BUNDLE}"),
    ("dustsweep", f"/widgets/dustsweep/{ADDRESS}"),
    ("asastats", f"/widgets/asastats/{ADDRESS}"),
    ("folks", f"/widgets/folks/{ADDRESS}"),
    ("haystack", f"/widgets/haystack/{ADDRESS}"),
    ("hogswap", f"/widgets/hogswap/{ADDRESS}"),
]
#: Routes that answer a whole page in the test below, and why none is visited.
NOT_VISITED = {
    "profile_authorize": "for a reader without a permission; test_profile_authorize.py",
    "custom_address1": "the address page under another path",
    "app_auth_start": "the not found page",
    "app_auth_complete": "the not found page's twin, for the app",
    "captcha-audio": "the not found page",
    "captcha-refresh": "the not found page",
    "dao_document": "the not found page, or a file",
    "alerts_rule_edit": "the not found page, or a fragment",
    "pnl_rows": "the not found page, or a fragment",
    "nft_collection_items": "the not found page, or a fragment",
    "export_download": "the not found page, or a file",
    "socialaccount_login_error": "needs a provider's error",
    "google_login_by_token": "POST only, from Google",
    "asastats_quote": "POST only",
    "asastats_group": "POST only",
    "asastats_reauthorize": "POST only",
    "dustsweep_plan": "POST only",
}
VISITED = {page[0] for page in SIGNED_OUT + SIGNED_IN}


def _url(page, **values):
    """Return the path of `page`, its values filled in."""
    name, *path = page
    return path[0].format(**values) if path else reverse(name)


@override_settings(DAO_PROVIDER="daovoting.tests.fakes.FakeProvider")
class JavaScriptErrorTest(FunctionalTest):
    """Testing class for uncaught browser exceptions during page load."""

    def setUp(self):
        super().setUp()
        for target, kwargs in (
            ("core.context_processors.fetch_capabilities", {"return_value": {}}),
            ("core.views.fetch_and_serialize_account", {"side_effect": _payload}),
            ("core.views.check_export_status", {"return_value": {}}),
            ("core.views.check_forbidden_addresses", {}),
            # /profile/ asks the node through urllib, which the patch below misses
            (
                "core.permission_providers.permissiondapp.fetch_subscriptions_for_address",
                {"return_value": {}},
            ),
        ):
            patch = mock.patch(target, **kwargs)
            patch.start()
            self.addCleanup(patch.stop)
        # every other call of the engine fails; chromedriver doesn't use requests
        patch = mock.patch.object(
            requests.Session, "request", side_effect=requests.ConnectionError("down")
        )
        patch.start()
        self.addCleanup(patch.stop)
        # the engine's bundle is stored in Redis, which the suite runs without
        for module in ("core.views", "api.widgets", "utils.helpers"):
            patch = mock.patch(
                f"{module}.check_bundle_addresses", return_value=f"{ADDRESS} {ADDRESS2}"
            )
            patch.start()
            self.addCleanup(patch.stop)
        self.record_javascript_errors()

    def _visit_all(self, pages, **values):
        """Visit each of `pages`, return what went wrong by its path.

        :param pages: route names with their arguments
        :type pages: list
        :param values: what the paths are formatted with
        :type values: dict
        :return: dict
        """
        offenders = {}
        for page in pages:
            path = _url(page, **values)
            self.assertEqual(resolve(path).url_name, page[0], path)
            self.browser.get(self.server_url + path)
            self.wait_until(lambda: self.page_state()["ready"] == "complete")
            self.sleep(SETTLE)
            found = self.javascript_errors()
            status, landed = self.browser.execute_script(
                "return [performance.getEntriesByType('navigation')[0].responseStatus,"
                " location.pathname];"
            )
            # an error page, or the sign-in page, throws nothing and proves nothing
            if status != 200 or landed != path:
                found = [*found, f"status {status} at {landed}"]
            if found:
                offenders[path] = found
        return offenders

    WHY = (
        "these pages threw while loading, or weren't the page asked for. A page "
        "script that throws takes every jQuery ready callback registered after it "
        "down with it, so the visible symptom is usually some unrelated control "
        "quietly doing nothing"
    )

    def test_public_pages_load_without_javascript_errors(self):
        self.assertEqual(self._visit_all(SIGNED_OUT), {}, self.WHY)

    def test_private_pages_load_without_javascript_errors(self):
        self.create_cookie_and_go_to_bundlename_add_page(
            "jserrors@example.com", permission=TOP
        )
        user = get_user_model().objects.get(username="jserrors@example.com")
        bundle = BundleName.objects.create(
            profile=user.profile, name="mine", addresses=f"{ADDRESS} {ADDRESS2}"
        )
        offenders = self._visit_all(SIGNED_IN, name=bundle.name, canonical=BUNDLE)
        self.assertEqual(offenders, {}, self.WHY)

    def test_a_page_that_throws_is_found(self):
        """The recorder itself: without this the tests above could pass blind."""
        self.browser.get(self.server_url + "/about/")
        self.browser.execute_script("setTimeout(function () { nosuch(); }, 0);")
        self.assertTrue(self.wait_until(self.javascript_errors))


def _payload(*args, **kwargs):
    return _sample_payload()


def test_every_page_is_visited(reader):  # noqa: F811
    pages = {
        str(name)
        for name, regex in ROUTES
        if b"<html" in getattr(reader("get", _path(regex)), "content", b"")
    }
    assert sorted(pages - VISITED - set(NOT_VISITED)) == []
    assert not VISITED & set(NOT_VISITED)
    # a name that is no longer a route
    gone = (VISITED | set(NOT_VISITED)) - {str(name) for name, _ in ROUTES}
    assert gone == {"account_login"}  # ROUTES leaves the providers' sign-ins out by name
