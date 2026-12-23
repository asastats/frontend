"""Who may open each route: signed out, signed in, by tier, and other people's data.

`LOWEST` names the lowest reader each route admits. A new route fails the test until it
is added there, so nobody publishes one without deciding. Reasons: docs/logbook.md.
"""

import re

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import transaction
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from config.tests.test_malformed_requests import (
    ADDRESS,
    ROUTES,
    _paths,
    _redis,
    reader,  # noqa: F401 - a fixture
)
from core.models import ApiKey, BundleName
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from utils.helpers import bundle_from_addresses
from walletauth.models import LinkedAddress
from widgets.inhouse.alerts.models import AlertRule, NativePushDevice, PushSubscription
from widgets.inhouse.pnl.models import PnlBundle

TOP = 10**13
READERS = {"anyone": None, "signed in": 0, **SUBSCRIPTION_TIER_PERMISSIONS}

#: Routes that admit somebody other than "anyone". The rest are public.
LOWEST = {
    "signed in": """
        account_change_password account_confirm_login_code account_email
        account_confirm_reauthentication_code account_reauthenticate
        account_request_reauthentication_code account_set_password alerts alerts_count
        alerts_device_register alerts_device_unregister alerts_rule_delete
        alerts_rule_edit alerts_rules alerts_subscribe alerts_unsubscribe asastats
        bundlename_delete bundlename_edit deactivate_profile dustsweep
        export_address export_bundle folks haystack hogswap home idle_farms liverefresh liverefresh-regroup pnl pnl_alert
        pnl_hide pnl_override pnl_process pnl_remove pnl_reset pnl_rows pnl_settings
        pnl_status pnl_updating profile profile_account profile_addresses
        profile_addresses_action profile_api_key_revoke profile_api_tokens_revoke
        profile_authorize
        profile_authorize_check profile_link_address profile_permission_fetch
        profile_settings profile_watchlist report socialaccount_connections swap_assets
        swap_holdings swap_source wallet_link_nonce wallet_link_verify
        wallet_manage_nonce wallet_nonce wallet_verify watchlist_remove watchlist_search
    """,
    "Intro": "bundle_name bundlename_add",
    "Asastatser": """
        bundle_wallet historic historic_reset nfd_names pnl_asset pnl_wallets
        profile_api profile_appearance
    """,
    "Professional": "pnl_chart",
    "Cluster": "pnl_events_export pnl_export pnl_report pnl_report_download",
    # a key, a signature or a signer's permission, never a session
    "nobody": """
        alerts_priced alerts_repriced asastats_group asastats_quote
        asastats_reauthorize dustsweep_plan google_login_by_token
        socialaccount_login_error socialaccount_signup
    """,
}
#: Public to read, with a higher tier for writing or for the data itself.
MIXED = {
    "display_choices": ("post", "Intro"),
    "holders_bundle": ("post", "Professional"),
    "holders_data": ("get", "Professional"),
    "holders_run": ("post", "Professional"),
    "nftgroups": ("post", "Intro"),
    "watchlist": ("post", "signed in"),
}
#: Signed out, these answer 200 with a "sign in" instead of the data.
SIGN_IN_PROMPTS = {"holders_bundle", "holders_data", "holders_run"}
#: Answer nobody in this test, with or without an account: the API needs a key or a token.
API = re.compile(r"api_v2_(raw|address|bundle|nfdname|settings|name|asas_value|prices_candles)")


def _refused(response, top):
    """Return whether `response` turns the reader away; `top` is the top tier's status."""
    if response.status_code in (401, 403):
        return True
    if response.status_code == 404:  # how P&L hides what a tier lacks
        return top != 404
    return response.status_code == 302 and response["Location"].startswith(
        ("/accounts/login/", "/subscriptions/")
    )


def _path(regex):
    """Return one path matching `regex`, about ADDRESS where it can be."""
    paths = _paths(regex)
    path = next((path for path in paths if ADDRESS in path), paths[0])
    return "/" + path.replace(" ", "%20")


def _lowest(method, path):
    """Return the lowest of READERS `method` `path` admits, None if it has no method."""
    user = User.objects.get()
    responses = {}
    for name, permission in READERS.items():
        client = Client(raise_request_exception=False)
        point = transaction.savepoint()
        cache.clear()
        if permission is not None:
            user.profile.permission = permission
            user.profile.save()
            client.force_login(user)
        try:
            responses[name] = getattr(client, method)(path)
        finally:
            transaction.set_rollback(False)
            transaction.savepoint_rollback(point)
    top = responses["Cluster"].status_code
    if top == 405:
        return None

    admitted = [not _refused(response, top) for response in responses.values()]
    assert admitted == sorted(admitted), f"a higher tier is refused: {responses}"
    return next((n for n, good in zip(READERS, admitted, strict=True) if good), "nobody")


