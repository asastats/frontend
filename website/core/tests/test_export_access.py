"""Testing who may start, cancel, delete and download a CSV export."""

import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from utils.helpers import bundle_from_addresses

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
LOGIN = "/accounts/login/"


@pytest.fixture
def engine(mocker):
    """Return the engine's calls, none of which a refused reader may reach."""
    names = "start_export cancel_export reset_export download_export check_export_status"
    calls = {name: mocker.patch(f"core.views.{name}") for name in names.split()}
    calls["check_export_status"].return_value = {}
    calls["download_export"].return_value = b"zip"
    return calls


def _bundle(mocker, size):
    """Return the bundle hash of `size` addresses that anyone may view."""
    addresses = " ".join("ABCDEFGHIJK"[index] * 58 for index in range(size))
    mocker.patch("core.views.check_bundle_addresses", return_value=addresses)
    mocker.patch("core.helpers.check_bundle_addresses", return_value=addresses)
    mocker.patch("core.views.may_view_bundle", return_value=True)
    return bundle_from_addresses(addresses)


def _sign_in(client, permission=0):
    user = User.objects.create(username="reader")
    client.force_login(user)
    user.profile.permission = permission
    user.profile.save()


def _requests(value):
    """Yield every request about the export of `value`: (method, path, data, call)."""
    page = f"/export/{value}/"
    yield "get", page, {}, "check_export_status"
    yield "post", page, {"provider": "koinly"}, "start_export"
    yield "post", page, {"cancel": "1"}, "cancel_export"
    yield "post", page, {"refresh": "1"}, "reset_export"
    download = reverse("export_download")
    yield "get", download, {"report": f"koinly_1_{value}"}, "download_export"


def _nothing_called(engine):
    return not any(call.called for call in engine.values())


@pytest.mark.django_db
class TestExportAccess:
    @pytest.mark.parametrize("index", range(5))
    def test_a_signed_out_reader_is_sent_to_sign_in(self, client, engine, index):
        method, path, data, _ = list(_requests(ADDRESS))[index]
        response = getattr(client, method)(path, data)
        assert response.status_code == 302
        assert response.url.startswith(LOGIN)
        assert _nothing_called(engine)

    @pytest.mark.parametrize("index", range(5))
    def test_a_tier_too_low_is_sent_to_the_subscriptions(
        self, client, engine, mocker, index
    ):
        _sign_in(client, SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        method, path, data, _ = list(_requests(_bundle(mocker, 7)))[index]
        response = getattr(client, method)(path, data)
        assert response.status_code == 302
        assert response.url == reverse("subscriptions")
        assert _nothing_called(engine)

    @pytest.mark.parametrize("permission,size", [(0, 1), (0, 5), ("Intro", 6)])
    @pytest.mark.parametrize("index", range(5))
    def test_a_tier_that_covers_it_goes_through(
        self, client, engine, mocker, index, permission, size
    ):
        _sign_in(client, SUBSCRIPTION_TIER_PERMISSIONS.get(permission, 0))
        value = _bundle(mocker, size) if size > 1 else ADDRESS
        method, path, data, called = list(_requests(value))[index]
        if called == "cancel_export":
            engine["check_export_status"].return_value = {"processing_tax": True}
        if method == "get":
            assert getattr(client, method)(path, data).status_code == 200
        else:
            assert getattr(client, method)(path, data).url == path
        engine[called].assert_called()

    def test_signing_in_leads_back_to_the_export(self, client, engine):
        response = client.get(f"/export/{ADDRESS}/")
        assert response.url == f"{LOGIN}?next=/export/{ADDRESS}/"

    def test_an_unknown_bundle_is_not_downloaded(self, client, engine, mocker):
        _sign_in(client)
        mocker.patch("core.views.check_bundle_addresses", return_value="")
        response = client.get(reverse("export_download"), {"report": "a_b_" + "A" * 40})
        assert response.url == reverse("index")
        assert _nothing_called(engine)