def _expected(name):
    return next((low for low, names in LOWEST.items() if name in names.split()), None)


@pytest.mark.parametrize("name,regex", ROUTES, ids=[str(name) for name, _ in ROUTES])
def test_route_admits_exactly_who_it_should(reader, name, regex):  # noqa: F811
    path = _path(regex)
    if name in SIGN_IN_PROMPTS:
        method, low = MIXED[name]
        client = Client()
        assert getattr(client, method)(path).json().get("signed_in") is False
        User.objects.update(is_superuser=False)
        readers = [n for n in READERS if n != "anyone"]
        found = {}
        user = User.objects.get()
        for tier in readers:
            user.profile.permission = READERS[tier]
            user.profile.save()
            client.force_login(user)
            found[tier] = getattr(client, method)(path).status_code
        admitted = [tier for tier in readers if found[tier] != 403]
        assert admitted == readers[readers.index(low) :]
        return

    lowest = {method: _lowest(method, path) for method in ("get", "post")}
    if name in MIXED:
        method, low = MIXED[name]
        assert lowest[method] == low
    elif API.match(str(name)):
        assert set(lowest.values()) == {"nobody"}
    else:
        assert set(lowest.values()) - {None} == {_expected(name) or "anyone"}


@pytest.mark.parametrize("name,regex", [r for r in ROUTES if API.match(str(r[0]))])
def test_api_route_needs_a_valid_key(reader, settings, name, regex):  # noqa: F811
    profile = User.objects.get().profile
    key, secret = ApiKey.issue(profile, "test")
    path = _path(regex)

    def status(secret):
        client = APIClient(raise_request_exception=False)
        return client.get(path, HTTP_AUTHORIZATION=f"Api-Key {secret}").status_code

    assert status(secret) not in (401, 403)
    assert status(secret + "x") == 401
    settings.API_TIER_ENFORCED = True
    profile.permission = 0
    profile.save()
    assert status(secret) == 403
    key.delete()
    assert status(secret) == 401


# # other people's data
BUNDLE_ADDRESSES = " ".join(
    "ABCDEF"[index] * 52 + "AAAAAA" for index in range(6)
)  # more than anybody may type, so only its owner may open it
PRIVATE = bundle_from_addresses(BUNDLE_ADDRESSES)


@pytest.fixture
def owner(reader, mocker):  # noqa: F811
    """Return a user who owns one of everything, next to the reader who owns none."""
    owner = User.objects.create(username="owner", email="owner@example.com")
    owner.profile.permission = TOP
    owner.profile.save()
    BundleName.objects.create(
        profile=owner.profile, name="secret", addresses=BUNDLE_ADDRESSES, bundle=PRIVATE
    )
    AlertRule.objects.create(
        user=owner,
        subject="total_value",
        direction="down",
        threshold="100",
        address=ADDRESS,
    )
    PushSubscription.objects.create(
        user=owner, endpoint="https://push.example/1", p256dh="p", auth="a"
    )
    NativePushDevice.objects.create(user=owner, token="phone", platform="android")
    PnlBundle.objects.create(user=owner, bundle=PRIVATE, address_count=6)
    LinkedAddress.objects.create(
        profile=owner.profile,
        address="B" * 58,
        canonical_address="B" * 58,
        chain="algorand",
        auth_method="algorand_wallet",
    )
    ApiKey.issue(owner.profile, "key")
    mocker.patch("widgets.inhouse.pnl.views._engine")
    mocker.patch("widgets.inhouse.alerts.views.publish_page")
    return owner


def _owned(user):
    """Return everything the test's owner has, to compare before and after."""
    models = (AlertRule, PushSubscription, NativePushDevice, PnlBundle)
    mine = [list(model.objects.filter(user=user).values()) for model in models]
    profile = user.profile
    mine += [
        list(model.objects.filter(profile=profile).values())
        for model in (BundleName, ApiKey, LinkedAddress)
    ]
    for rows in mine:
        assert len(rows) == 1
    return mine


def _signed_in(username):
    client = Client(raise_request_exception=False)
    client.force_login(User.objects.get(username=username))
    return client


def _requests(owner):
    """Return requests that reach the owner's things: (method, path, kwargs)."""
    rule = AlertRule.objects.get(user=owner).pk
    key = ApiKey.objects.get(profile=owner.profile).pk
    linked = LinkedAddress.objects.get(profile=owner.profile).pk
    page = f"/widgets/alerts/{ADDRESS}"
    edit = reverse("alerts_rule_edit", kwargs={"page": ADDRESS, "pk": rule})
    delete = reverse("alerts_rule_delete", kwargs={"page": ADDRESS, "pk": rule})
    assert edit.startswith(page)
    json = {"content_type": "application/json"}
    named = {"name": "stolen", "addresses": ADDRESS}
    return {
        "rule": ("get", edit, {}),
        "rule edit": ("post", edit, {"data": {"threshold": "1"}}),
        "rule delete": ("post", delete, {}),
        "browser": (
            "post",
            reverse("alerts_unsubscribe"),
            {"data": '{"endpoint": "https://push.example/1"}', **json},
        ),
        "phone": (
            "post",
            reverse("alerts_device_unregister"),
            {"data": '{"token": "phone"}', **json},
        ),
        "key": ("post", reverse("profile_api_key_revoke", args=[key]), {}),
        "bundle name": ("get", reverse("bundlename_edit", args=["secret"]), {}),
        "bundle name edit": (
            "post",
            reverse("bundlename_edit", args=["secret"]),
            {"data": named},
        ),
        "bundle name delete": (
            "post",
            reverse("bundlename_delete", args=["secret"]),
            {},
        ),
        "bundle name open": ("get", reverse("bundle_name", args=["secret"]), {}),
        "pnl": ("post", reverse("pnl_remove", args=[PRIVATE]), {}),
        **{
            f"address {operation}": (
                "post",
                reverse("profile_addresses_action"),
                {"data": {"operation": operation, "id": linked, "label": "x"}},
            )
            for operation in ("unlink", "set_primary", "set_login", "label")
        },
    }


REQUESTS = (
    "rule", "rule edit", "rule delete", "browser", "phone", "key", "bundle name",
    "bundle name edit", "bundle name delete", "bundle name open", "pnl",
    "address unlink", "address set_primary", "address set_login", "address label",
)  # fmt: skip


@pytest.mark.parametrize("who", ["malformed", None])
@pytest.mark.parametrize("what", REQUESTS)
def test_a_stranger_neither_sees_nor_changes_the_owners(owner, what, who):
    before = _owned(owner)
    method, path, kwargs = _requests(owner)[what]
    client = _signed_in(who) if who else Client(raise_request_exception=False)
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code < 500
    assert _owned(owner) == before
    content = response.content.decode()
    # the login page's own address carries back what was asked for
    sent_to = response.get("Location", "").partition("?next=")[0]
    assert PRIVATE not in content + sent_to
    assert BUNDLE_ADDRESSES.split()[0] not in content


@pytest.mark.parametrize(
    "what", ["rule delete", "browser", "phone", "key", "bundle name delete", "pnl"]
)
def test_the_owner_can_change_their_own(owner, what):
    method, path, kwargs = _requests(owner)[what]
    response = getattr(_signed_in("owner"), method)(path, **kwargs)
    assert response.status_code < 400
    with pytest.raises(AssertionError):
        _owned(owner)


BUNDLE_ROUTES = [
    (name, regex)
    for name, regex in ROUTES
    if not str(name).startswith("api_v2") and "40}" in regex
]


@pytest.mark.parametrize("name,regex", BUNDLE_ROUTES)
def test_a_private_bundle_is_not_shown_to_a_stranger(owner, mocker, name, regex):
    mocker.patch(
        "redis.Redis.execute_command",
        side_effect=lambda command, *args, **kwargs: (
            BUNDLE_ADDRESSES.encode()
            if command == "GET" and args[0] == PRIVATE
            else _redis(command, *args)
        ),
    )
    path = next(
        p for p in _paths(regex) if re.search(r"(?<![^/])[^/]{40}(?![^/])", p)
    )
    path = "/" + re.sub(r"(?<![^/])[^/]{40}(?![^/])", PRIVATE, path)
    shown = [
        method
        for method in ("get", "post")
        if any(
            address in getattr(_signed_in("malformed"), method)(path).content.decode()
            for address in BUNDLE_ADDRESSES.split()
        )
    ]
    assert not shown


def test_bundle_routes_are_found():
    assert len(BUNDLE_ROUTES) > 30
