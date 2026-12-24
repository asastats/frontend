"""Testing module for :py:mod:`core.models` module."""

import datetime
import time
import types
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DataError, connection, models
from django.db.utils import IntegrityError
from django.http import Http404
from django.utils import timezone

from core.models import AddressHolding, BundleName, LiveAllowanceBucket, Profile
from utils.constants.users import (
    DUPLICATE_BUNDLE_ERROR,
    DUPLICATE_BUNDLE_NAME_ERROR,
    DUPLICATE_PUBLIC_BUNDLE_NAME_ERROR,
    PUBLIC_BUNDLE_ADDRESSES_NOT_ALLOWED_HELP_TEXT,
    SUBSCRIPTION_TIER_PERMISSIONS,
    SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT,
    SYSTEM_RESERVED_URL_PATH_ERROR,
)
from utils.tests.fixtures import (
    TEST_ADDRESS,
    TEST_ADDRESS2,
    TEST_ADDRESS3,
    TEST_ADDRESS_EVM,
)
from utils.userhelpers import slugified_bundle_name

user_model = get_user_model()


class TestProfileModel:
    """Testing class for :class:`Profile` model."""

    # # fields characteristics
    @pytest.mark.parametrize(
        "name,typ",
        [
            ("user", models.OneToOneField),
            ("address", models.CharField),
            ("authorized", models.CharField),
            ("votes", models.BigIntegerField),
            ("permission", models.BigIntegerField),
            ("currency", models.CharField),
            ("api_tokens_valid_from", models.DateTimeField),
            ("jwt_valid_from", models.DateTimeField),
            ("watchlist", models.JSONField),
        ],
    )
    def test_profile_model_fields(self, name, typ):
        assert hasattr(Profile, name)
        assert isinstance(Profile._meta.get_field(name), typ)

    @pytest.mark.django_db
    def test_profile_model_user_is_not_optional(self):
        with pytest.raises(ValidationError):
            Profile().full_clean()

    @pytest.mark.django_db
    def test_profile_model_delete_new_user_delete_its_profile(self):
        user = user_model.objects.create()
        profile_id = user.profile.id
        user.delete()
        with pytest.raises(Profile.DoesNotExist):
            Profile.objects.get(pk=profile_id)

    @pytest.mark.django_db
    def test_profile_model_cannot_save_too_long_address(self):
        profile = Profile(currency="a" * 100)
        with pytest.raises(DataError):
            profile.save()
            profile.full_clean()

    @pytest.mark.django_db
    def test_profile_model_cannot_save_too_long_currency(self):
        profile = Profile(currency="too long currency")
        with pytest.raises(DataError):
            profile.save()
            profile.full_clean()

    def test_profile_model_default_votes_for_profile(self):
        profile = Profile()
        assert profile.votes == 0

    def test_profile_model_default_permission_for_profile(self):
        profile = Profile()
        assert profile.permission == 0

    def test_profile_model_default_currency_for_profile(self):
        profile = Profile()
        assert profile.currency == "ALGO"

    def test_profile_model_default_fiat_for_profile(self):
        profile = Profile()
        assert profile.fiat == "USD"

    @pytest.mark.parametrize("name", ("api_tokens_valid_from", "jwt_valid_from"))
    def test_profile_model_default_token_cutoffs_for_profile(self, name):
        profile = Profile()
        assert getattr(profile, name) is None

    @pytest.mark.parametrize("name", ("api_tokens_valid_from", "jwt_valid_from"))
    def test_profile_model_token_cutoffs_are_optional(self, name):
        # No cutoff means no revocation: every profile has to be able to sit
        # here, and `full_clean` runs on profiles edited through the admin.
        field = Profile._meta.get_field(name)
        assert field.null is True
        assert field.blank is True

    @pytest.mark.django_db
    def test_profile_model_api_tokens_valid_from_round_trip(self):
        user = user_model.objects.create(email="revocation@example.com")
        cutoff = timezone.now()
        user.profile.api_tokens_valid_from = cutoff
        user.profile.save(update_fields=["api_tokens_valid_from"])
        assert Profile.objects.get(pk=user.profile.pk).api_tokens_valid_from == cutoff

    @pytest.mark.django_db
    def test_profile_model_api_tokens_valid_from_can_be_cleared(self):
        user = user_model.objects.create(email="restore@example.com")
        user.profile.api_tokens_valid_from = timezone.now()
        user.profile.save(update_fields=["api_tokens_valid_from"])
        user.profile.api_tokens_valid_from = None
        user.profile.save(update_fields=["api_tokens_valid_from"])
        assert Profile.objects.get(pk=user.profile.pk).api_tokens_valid_from is None

    @pytest.mark.django_db
    def test_profile_model_api_tokens_valid_from_survives_address_change(self):
        # `save` resets `permission` when the address changes; the cutoff must
        # not ride along, or re-linking an address would silently un-revoke.
        user = user_model.objects.create(email="addresschange@example.com")
        cutoff = timezone.now()
        user.profile.api_tokens_valid_from = cutoff
        user.profile.address = TEST_ADDRESS2
        user.profile.save()
        user.profile.address = TEST_ADDRESS3
        user.profile.save()
        profile = Profile.objects.get(pk=user.profile.pk)
        assert profile.permission == 0
        assert profile.api_tokens_valid_from == cutoff

    # # __str__
    @pytest.mark.django_db
    def test_profile_model_string_representation_is_profilenama(self):
        user = user_model.objects.create(
            first_name="John", last_name="Doe", username="username", email="abs@abc.com"
        )
        assert str(user.profile) == user.profile.name

    # # _query_bundle_names
    def test_profile_model_query_bundle_names_functionality(self):
        profile = Profile()
        with mock.patch("core.models.BundleName.objects.filter") as mocked_filter:
            returned = profile._query_bundle_names()
            assert returned == mocked_filter.return_value
            mocked_filter.assert_called_once_with(profile=profile)

    # # _query_public_bundle_names
    def test_profile_model_query_public_bundle_names_functionality(self):
        profile = Profile()
        with mock.patch("core.models.BundleName.objects.filter") as mocked_filter:
            returned = profile._query_public_bundle_names()
            assert returned == mocked_filter.return_value
            mocked_filter.assert_called_once_with(profile=profile, public=True)

    # # address_authorization_note
    @pytest.mark.django_db
    def test_profile_model_address_authorization_note_functionality(self, mocker):
        user = user_model.objects.create(email="authorizationnote@example.com")
        user.profile.address = TEST_ADDRESS2
        user.profile.save()
        mocked_truncate = mocker.patch("core.models.truncated_timestamp_and_address")
        mocked_hash = mocker.patch("core.models.unique_hash_from_number")
        returned = user.profile.address_authorization_note()
        assert returned == mocked_hash.return_value
        mocked_truncate.assert_called_once_with(
            user.date_joined.timestamp(), TEST_ADDRESS2
        )
        mocked_hash.assert_called_once_with(mocked_truncate.return_value)

    # # check_votes_and_permission
    @pytest.mark.django_db
    def test_profile_model_check_votes_and_permission_skips_on_none(self, mocker):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = None
        provider.earned_permission.return_value = 0
        # An address is required for the provider to be consulted at all, and
        # this test is about what happens to its answer.
        profile = Profile(address=TEST_ADDRESS, authorized="PROOF")
        save = mocker.patch.object(Profile, "save")
        profile.check_votes_and_permission()
        provider.votes_and_permission.assert_called_once_with(TEST_ADDRESS)
        save.assert_not_called()

    def test_core_models_profile_check_votes_and_permission_keeps_votes_on_zero(
        self, mocker
    ):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (0, 7)
        provider.earned_permission.return_value = 0
        save = mocker.patch.object(Profile, "save")
        profile = Profile(votes=5, permission=3, address="ADDRESS", authorized="PROOF")
        profile.check_votes_and_permission()
        save.assert_not_called()
        assert profile.votes == 5
        assert profile.permission == 3

    @pytest.mark.django_db
    def test_profile_model_check_votes_and_permission_updates(self, mocker):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (3, 100)
        provider.earned_permission.return_value = 0
        profile = Profile(votes=0, permission=0, address="A", authorized="PROOF")
        save = mocker.patch.object(Profile, "save")
        profile.check_votes_and_permission()
        assert (profile.votes, profile.permission) == (3, 100)
        save.assert_called_once()

    @pytest.mark.django_db
    @pytest.mark.parametrize("number", (2**63 - 1, 2**63, 2**64 - 1))
    def test_profile_model_check_votes_and_permission_caps_a_large_number(
        self, mocker, number
    ):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (number, number)
        provider.earned_permission.return_value = 0
        user = user_model.objects.create(email="large@subscribed.com")
        user.profile.address = TEST_ADDRESS
        user.profile.authorized = "PROOF"
        user.profile.check_votes_and_permission()
        profile = Profile.objects.get(pk=user.profile.pk)
        assert (profile.votes, profile.permission) == (2**63 - 1, 2**63 - 1)

    @pytest.mark.django_db
    def test_profile_model_subscription_arrives_after_a_seats_address_is_changed(
        self, mocker
    ):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.earned_permission.return_value = 0
        user = user_model.objects.create(email="moved@subscribed.com")
        profile = user.profile
        profile.address, profile.authorized = TEST_ADDRESS, "PROOF"
        profile.votes, profile.permission = 5, 100
        profile.save()
        profile.address = TEST_ADDRESS2
        profile.save()
        assert (profile.votes, profile.permission) == (0, 0)
        profile.authorized = "PROOF"
        provider.votes_and_permission.return_value = (0, 700)
        profile.check_votes_and_permission()
        assert (profile.votes, profile.permission) == (0, 700)

    def test_profile_model_check_votes_and_permission_uses_the_higher_value(self, mocker):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (3, 100)
        provider.earned_permission.return_value = 500
        profile = Profile(votes=0, permission=0, address="A", authorized="PROOF")
        mocker.patch.object(Profile, "save")
        profile.check_votes_and_permission()
        assert (profile.permission, profile.earned_permission) == (500, 500)
        provider.votes_and_permission.return_value = (3, 900)
        profile.check_votes_and_permission()
        assert (profile.permission, profile.earned_permission) == (900, 500)

    def test_profile_model_check_votes_and_permission_skips_without_address(self, mocker):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        save = mocker.patch.object(Profile, "save")
        profile = Profile(votes=0, permission=0, address="")
        profile.check_votes_and_permission()
        provider.votes_and_permission.assert_not_called()
        save.assert_not_called()

    def test_profile_model_check_votes_and_permission_keeps_granted_permission(
        self, mocker
    ):
        # The trial case: a permission set by hand on an account with no
        # on-chain address must survive a refresh, which the provider would
        # otherwise answer with `(0, 0)` - "entitled to nothing".
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (0, 0)
        provider.earned_permission.return_value = 0
        save = mocker.patch.object(Profile, "save")
        profile = Profile(votes=0, permission=258885438200, address="")
        profile.check_votes_and_permission()
        assert profile.permission == 258885438200
        save.assert_not_called()

    def test_profile_model_check_votes_and_permission_skips_on_empty_derivation(
        self, mocker
    ):
        # An xChain profile whose EVM address derives to nothing: there is an
        # `address`, but still no Algorand address to look up.
        provider = mocker.patch("core.models.get_permission_provider").return_value
        mocker.patch.object(
            Profile, "algorand_address", new_callable=mock.PropertyMock, return_value=""
        )
        save = mocker.patch.object(Profile, "save")
        profile = Profile(
            votes=0, permission=100, address=TEST_ADDRESS_EVM, authorized="PROOF"
        )
        profile.check_votes_and_permission()
        provider.votes_and_permission.assert_not_called()
        save.assert_not_called()
        assert profile.permission == 100

    def test_profile_model_check_votes_and_permission_skips_unauthorized_address(
        self, mocker
    ):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (7, 500000)
        provider.earned_permission.return_value = 0
        save = mocker.patch.object(Profile, "save")
        profile = Profile(votes=0, permission=0, address=TEST_ADDRESS, authorized="")
        profile.check_votes_and_permission()
        provider.votes_and_permission.assert_not_called()
        save.assert_not_called()
        assert (profile.votes, profile.permission) == (0, 0)

    def test_profile_model_check_votes_and_permission_keeps_granted_when_unauthorized(
        self, mocker
    ):
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = (0, 0)
        provider.earned_permission.return_value = 0
        save = mocker.patch.object(Profile, "save")
        profile = Profile(permission=100, address=TEST_ADDRESS, authorized="")
        profile.check_votes_and_permission()
        save.assert_not_called()
        assert profile.permission == 100

    def test_profile_model_check_votes_and_permission_uses_algorand_address(self, mocker):
        # The derived address is what the provider is asked about, not the
        # stored EVM one.
        provider = mocker.patch("core.models.get_permission_provider").return_value
        provider.votes_and_permission.return_value = None
        provider.earned_permission.return_value = 0
        mocker.patch.object(
            Profile,
            "algorand_address",
            new_callable=mock.PropertyMock,
            return_value=TEST_ADDRESS2,
        )
        profile = Profile(address=TEST_ADDRESS_EVM, authorized="PROOF")
        profile.check_votes_and_permission()
        provider.votes_and_permission.assert_called_once_with(TEST_ADDRESS2)

    # # save
    @pytest.mark.django_db
    def test_profile_model_save_for_no_address(self):
        user = user_model.objects.create(email="save1@subscribed.com")
        user.profile.address = ""
        user.profile.permission = 0
        user.profile.authorized = ""
        user.profile.save()
        assert user.profile.address == ""
        user.profile.address = TEST_ADDRESS2
        user.profile.save()
        assert user.profile.address == TEST_ADDRESS2
        assert user.profile.permission == 0
        assert user.profile.authorized == ""

    @pytest.mark.django_db
    def test_profile_model_save_for_existing_instance_same_address(self):
        user = user_model.objects.create(email="save1@subscribed.com")
        user.profile.address = TEST_ADDRESS
        user.profile.permission = 1_000_000_000_000
        user.profile.authorized = "authorized"
        user.profile.save()
        assert user.profile.address == TEST_ADDRESS
        assert user.profile.permission == 1_000_000_000_000
        user.profile.address = TEST_ADDRESS
        user.profile.save()
        assert user.profile.address == TEST_ADDRESS
        assert user.profile.permission == 1_000_000_000_000
        assert user.profile.authorized == "authorized"

    @pytest.mark.django_db
    def test_profile_model_save_for_existing_instance_address_changed(self):
        user = user_model.objects.create(email="save1@subscribed.com")
        user.profile.address = TEST_ADDRESS
        user.profile.permission = 1_000_000_000_000
        user.profile.authorized = "authorized"
        user.profile.save()
        assert user.profile.address == TEST_ADDRESS
        assert user.profile.permission == 1_000_000_000_000
        assert user.profile.authorized == "authorized"
        user.profile.address = TEST_ADDRESS2
        user.profile.save()
        assert user.profile.address == TEST_ADDRESS2
        assert user.profile.permission == 0
        assert user.profile.authorized == ""

    # # tier_name
    @pytest.mark.parametrize(
        "permission,name",
        [
            (0, "Trial"),
            (2_329_968_942, "Trial"),
            (2_329_968_943, "Intro"),
            (23_299_689_437, "Intro"),
            (23_299_689_438, "Asastatser"),
            (258_885_438_199, "Asastatser"),
            (258_885_438_200, "Professional"),
            (3_236_067_977_499, "Professional"),
            (3_236_067_977_500, "Cluster"),
            (1_000_000_000_000_000, "Cluster"),
        ],
    )
    def test_profile_model_tier_name_functionality(self, permission, name):
        profile = Profile()
        profile.permission = permission
        assert profile.tier_name() == name

    # # watchlist
    def test_profile_model_watchlist_is_an_empty_list_by_default(self):
        assert Profile().watchlist == []

    @pytest.mark.parametrize(
        "permission,size",
        [
            (0, 10),
            (2_329_968_943, 25),
            (23_299_689_438, 50),
            (258_885_438_200, 100),
            (3_236_067_977_500, 200),
        ],
    )
    def test_profile_model_watchlist_size_follows_the_tier(self, permission, size):
        assert Profile(permission=permission).watchlist_size() == size

    @pytest.mark.parametrize(
        "permission,runs",
        [
            (0, 0),
            (2_329_968_943, 0),
            (23_299_689_438, 0),
            (258_885_438_200, 3),
            (3_236_067_977_500, 20),
        ],
    )
    def test_profile_model_top_holders_runs_limit_follows_the_tier(
        self, permission, runs
    ):
        assert Profile(permission=permission).top_holders_runs_limit() == runs

    # # update_authorized
    @pytest.mark.django_db
    def test_profile_model_update_authorized_records_and_refreshes(self, mocker):
        user = user_model.objects.create(username="auth_ok")
        refresh = mocker.patch("core.models.Profile.check_votes_and_permission")

        result = user.profile.update_authorized("proof123", method="algorand_wallet")

        user.profile.refresh_from_db()
        assert result is True
        assert user.profile.authorized == "proof123"
        assert user.profile.auth_method == "algorand_wallet"
        assert user.profile.authorized_at is not None
        refresh.assert_called_once()

    @pytest.mark.django_db
    def test_profile_model_update_authorized_persists_when_refresh_fails(self, mocker):
        user = user_model.objects.create(username="auth_degraded")
        mocker.patch(
            "core.models.Profile.check_votes_and_permission",
            side_effect=RuntimeError("algod unreachable"),
        )

        result = user.profile.update_authorized("proof456", method="escrow")

        user.profile.refresh_from_db()
        assert result is False
        assert user.profile.authorized == "proof456"
        assert user.profile.auth_method == "escrow"
        assert user.profile.authorized_at is not None

    @pytest.mark.django_db
    def test_profile_model_update_authorized_defaults_to_escrow(self, mocker):
        user = user_model.objects.create(username="auth_legacy")
        mocker.patch("core.models.Profile.check_votes_and_permission")

        user.profile.update_authorized("txid789")

        user.profile.refresh_from_db()
        assert user.profile.auth_method == "escrow"

    # # PERMISSIONS
    # # _bundlename_limit_data
    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1,
                [],
                [(0, 0, 5)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [["1"] * 8],
                [(1, 3, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [],
                [(0, 3, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [["1"] * 8],
                [(0, 3, 15), (1, 5, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [],
                [(0, 3, 15), (0, 5, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 3, 35), (0, 5, 15), (3, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 8],
                [(0, 3, 35), (0, 5, 15), (2, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 8, ["1"] * 7],
                [(0, 3, 35), (0, 5, 15), (2, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 7],
                [(0, 3, 35), (0, 5, 15), (2, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9],
                [(0, 3, 35), (0, 5, 15), (1, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 8],
                [(0, 3, 35), (0, 5, 15), (1, 10, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (4, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 9, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 3, 100), (0, 5, 35), (0, 10, 15), (4, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (3, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9, ["1"] * 8],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (3, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (2, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 8, ["1"] * 9],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (2, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 9],
                [(0, 3, 100), (0, 5, 35), (0, 10, 15), (1, 20, 10)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12],
                [(0, 3, 100), (0, 5, 35), (1, 10, 15), (0, 20, 10)],
            ),
        ],
    )
    def test_profile_model_bundlename_limit_data_functionality(
        self, permission, collection, result, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        user = user_model.objects.create(
            username="{}_bundlename_limit_data.com".format(time.time())
        )
        user.profile.permission = permission
        user.profile.save()
        returned = user.profile._bundlename_limit_data(bundlenames)
        assert isinstance(returned, types.GeneratorType)
        assert list(returned) == result

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [["1"] * 8],
                [(0, 0, 10), (1, 1, 8)],
            ),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], [], [(0, 0, 10), (0, 1, 8)]),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 0, 15), (1, 1, 10), (2, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 8],
                [(0, 0, 15), (1, 1, 10), (1, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 8, ["1"] * 7],
                [(0, 0, 15), (0, 1, 10), (2, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9, ["1"] * 7],
                [(0, 0, 15), (1, 1, 10), (1, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 9],
                [(0, 0, 15), (1, 1, 10), (0, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 8],
                [(0, 0, 15), (0, 1, 10), (1, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 0, 35), (1, 1, 15), (2, 2, 10), (2, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 9, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 0, 35), (0, 1, 15), (2, 2, 10), (2, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 8, ["1"] * 7],
                [(0, 0, 35), (1, 1, 15), (1, 2, 10), (2, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9, ["1"] * 8],
                [(0, 0, 35), (1, 1, 15), (2, 2, 10), (1, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 9, ["1"] * 9],
                [(0, 0, 35), (1, 1, 15), (2, 2, 10), (0, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12, ["1"] * 8, ["1"] * 9],
                [(0, 0, 35), (1, 1, 15), (1, 2, 10), (1, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 9],
                [(0, 0, 35), (0, 1, 15), (1, 2, 10), (0, 2, 8)],
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 12],
                [(0, 0, 35), (1, 1, 15), (0, 2, 10), (0, 2, 8)],
            ),
        ],
    )
    def test_profile_model_bundlename_limit_data_for_public_functionality(
        self, permission, collection, result, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        user = user_model.objects.create(
            username="{}_bundlename_limit_data.com".format(time.time())
        )
        user.profile.permission = permission
        user.profile.save()
        returned = user.profile._bundlename_limit_data(
            bundlenames, collection=SUBSCRIPTION_TIER_PUBLIC_BUNDLE_NAMES_COUNT
        )
        assert isinstance(returned, types.GeneratorType)
        assert list(returned) == result

    # # _can_sort_and_filter
    @pytest.mark.parametrize(
        "permission",
        [
            SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
            SUBSCRIPTION_TIER_PERMISSIONS["Professional"] + 1,
            SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
            SUBSCRIPTION_TIER_PERMISSIONS["Cluster"] + 1,
        ],
    )
    def test_profile_model_can_sort_and_filter_functionality_for_permission(
        self, permission
    ):
        profile = Profile()
        profile.permission = permission
        assert profile._can_sort_and_filter() is True

    @pytest.mark.parametrize(
        "permission",
        [
            SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1,
            SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
            SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] - 1,
            SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] + 1,
            SUBSCRIPTION_TIER_PERMISSIONS["Professional"] - 1,
        ],
    )
    def test_profile_model_can_sort_and_filter_functionality_for_false(self, permission):
        profile = Profile()
        profile.permission = permission
        assert profile._can_sort_and_filter() is False

    # # bundle_size_limit
    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, 5),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 8),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 15),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 35),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 100),
        ],
    )
    def test_profile_model_bundle_size_limit_for_no_bundlenames(
        self, permission, limit, mocker
    ):
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=[]
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, [["1"] * 5], 5),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7], 8),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], [["1"] * 15, ["1"] * 8], 15),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 20, ["1"] * 35],
                35,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 20, ["1"] * 100],
                100,
            ),
        ],
    )
    def test_profile_model_bundle_size_limit_for_rare_bundlenames(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7, ["1"] * 8], 8),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                ],
                10,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 14,
                ],
                15,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [
                    ["1"] * 100,
                    ["1"] * 90,
                    ["1"] * 36,
                    ["1"] * 35,
                    ["1"] * 25,
                    ["1"] * 30,
                    ["1"] * 24,
                ],
                35,
            ),
        ],
    )
    def test_profile_model_bundle_size_limit_for_full_right(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7, ["1"] * 8], 8),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                ],
                10,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 10,
                ],
                10,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [
                    ["1"] * 100,
                    ["1"] * 90,
                    ["1"] * 36,
                    ["1"] * 35,
                    ["1"] * 25,
                    ["1"] * 30,
                    ["1"] * 32,
                    ["1"] * 20,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 15,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 5,
                    ["1"] * 5,
                ],
                10,
            ),
        ],
    )
    def test_profile_model_bundle_size_limit_for_almost_full_left(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [["1"] * 7, ["1"] * 8, ["1"] * 8],
                8,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 5,
                ],
                10,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 8,
                    ["1"] * 5,
                ],
                10,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [
                    ["1"] * 100,
                    ["1"] * 90,
                    ["1"] * 36,
                    ["1"] * 35,
                    ["1"] * 25,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 18,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 15,
                    ["1"] * 15,
                    ["1"] * 15,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 5,
                    ["1"] * 10,
                ],
                10,
            ),
        ],
    )
    def test_profile_model_bundle_size_limit_for_full(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit() == limit
        mocked_query.assert_called_once_with()

    # # bundle_size_limit_for_public
    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 8),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 10),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 15),
        ],
    )
    def test_profile_model_bundle_size_limit_for_public_for_no_bundlenames(
        self, permission, limit, mocker
    ):
        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=[]
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit_for_public() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], [], 8),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], [], 10),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], [], 15),
        ],
    )
    def test_profile_model_bundle_size_limit_for_public_for_empty(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit_for_public() == limit
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,limit",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], [["1"] * 9], 8),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 12, ["1"] * 9],
                8,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
                [["1"] * 28, ["1"] * 12, ["1"] * 11],
                10,
            ),
        ],
    )
    def test_profile_model_bundle_size_limit_for_public_for_almost_full(
        self, permission, collection, limit, mocker
    ):
        bundlenames = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundlenames.append(bundlename)
        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.bundle_size_limit_for_public() == limit
        mocked_query.assert_called_once_with()

    # # can_access_api
    @pytest.mark.django_db
    def test_profile_model_can_access_api_for_true(self):
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        user.profile.save()
        assert user.profile.can_access_api() is True

    @pytest.mark.django_db
    def test_profile_model_can_access_api_for_false(self):
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] - 1
        user.profile.save()
        assert user.profile.can_access_api() is False

    # # can_access_authorize
    @pytest.mark.django_db
    def test_profile_model_can_access_authorize_for_true(self):
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.address = "A" * 58
        user.profile.authorized = ""
        user.profile.save()
        assert user.profile.can_access_authorize() is True

    @pytest.mark.django_db
    def test_profile_model_can_access_authorize_for_false_without_address(self):
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.address = ""
        user.profile.authorized = ""
        user.profile.save()
        assert user.profile.can_access_authorize() is False

    @pytest.mark.django_db
    def test_profile_model_can_access_authorize_for_false(self):
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.authorized = "value"
        user.profile.save()
        assert user.profile.can_access_authorize() is False

    # # can_add_bundle_name
    @pytest.mark.django_db
    def test_profile_model_can_add_bundle_name_calls_query_bundle_names(self, mocker):
        mocker.patch("core.models.Profile.tier_name", return_value="Trial")
        mocked_query = mocker.patch("core.models.Profile._query_bundle_names")
        mocked_query.return_value.count.return_value = 1
        user = user_model.objects.create(username="callsquery")
        user.profile.can_add_bundle_name()
        mocked_query.assert_called_once_with()
        mocked_query.return_value.count.assert_called_once_with()

    @pytest.mark.django_db
    def test_profile_model_can_add_bundle_name_callstier_name(self, mocker):
        mocked_query = mocker.patch("core.models.Profile._query_bundle_names")
        mocked_query.return_value.count.return_value = 1
        mocked_teir = mocker.patch("core.models.Profile.tier_name", return_value="Foo")
        user = user_model.objects.create(username="callstiername")
        returned = user.profile.can_add_bundle_name()
        mocked_teir.assert_called_once_with()
        assert returned is False

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 4),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 7),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 9),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 17),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 19),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 37),
        ],
    )
    def test_profile_model_can_add_bundle_name_for_true(self, permission, count, mocker):
        query = mocker.MagicMock()
        query.count.return_value = count
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=query
        )
        user = user_model.objects.create(
            username="username{}{}".format(permission, count)
        )
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_add_bundle_name() is True
        mocked_query.assert_called_once_with()
        query.count.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, 10),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 3),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 10),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 8),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 18),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 18),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 40),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 38),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 100),
        ],
    )
    def test_profile_model_can_add_bundle_name_for_false(self, permission, count, mocker):
        query = mocker.MagicMock()
        query.count.return_value = count
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=query
        )
        user = user_model.objects.create(
            username="username{}{}".format(permission, count)
        )
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_add_bundle_name() is False
        mocked_query.assert_called_once_with()
        query.count.assert_called_once_with()

    # # can_add_public_bundle_name
    @pytest.mark.django_db
    def test_profile_model_can_add_public_bundle_name_returns_false_no_instance(
        self, mocker
    ):
        mocker.patch("core.models.Profile.tier_name", return_value="Trial")
        mocked_limit = mocker.patch(
            "core.models.Profile.bundle_size_limit_for_public", return_value=0
        )
        addresses = f"{TEST_ADDRESS2} {TEST_ADDRESS3}"
        user = user_model.objects.create(username="bundle_size_limit_for_public1")
        returned = user.profile.can_add_public_bundle_name(None, addresses)
        assert returned is False
        mocked_limit.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 3),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 4),
        ],
    )
    def test_profile_model_can_add_public_bundle_name_for_true_no_instance(
        self, permission, count, mocker
    ):
        mocker.patch("core.models.Profile.bundle_size_limit_for_public", return_value=10)
        bundlenames = [mocker.MagicMock()] * count
        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(
            username="username{}{}".format(permission, count)
        )
        user.profile.permission = permission
        user.profile.save()
        addresses = "1 2 3"
        assert user.profile.can_add_public_bundle_name(None, addresses) is True
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 0),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 2),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 3),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 4),
        ],
    )
    def test_profile_model_can_add_public_bundle_name_for_true_with_instance(
        self, permission, count, mocker
    ):
        mocker.patch("core.models.Profile.bundle_size_limit_for_public", return_value=10)
        bundlenames = [mocker.MagicMock()] * count
        user = user_model.objects.create(
            username="username{}{}".format(permission, count)
        )
        user.profile.permission = permission
        user.profile.save()
        unique = str(time.time())[5:]
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name=f"name-{unique}",
            addresses=TEST_ADDRESS2,
        )
        if count:
            bundlenames[0].id = bundlename.id

        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=bundlenames
        )

        addresses = "1 2 3"
        assert user.profile.can_add_public_bundle_name(bundlename.id, addresses) is True
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 1),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 3),
            (SUBSCRIPTION_TIER_PERMISSIONS["Cluster"], 5),
        ],
    )
    def test_profile_model_can_add_public_bundle_name_for_false(
        self, permission, count, mocker
    ):
        mocker.patch("core.models.Profile.bundle_size_limit_for_public", return_value=10)
        bundlenames = [mocker.MagicMock()] * count
        mocked_query = mocker.patch(
            "core.models.Profile._query_public_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(
            username="username{}{}".format(permission, count)
        )
        user.profile.permission = permission
        user.profile.save()
        addresses = "1 2 3"
        assert user.profile.can_add_public_bundle_name(None, addresses) is False
        mocked_query.assert_called_once_with()

    # # can_use_bundle_names
    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,result",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, False),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], True),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], True),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], True),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_no_bundlenames(
        self, permission, result, mocker
    ):
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = 0
        bundlenames.__iter__.return_value = []
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,count,result",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], 3, True),
            (SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"], 8, True),
            (SUBSCRIPTION_TIER_PERMISSIONS["Professional"], 18, True),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_allowed_total_count(
        self, permission, count, result, mocker
    ):
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = count
        bundlenames.__iter__.return_value = []
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, [["1"] * 5], False),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7], True),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [["1"] * 15, ["1"] * 8],
                True,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [["1"] * 20, ["1"] * 35],
                True,
            ),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_rare_bundlenames(
        self, permission, collection, result, mocker
    ):
        bundles = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundles.append(bundlename)
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = len(bundles)
        bundlenames.__iter__.return_value = bundles
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, [["1"] * 7, ["1"] * 8], False),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7, ["1"] * 8], True),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                ],
                True,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 14,
                ],
                True,
            ),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_full_right(
        self, permission, collection, result, mocker
    ):
        bundles = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundles.append(bundlename)
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = len(bundles)
        bundlenames.__iter__.return_value = bundles
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1, [["1"] * 7, ["1"] * 8], False),
            (SUBSCRIPTION_TIER_PERMISSIONS["Intro"], [["1"] * 7, ["1"] * 8], True),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                ],
                True,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 10,
                ],
                True,
            ),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_almost_full_left(
        self, permission, collection, result, mocker
    ):
        bundles = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundles.append(bundlename)
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = len(bundles)
        bundlenames.__iter__.return_value = bundles
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1,
                [["1"] * 7, ["1"] * 8],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [["1"] * 7, ["1"] * 8, ["1"] * 8],
                True,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                    ["1"] * 10,
                ],
                True,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 8,
                    ["1"] * 5,
                ],
                True,
            ),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_full(
        self, permission, collection, result, mocker
    ):
        bundles = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundles.append(bundlename)
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = len(bundles)
        bundlenames.__iter__.return_value = bundles
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "permission,collection,result",
        [
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1,
                [["1"] * 7, ["1"] * 8],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [["1"] * 7, ["1"] * 8, ["1"] * 8, ["1"] * 8],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
                [
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 5,
                ],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 15,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 12,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 2,
                    ["1"] * 10,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 5,
                ],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 8,
                    ["1"] * 5,
                ],
                False,
            ),
            (
                SUBSCRIPTION_TIER_PERMISSIONS["Professional"],
                [
                    ["1"] * 35,
                    ["1"] * 30,
                    ["1"] * 25,
                    ["1"] * 15,
                    ["1"] * 14,
                    ["1"] * 15,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 12,
                    ["1"] * 11,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 10,
                    ["1"] * 9,
                    ["1"] * 8,
                    ["1"] * 5,
                    ["1"] * 1,
                    ["1"] * 8,
                    ["1"] * 5,
                ],
                False,
            ),
        ],
    )
    def test_profile_model_can_use_bundle_names_for_more_than_allowed(
        self, permission, collection, result, mocker
    ):
        bundles = []
        for addresses in collection:
            bundlename = mocker.MagicMock()
            bundlename.addresses = " ".join(addresses)
            bundles.append(bundlename)
        bundlenames = mocker.MagicMock()
        bundlenames.count.return_value = len(bundles)
        bundlenames.__iter__.return_value = bundles
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=bundlenames
        )
        user = user_model.objects.create(username="{}permission.com".format(time.time()))
        user.profile.permission = permission
        user.profile.save()
        assert user.profile.can_use_bundle_names() is result
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    def test_profile_model_can_use_bundle_names_for_cluster(self, mocker):
        mocked_query = mocker.patch("core.models.Profile._query_bundle_names")
        user = user_model.objects.create(username="usernamecluster")
        user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]
        user.profile.save()
        assert user.profile.can_use_bundle_names() is True
        mocked_query.assert_not_called()

    # # show_sort_and_filter
    @pytest.mark.django_db
    def test_profile_model_show_sort_and_filter_calls_can_sort_and_filter(self, mocker):
        mocked_query = mocker.patch("core.models.Profile._query_bundle_names")
        mocked_sort = mocker.patch(
            "core.models.Profile._can_sort_and_filter", return_value=False
        )
        user = user_model.objects.create(username="callsquery")
        returned = user.profile.show_sort_and_filter()
        assert returned is False
        mocked_sort.assert_called_once_with()
        mocked_query.assert_not_called()

    @pytest.mark.django_db
    def test_profile_model_show_sort_and_filter_calls_query_bundle_names(self, mocker):
        mocker.patch("core.models.Profile._can_sort_and_filter", return_value=True)
        mocked_query = mocker.patch("core.models.Profile._query_bundle_names")
        mocked_query.return_value.count.return_value = 1
        user = user_model.objects.create(username="callsquery")
        returned = user.profile.show_sort_and_filter()
        assert returned is False
        mocked_query.assert_called_once_with()

    @pytest.mark.django_db
    def test_profile_model_show_sort_and_filter_returns_true(self, mocker):
        mocker.patch("core.models.Profile._can_sort_and_filter", return_value=True)
        mocked = mocker.patch("core.models.Profile._query_bundle_names")
        mocked.return_value.count.return_value = 2
        user = user_model.objects.create(username="callsquery")
        returned = user.profile.show_sort_and_filter()
        assert returned is True

    # # HELPERS
    # # bundlename_by_name
    @pytest.mark.django_db
    def test_profile_model_bundlename_by_name_returns_valid_bundle_name(self):
        profile = user_model.objects.create(username="bundlename_by_name").profile
        bundlename = BundleName.objects.create(
            profile=profile,
            name="name-b7",
            addresses=TEST_ADDRESS2,
        )
        name = bundlename.name
        assert profile.bundlename_by_name(name) == bundlename

    @pytest.mark.django_db
    def test_profile_model_bundlename_by_name_for_changed_case(self):
        profile = user_model.objects.create(username="bundlename_by_name").profile
        bundlename = BundleName.objects.create(
            profile=profile,
            name="name-b7",
            addresses=TEST_ADDRESS2,
        )
        name = bundlename.name
        assert profile.bundlename_by_name(name.upper()) == bundlename

    @pytest.mark.django_db
    def test_profile_model_bundlename_by_name_raises_404_for_invalid_name(self):
        user = user_model.objects.create()
        BundleName.objects.create(
            profile=user.profile,
            name="name-b7",
            addresses=TEST_ADDRESS2,
        )
        with pytest.raises(Http404):
            user.profile.bundlename_by_name("foobar")

    # # bundlename_system_reserved_url_path_check
    @pytest.mark.django_db
    def test_profile_model_bundlename_system_reserved_url_path_check_raises_error(
        self, mocker
    ):
        mocked_is_system = mocker.patch(
            "core.models.is_system_reserved_url_path", return_value=True
        )
        profile = user_model.objects.create(
            username="bundlename_system_reserved_url_path_check"
        ).profile
        name = "Reserved name"
        with pytest.raises(ValidationError) as exception:
            profile.bundlename_system_reserved_url_path_check(name)
            assert str(exception.value) == SYSTEM_RESERVED_URL_PATH_ERROR
        mocked_is_system.assert_called_once_with(slugified_bundle_name(name))

    @pytest.mark.django_db
    def test_profile_model_bundlename_system_reserved_url_path_check_for_valid_name(
        self, mocker
    ):
        mocked_slugified = mocker.patch("core.models.slugified_bundle_name")
        mocked_is_system = mocker.patch(
            "core.models.is_system_reserved_url_path", return_value=False
        )
        profile = user_model.objects.create(
            username="bundlename_system_reserved_url_path_check"
        ).profile
        name = "Reserved name"
        profile.bundlename_system_reserved_url_path_check(name)
        mocked_slugified.assert_called_once_with(name)
        mocked_is_system.assert_called_once_with(mocked_slugified.return_value)

    # # bundlenames
    @pytest.mark.django_db
    def test_profile_model_bundle_names_functionality(self, mocker):
        user = user_model.objects.create(email="_query_bundle_names1@subscribed.com")
        query = mocker.MagicMock()
        mocked_query = mocker.patch(
            "core.models.Profile._query_bundle_names", return_value=query
        )
        returned = user.profile.bundlenames()
        assert returned == query.all.return_value
        mocked_query.assert_called_once_with()
        query.all.assert_called_once_with()

    # # get_absolute_url
    @pytest.mark.django_db
    def test_profile_model_get_absolute_url(self):
        user = user_model.objects.create(username="username")
        assert user.profile.get_absolute_url() == "/profile/"

    # # integrity_check_for_bundlename
    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_bundlename_for_existing_bundle(
        self, mocker
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_bundlename3"
        ).profile
        returned = profile.integrity_check_for_bundlename(1, mocker.MagicMock())
        assert returned is False

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_bundlename_for_duplicate_name(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_bundlename1"
        ).profile
        name = "Old name"
        BundleName.objects.create(
            profile=profile,
            name=slugified_bundle_name(name),
            addresses=TEST_ADDRESS2,
        )
        cleaned_data = {"name": name, "addresses": TEST_ADDRESS3}
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_bundlename(None, cleaned_data)
            assert str(exception.value) == DUPLICATE_BUNDLE_NAME_ERROR

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_bundlename_raises_error_case_insensitive(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_bundlename1"
        ).profile
        name = "OldName"
        BundleName.objects.create(
            profile=profile,
            name=slugified_bundle_name(name),
            addresses=TEST_ADDRESS2,
        )
        cleaned_data = {"name": name.lower(), "addresses": TEST_ADDRESS3}
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_bundlename(None, cleaned_data)
            assert str(exception.value) == DUPLICATE_BUNDLE_NAME_ERROR

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_bundlename_for_duplicate_bundle(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_bundlename2"
        ).profile
        addresses = f"{TEST_ADDRESS2} {TEST_ADDRESS3}"
        BundleName.objects.create(
            profile=profile,
            name="old-name2",
            addresses=addresses,
        )
        cleaned_data = {"name": "new-name", "addresses": addresses}
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_bundlename(None, cleaned_data)
            assert str(exception.value) == DUPLICATE_BUNDLE_ERROR

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_bundlename_does_mothing_for_valid_data(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_bundlename3"
        ).profile
        BundleName.objects.create(
            profile=profile,
            name="old-name3",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
        )
        cleaned_data = {"name": "new-name5", "addresses": TEST_ADDRESS2}
        returned = profile.integrity_check_for_bundlename(None, cleaned_data)
        assert returned is None

    # # integrity_check_for_public_bundlename
    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_for_duplicate_name(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename1"
        ).profile
        other_profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename_other"
        ).profile
        name = "Old name"
        BundleName.objects.create(
            profile=other_profile,
            name=slugified_bundle_name(name),
            addresses=TEST_ADDRESS2,
            public=True,
        )
        cleaned_data = {
            "name": name,
            "addresses": TEST_ADDRESS3,
            "public": True,
        }
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_public_bundlename(None, cleaned_data)
            assert str(exception.value) == DUPLICATE_PUBLIC_BUNDLE_NAME_ERROR

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_case_insensitive(
        self,
    ):
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename5"
        ).profile
        other_profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename_other5"
        ).profile
        name = "OldName"
        BundleName.objects.create(
            profile=other_profile,
            name=slugified_bundle_name(name),
            addresses=TEST_ADDRESS2,
            public=True,
        )
        cleaned_data = {
            "name": name,
            "addresses": TEST_ADDRESS3,
            "public": True,
        }
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_public_bundlename(None, cleaned_data)
            assert str(exception.value) == DUPLICATE_BUNDLE_NAME_ERROR

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_same_instance(
        self, mocker
    ):
        mocked_add = mocker.patch(
            "core.models.Profile.can_add_public_bundle_name", return_value=True
        )
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename1"
        ).profile
        name = "Old name"
        bundlename = BundleName.objects.create(
            profile=profile,
            name=slugified_bundle_name(name),
            addresses=TEST_ADDRESS2,
            public=True,
        )
        cleaned_data = {
            "name": name,
            "addresses": TEST_ADDRESS3,
            "public": True,
        }
        profile.integrity_check_for_public_bundlename(bundlename.id, cleaned_data)
        mocked_add.assert_called_once_with(bundlename.id, TEST_ADDRESS3)

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_cannot_add(self, mocker):
        mocked_add = mocker.patch(
            "core.models.Profile.can_add_public_bundle_name", return_value=False
        )
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename4"
        ).profile
        bundlename = BundleName.objects.create(
            profile=profile,
            name="old-name3",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            public=True,
        )
        cleaned_data = {"name": "new-name7", "addresses": TEST_ADDRESS2, "public": True}
        with pytest.raises(ValidationError) as exception:
            profile.integrity_check_for_public_bundlename(bundlename.id, cleaned_data)
            assert str(exception.value) == PUBLIC_BUNDLE_ADDRESSES_NOT_ALLOWED_HELP_TEXT
        mocked_add.assert_called_once_with(bundlename.id, TEST_ADDRESS2)

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_for_valid_data(
        self, mocker
    ):
        mocked_add = mocker.patch(
            "core.models.Profile.can_add_public_bundle_name", return_value=True
        )
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename3"
        ).profile
        BundleName.objects.create(
            profile=profile,
            name="old-name3",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            public=True,
        )
        cleaned_data = {"name": "new-name5", "addresses": TEST_ADDRESS2, "public": True}
        returned = profile.integrity_check_for_public_bundlename(None, cleaned_data)
        assert returned is None
        mocked_add.assert_called_once_with(None, TEST_ADDRESS2)

    @pytest.mark.django_db
    def test_profile_model_integrity_check_for_public_bundlename_valid_existing(
        self, mocker
    ):
        mocked_add = mocker.patch(
            "core.models.Profile.can_add_public_bundle_name", return_value=True
        )
        profile = user_model.objects.create(
            username="integrity_check_for_public_bundlename3"
        ).profile
        bundlename = BundleName.objects.create(
            profile=profile,
            name="old-name3",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            public=True,
        )
        cleaned_data = {"name": "new-name5", "addresses": TEST_ADDRESS2, "public": True}
        returned = profile.integrity_check_for_public_bundlename(
            bundlename.id, cleaned_data
        )
        assert returned is None
        mocked_add.assert_called_once_with(bundlename.id, TEST_ADDRESS2)

    # # profile
    @pytest.mark.django_db
    def test_profile_model_profile_returns_self(self):
        user = user_model.objects.create()
        assert user.profile.profile() == user.profile

    @pytest.mark.django_db
    def test_profile_model_name_is_user_email_without_domain(self):
        user = user_model.objects.create(email="abs@abc.com")
        assert user.profile.name == "abs"


class TestProfileProperties:
    """Testing class for :class:`Profile` properties."""

    # # algorand_address
    @pytest.mark.django_db
    def test_profile_model_algorand_address_returns_stored_algorand_address(self, mocker):
        check = mocker.patch("nameservice.xchain.check_evm_address")
        user1 = user_model.objects.create(email="abs@abc1.com")
        user1.profile.address = TEST_ADDRESS
        assert user1.profile.algorand_address == TEST_ADDRESS
        check.assert_not_called()

    @pytest.mark.django_db
    def test_profile_model_algorand_address_derives_counterpart_for_evm(self, mocker):
        check = mocker.patch(
            "nameservice.xchain.check_evm_address", return_value="DERIVED"
        )
        algod = mocker.patch("utils.clients.algod_instance", return_value="CLIENT")
        user2 = user_model.objects.create(email="abs@abc2.com")
        user2.profile.address = TEST_ADDRESS_EVM
        assert user2.profile.algorand_address == "DERIVED"
        check.assert_called_once_with(TEST_ADDRESS_EVM, "CLIENT")
        algod.assert_called_once_with()

    @pytest.mark.django_db
    def test_profile_model_algorand_address_empty_when_unset(self):
        user3 = user_model.objects.create(email="abs@abc3.com")
        assert user3.profile.algorand_address == ""
        assert Profile(None).algorand_address == ""

    @pytest.mark.django_db
    def test_profile_model_algorand_address_empty_when_none(self):
        user4 = user_model.objects.create(email="abs@abc4.com")
        user4.profile.address = None
        assert user4.profile.algorand_address == ""

    # # name
    @pytest.mark.django_db
    def test_profile_model_name_is_user_first_name_and_last_name(self):
        user = user_model.objects.create(
            first_name="John", last_name="Doe", username="username", email="abs@abc.com"
        )
        assert user.profile.name == "{} {}".format(user.first_name, user.last_name)

    @pytest.mark.django_db
    def test_profile_model_name_is_user_first_name(self):
        user = user_model.objects.create(
            first_name="John", username="username", email="abs@abc.com"
        )
        assert user.profile.name == user.first_name

    @pytest.mark.django_db
    def test_profile_model_name_is_user_last_name(self):
        user = user_model.objects.create(
            last_name="Doe", username="username", email="abs@abc.com"
        )
        assert user.profile.name == user.last_name

    @pytest.mark.django_db
    def test_profile_model_name_is_user_username(self):
        user = user_model.objects.create(username="username", email="abs@abc.com")
        assert user.profile.name == user.username


class TestProfileWidgets:
    """Testing class for :class:`Profile` widgets related methods."""

    def test_profile_model_can_access_historic_widget(self, mocker):
        gate = mocker.patch("core.models.can_access_widget", return_value=True)
        profile = Profile()
        assert profile.can_access_historic_widget(3) is True
        gate.assert_called_once_with("historic", profile, 3)


class TestBundleNameModel:
    """Testing class for :class:`BundleName` model."""

    # # test helper methods
    def _create_bundlename(self):
        suffix = str(time.time()).replace(".", "")
        user = user_model.objects.create(
            email=f"{suffix}test.com",
            username=suffix,
        )
        user.profile.permission = 258_885_438_201
        user.profile.save()
        return BundleName.objects.create(
            profile=user.profile,
            name=f"BundleName {suffix}",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
        )

    def _get_constraints(self):
        """Helper to return constraints for BundleName table."""
        with connection.cursor() as cursor:
            return connection.introspection.get_constraints(
                cursor, BundleName._meta.db_table
            )

    # # fields characteristics
    @pytest.mark.parametrize(
        "name,typ",
        [
            ("profile", models.ForeignKey),
            ("name", models.CharField),
            ("addresses", models.CharField),
            ("bundle", models.CharField),
            ("public", models.BooleanField),
            ("created", models.DateTimeField),
            ("modified", models.DateTimeField),
        ],
    )
    def test_bundlename_model_fields(self, name, typ):
        assert hasattr(BundleName, name)
        assert isinstance(BundleName._meta.get_field(name), typ)

    @pytest.mark.django_db
    def test_bundlename_model_is_related_to_profile(self):
        user = user_model.objects.create()
        bundlename = BundleName()
        bundlename.profile = user.profile
        bundlename.save()
        assert bundlename in user.profile.bundlename_set.all()

    @pytest.mark.django_db
    def test_bundlename_model_cannot_save_empty_bundlename_name(self):
        profile = Profile.objects.create()
        bundlename = BundleName(
            profile=profile, name="", addresses="", bundle="some desc"
        )
        with pytest.raises(ValidationError):
            bundlename.save()
            bundlename.full_clean()

    @pytest.mark.django_db
    def test_bundlename_model_cannot_save_empty_bundlename_addresses(self):
        profile = Profile.objects.create()
        bundlename = BundleName(profile=profile, addresses="", bundle="some desc")
        with pytest.raises(ValidationError):
            bundlename.save()
            bundlename.full_clean()

    @pytest.mark.django_db
    def test_bundlename_model_cannot_save_too_long_bundlename_addresses(self):
        profile = Profile.objects.create()
        bundlename = BundleName(
            profile=profile, name="name", addresses=" ".join([TEST_ADDRESS2] * 120)
        )
        with pytest.raises(DataError):
            bundlename.save()
            bundlename.full_clean()

    @pytest.mark.django_db
    def test_bundlename_model_cannot_save_too_long_bundlename_name(self):
        profile = Profile.objects.create()
        bundlename = BundleName(profile=profile, name="xyz" * 20, addresses=TEST_ADDRESS2)
        with pytest.raises(DataError):
            bundlename.save()
            bundlename.full_clean()

    @pytest.mark.django_db
    def test_bundlename_model_public_field_set(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile, name="name5", addresses=TEST_ADDRESS2
        )
        assert bundlename.public is False

    @pytest.mark.django_db
    def test_bundlename_model_creation_datetime_field_set(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile, name="name1", addresses=TEST_ADDRESS2
        )
        assert bundlename.created <= timezone.now()

    def test_bundlename_model_default_name(self):
        bundlename = BundleName()
        assert bundlename.name == ""

    def test_bundlename_model_default_addresses(self):
        bundlename = BundleName()
        assert bundlename.addresses == ""

    def test_bundlename_model_default_bundle(self):
        bundlename = BundleName()
        assert bundlename.bundle == ""

    # # Meta
    @pytest.mark.django_db
    def test_bundlename_model_profile_bundlenames_ordering(self):
        profile1 = Profile.objects.create()
        bundlename1 = BundleName.objects.create(
            profile=profile1, name="name2", addresses=TEST_ADDRESS2
        )
        bundlename2 = BundleName.objects.create(
            profile=profile1, name="name1", addresses=TEST_ADDRESS3
        )
        bundlename3 = BundleName.objects.create(
            profile=profile1, name="name3", addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}"
        )
        assert list(BundleName.objects.all()) == [bundlename2, bundlename1, bundlename3]

    @pytest.mark.django_db
    def test_bundlename_model_unique_constraints_exist(self):
        constraints = self._get_constraints()
        names = constraints.keys()
        # Check your defined unique constraints
        assert "unique_private_profile_name" in names
        assert "unique_profile_bundle" in names
        assert "unique_public_name" in names
        # Verify they are actually UNIQUE
        assert constraints["unique_private_profile_name"]["unique"]
        assert constraints["unique_profile_bundle"]["unique"]
        assert constraints["unique_public_name"]["unique"]

    @pytest.mark.django_db
    def test_bundlename_model_indexes_exist(self):
        constraints = self._get_constraints()
        names = constraints.keys()
        # Check that indexes were created
        assert "idx_lower_name" in names
        assert "idx_lower_name_public" in names
        # Verify they are indexes (not unique constraints)
        assert constraints["idx_lower_name"]["index"]
        assert constraints["idx_lower_name_public"]["index"]

    # #  __str__
    def test_bundlename_model_string_representation(self):
        bundlename = BundleName(name="bundlename1", addresses=TEST_ADDRESS3)
        assert str(bundlename) == "bundlename1"

    # # get_absolute_url
    @pytest.mark.django_db
    def test_bundlename_model_get_absolute_url(self):
        bundlename = self._create_bundlename()
        assert bundlename.get_absolute_url() == "/profile/{}/".format(bundlename.name)

    # # is_eligible_public_bundlename
    def test_core_models_bundlename_is_eligible_public_bundlename(self):
        assert BundleName().is_eligible_public_bundlename() is True

    # # save
    @pytest.mark.django_db
    def test_bundlename_model_save_calls_slugified_bundle_name_and_sets_addresses(
        self, mocker
    ):
        user = user_model.objects.create(email="{}test.com".format(time.time()))
        mocker.patch("core.models.models.Model.save")
        mocked_slugified = mocker.patch("core.models.slugified_bundle_name")
        name = "BundleName 1"
        bundlename = BundleName(
            profile=user.profile,
            name=name,
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
        )
        bundlename.save()
        mocked_slugified.assert_called_once_with(name)
        assert bundlename.addresses == f"{TEST_ADDRESS2} {TEST_ADDRESS3}"

    @pytest.mark.django_db
    def test_bundlename_model_keeps_original_case(self):
        user = user_model.objects.create(email="{}test.com".format(time.time()))
        name = "BundleName1"
        bundlename = BundleName(profile=user.profile, name=name, addresses=TEST_ADDRESS2)
        bundlename.save()
        bundlename.name = name
        bundlename.save()
        assert bundlename.name == name

    @pytest.mark.django_db
    def test_bundlename_model_save_duplicate_bundlename_addressess_are_invalid(self):
        profile = Profile.objects.create()
        BundleName.objects.create(
            profile=profile, name="name1", addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}"
        )
        with pytest.raises(IntegrityError):
            bundlename = BundleName(
                profile=profile,
                name="name2",
                addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            )
            bundlename.save()

    @pytest.mark.django_db
    def test_bundlename_model_save_same_bundlename_addresses_to_different_profile(self):
        user1 = user_model.objects.create(username="first")
        user2 = user_model.objects.create(username="second")
        BundleName.objects.create(
            profile=user1.profile,
            name="name1",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
        )
        bundlename = BundleName(
            profile=user2.profile,
            name="name1",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
        )
        bundlename.save()

    @pytest.mark.django_db
    def test_bundlename_model_save_duplicate_name_for_public_true_is_invalid(self):
        profile = Profile.objects.create()
        profile2 = Profile.objects.create()
        BundleName.objects.create(
            profile=profile,
            name="publicname",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            public=True,
        )
        with pytest.raises(IntegrityError):
            bundlename = BundleName(
                profile=profile2,
                name="publicname",
                addresses=f"{TEST_ADDRESS} {TEST_ADDRESS3}",
                public=True,
            )
            bundlename.save()

    @pytest.mark.django_db
    def test_bundlename_model_save_duplicate_name_for_public_false_is_valid(self):
        profile = Profile.objects.create()
        profile2 = Profile.objects.create()
        BundleName.objects.create(
            profile=profile,
            name="publicname",
            addresses=f"{TEST_ADDRESS2} {TEST_ADDRESS3}",
            public=False,
        )
        bundlename = BundleName(
            profile=profile2,
            name="publicname",
            addresses=f"{TEST_ADDRESS} {TEST_ADDRESS3}",
            public=False,
        )
        bundlename.save()

    @pytest.mark.django_db
    def test_bundlename_model_save_updates_bundle_if_changed(self, mocker):
        user = user_model.objects.create(email="{}test.com".format(time.time()))
        updated = "updated"
        mocked_create = mocker.patch("core.models.create_bundle", return_value=updated)
        bundlename = BundleName(
            profile=user.profile,
            name="name2",
            addresses="addresses2",
            bundle="bundle",
        )
        bundlename.save()
        assert bundlename.bundle == updated
        mocked_create.assert_called_once_with("addresses2")

    @pytest.mark.django_db
    def test_bundlename_model_save_keeps_the_same_bundle(self, mocker):
        user = user_model.objects.create(email="{}test.com".format(time.time()))
        bundle = "bundle"
        mocked_create = mocker.patch("core.models.create_bundle", return_value=bundle)
        bundlename = BundleName(
            profile=user.profile,
            name="name2",
            addresses="addresses2",
            bundle=bundle,
        )
        bundlename.save()
        assert bundlename.bundle == bundle
        mocked_create.assert_called_once_with("addresses2")

    @pytest.mark.django_db
    def test_bundlename_model_save_calls_super_save(self, mocker):
        user = user_model.objects.create(email="{}test.com".format(time.time()))
        mocked = mocker.patch("core.models.models.Model.save")
        bundlename = BundleName(
            profile=user.profile,
            name="name2",
            addresses="addresses2",
            bundle="bundle",
        )
        kwargs = {"name1": 1, "name2": 2}
        bundlename.save(**kwargs)
        mocked.assert_called_once_with(**kwargs)

    # # bundlename
    @pytest.mark.django_db
    def test_bundlename_model_bundlename_returns_self(self):
        bundlename = self._create_bundlename()
        assert bundlename.bundlename() == bundlename

    # # PROPERTIES
    # # class_name
    def test_bundlename_model_class_name(self):
        assert BundleName().class_name == "bundlename"

    # # short_created
    @pytest.mark.django_db
    def test_bundlename_model_short_creation_property(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a1",
            addresses=TEST_ADDRESS2,
        )
        assert bundlename.short_created == bundlename.created.strftime("%x")

    # # short_modified
    @pytest.mark.django_db
    def test_bundlename_model_short_modified_property(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a2",
            addresses=TEST_ADDRESS3,
        )
        assert bundlename.short_modified == bundlename.modified.strftime("%x %X UTC")

    # # size
    @pytest.mark.django_db
    def test_bundlename_model_size_property(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a2",
            addresses=f"{TEST_ADDRESS3} {TEST_ADDRESS2} {TEST_ADDRESS}",
        )
        assert bundlename.size == 3

    # # str_created
    @pytest.mark.django_db
    def test_bundlename_model_str_creation_property(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a6",
            addresses=TEST_ADDRESS3,
        )
        assert bundlename.str_created == bundlename.created.strftime("%Y-%m-%d %H:%M:%S")

    # # str_modified
    @pytest.mark.django_db
    def test_bundlename_model_str_modified_property(self):
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a4",
            addresses=TEST_ADDRESS3,
        )
        assert bundlename.str_modified == bundlename.modified.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    # # WIDGETS
    # # can_access_historic_widget
    @pytest.mark.django_db
    def test_core_models_bundlename_can_access_historic_widget(self, mocker):
        gate = mocker.patch("core.models.can_access_widget", return_value=False)
        user = user_model.objects.create()
        bundlename = BundleName.objects.create(
            profile=user.profile,
            name="bundlename-a7",
            addresses=f"{TEST_ADDRESS} {TEST_ADDRESS2} {TEST_ADDRESS3}",
        )
        assert bundlename.can_access_historic_widget() is False
        gate.assert_called_once_with("historic", user.profile, 3)


class TestCoreModelsProfilePreferredRouter:
    """Testing class for the :class:`Profile` preferred_router preference."""

    def test_core_models_profile_preferred_router_defaults_blank(self):
        assert Profile().preferred_router == ""

    def test_core_models_profile_preferred_router_or_default_returns_choice(self, mocker):
        mocker.patch(
            "widgethost.registry.swap_routers",
            return_value=[("folks", "Folks"), ("pact", "Pact")],
        )
        assert Profile(preferred_router="pact").preferred_router_or_default() == "pact"

    def test_core_models_profile_preferred_router_or_default_first_when_unset(
        self, mocker
    ):
        mocker.patch(
            "widgethost.registry.swap_routers", return_value=[("folks", "Folks")]
        )
        assert Profile(preferred_router="").preferred_router_or_default() == "folks"

    def test_core_models_profile_preferred_router_or_default_empty_when_none(
        self, mocker
    ):
        mocker.patch("widgethost.registry.swap_routers", return_value=[])
        assert Profile().preferred_router_or_default() == ""


class TestCoreModelsProfilePreferredExplorer:
    """Testing class for the :class:`Profile` preferred_explorer preference."""

    def test_core_models_profile_preferred_explorer_defaults_blank(self):
        assert Profile().preferred_explorer == ""

    def test_core_models_profile_preferred_explorer_or_default_returns_choice(self):
        assert (
            Profile(preferred_explorer="lora").preferred_explorer_or_default() == "lora"
        )

    def test_core_models_profile_preferred_explorer_or_default_when_unset(self):
        assert Profile(preferred_explorer="").preferred_explorer_or_default() == "allo"

    def test_core_models_profile_preferred_explorer_or_default_when_unknown(self):
        assert (
            Profile(preferred_explorer="bogus").preferred_explorer_or_default() == "allo"
        )

    def test_core_models_profile_can_access_fold_setting_for_true(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
            ).can_access_fold_setting()
            is True
        )

    def test_core_models_profile_can_access_fold_setting_for_false(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"] - 1
            ).can_access_fold_setting()
            is False
        )

    def test_core_models_profile_can_access_fold_setting_above_the_tier(self):
        """A floor, not an equality: Professional and Cluster keep it."""
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]
            ).can_access_fold_setting()
            is True
        )

    def test_core_models_profile_fold_gate_sits_below_the_typeface_gate(self):
        """**The two appearance gates are deliberately different tiers.**

        Fold size is Asastatser and typeface is Professional, so a reader can
        hold one without the other. Pinned because the obvious edit when adding
        a third is to copy whichever gate is nearest and quietly move this one.
        """
        asastatser = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"])

        assert asastatser.can_access_fold_setting() is True
        assert asastatser.can_access_typeface_setting() is False

    def test_core_models_profile_can_access_typeface_setting_for_true(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Professional"]
            ).can_access_typeface_setting()
            is True
        )

    def test_core_models_profile_can_access_typeface_setting_for_false(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Professional"] - 1
            ).can_access_typeface_setting()
            is False
        )

    def test_core_models_profile_can_access_typeface_setting_above_the_tier(self):
        """The gate is a floor, not an equality -- higher tiers keep it."""
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]
            ).can_access_typeface_setting()
            is True
        )

    def test_core_models_profile_theme_gates_climb_by_tier(self):
        """Three gates, three tiers, in order: themes, the page, the fonts.

        Asserted together because they are only meaningful relative to each
        other -- each tier is defined by what the one below it cannot reach,
        and the methods sit beside each other reading almost identically.
        """
        intro = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        assert intro.can_access_theme_setting() is True
        assert intro.can_access_appearance_page() is False
        assert intro.can_access_typeface_setting() is False

        asastatser = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"])
        assert asastatser.can_access_theme_setting() is True
        assert asastatser.can_access_appearance_page() is True
        assert asastatser.can_access_typeface_setting() is False

        professional = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Professional"])
        assert professional.can_access_typeface_setting() is True

    def test_core_models_profile_no_subscription_reaches_no_theme_gate(self):
        """A signed-in reader without a tier gets what a signed-out one does.

        Signing in is not what buys the themes -- the header offers the two
        brand themes and the light/dark switch, exactly as it does to a
        visitor who never signed in at all.
        """
        free = Profile(permission=0)

        assert free.can_access_theme_setting() is False
        assert free.can_access_appearance_page() is False
        assert free.can_access_typeface_setting() is False

    def test_core_models_profile_typeface_is_a_higher_tier_than_explorer(self):
        """The two gates are deliberately different, so neither implies the other.

        Asserted rather than assumed: reusing the explorer's tier here would be
        an easy and silent way to give the feature away, since both methods sit
        beside each other and read almost identically.
        """
        entitled_for_explorer = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        assert entitled_for_explorer.can_access_explorer_setting() is True
        assert entitled_for_explorer.can_access_typeface_setting() is False

    def test_core_models_profile_can_access_explorer_setting_for_true(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"]
            ).can_access_explorer_setting()
            is True
        )

    def test_core_models_profile_can_access_explorer_setting_for_false(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1
            ).can_access_explorer_setting()
            is False
        )


class TestCoreModelsProfilePreferredLayout:
    """Testing class for the :class:`Profile` preferred_layout preference."""

    def test_core_models_profile_preferred_layout_defaults_blank(self):
        assert Profile().preferred_layout == ""

    def test_core_models_profile_preferred_layout_or_default_when_unset(self):
        assert Profile().preferred_layout_or_default() == "classic"

    def test_core_models_profile_preferred_layout_or_default_returns_choice(self):
        profile = Profile(
            preferred_layout="dynamic",
            permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"],
        )
        assert profile.preferred_layout_or_default() == "dynamic"

    def test_core_models_profile_preferred_layout_dynamic_at_intro(
        self,
    ):
        profile = Profile(
            preferred_layout="dynamic",
            permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"],
        )
        assert profile.preferred_layout_or_default() == "dynamic"

    def test_core_models_profile_preferred_layout_or_default_when_unknown(self):
        profile = Profile(
            preferred_layout="bogus",
            permission=SUBSCRIPTION_TIER_PERMISSIONS["Cluster"],
        )
        assert profile.preferred_layout_or_default() == "classic"

    def test_core_models_profile_preferred_layout_or_default_when_tier_lapses(self):
        """A layout is the benefit, so it stops applying when the tier does.

        Deliberately unlike :meth:`preferred_explorer_or_default`, which
        re-checks nothing: every explorer is worth the same, so a saved one
        keeps applying. Asserted because the two methods sit beside each other
        and reading one as the other would quietly give the feature away.
        """
        lapsed = Profile(preferred_layout="dynamic", permission=0)

        assert lapsed.preferred_layout_or_default() == "classic"
        assert lapsed.preferred_layout == "dynamic", "the choice is remembered"

    def test_core_models_profile_layout_choices_at_trial_is_default_alone(self):
        assert Profile(permission=0).layout_choices() == [("classic", "Classic")]

    def test_core_models_profile_layout_choices_grow_with_the_tier(self):
        intro = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        asastatser = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"])

        assert len(intro.layout_choices()) == 2
        assert len(asastatser.layout_choices()) == 3

    def test_core_models_profile_locked_layouts_complement_the_choices(self):
        intro = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"])
        assert len(intro.locked_layouts()) == 1

    def test_core_models_profile_locked_layouts_empty_when_all_unlocked(self):
        asastatser = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"])
        assert asastatser.locked_layouts() == []

    def test_core_models_profile_can_access_layout_setting_for_true(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"]
            ).can_access_layout_setting()
            is True
        )

    def test_core_models_profile_can_access_layout_setting_for_false(self):
        assert (
            Profile(
                permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"] - 1
            ).can_access_layout_setting()
            is False
        )

    def test_core_models_profile_can_sync_display_choices_from_intro(self):
        intro = SUBSCRIPTION_TIER_PERMISSIONS["Intro"]
        assert Profile(permission=intro).can_sync_display_choices() is True
        assert Profile(permission=intro - 1).can_sync_display_choices() is False

    def test_core_models_profile_can_access_direct_prices_from_asastatser(self):
        asastatser = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        assert Profile(permission=asastatser).can_access_direct_prices() is True
        assert Profile(permission=asastatser - 1).can_access_direct_prices() is False

    def test_core_models_profile_can_view_nfd_names_from_asastatser(self):
        asastatser = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        assert Profile(permission=asastatser).can_view_nfd_names() is True
        assert Profile(permission=asastatser - 1).can_view_nfd_names() is False

    def test_core_models_profile_can_view_wallet_totals_from_asastatser(self):
        asastatser = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        assert Profile(permission=asastatser).can_view_wallet_totals() is True
        assert Profile(permission=asastatser - 1).can_view_wallet_totals() is False

    def test_core_models_profile_uses_direct_prices_needs_choice_and_tier(self):
        asastatser = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
        assert Profile(permission=asastatser).uses_direct_prices() is False
        assert (
            Profile(permission=asastatser, direct_prices=True).uses_direct_prices()
            is True
        )
        assert (
            Profile(permission=asastatser - 1, direct_prices=True).uses_direct_prices()
            is False
        )

    def test_core_models_profile_display_choices_default_is_empty(self):
        assert Profile().display_choices == {}

    def test_core_models_profile_layout_setting_gate_is_not_the_layout_gate(self):
        """Reaching the section is not reaching every option in it.

        The coarse gate opens at Intro, and Dynamic is available there while
        Dynamic compact remains an Asastatser feature. This is the one
        preference on that page where the two questions have different answers.
        """
        intro = Profile(permission=SUBSCRIPTION_TIER_PERMISSIONS["Intro"])

        assert intro.can_access_layout_setting() is True
        assert [key for key, _ in intro.layout_choices()] == [
            "classic",
            "dynamic",
        ]
        assert [entry["tier"] for entry in intro.locked_layouts()] == [
            "Asastatser",
        ]


class TestLiveAllowanceBucket:
    """The refilling bucket behind the free live-refresh allowance.

    The refill rate and the cap are exercised where they are used, in the
    widget's own suite. What is here is what only a row has: how it prints,
    what it is worth *now* given when it was last written, and the backwards
    clock - which the widget suite also covers, but which has to be covered
    here too, because the two suites run as separate pytest invocations and
    neither one's coverage counts towards the other's threshold.
    """

    CAPACITY = 2 * 60 * 60.0
    #: 15 minutes a week, as the free band grants it.
    PER_SECOND = (15 * 60) / (7 * 24 * 60 * 60)

    def test_core_models_liveallowancebucket_str_says_what_is_left(self):
        """**Printed for a human reading the admin or a shell.** Seconds to the
        whole number: a balance is a budget, and six decimal places of it
        answers a question nobody asked."""
        bucket = LiveAllowanceBucket(key="A" * 58, balance=5400.5)

        assert str(bucket) == f"{'A' * 58}: 5400s"

    @pytest.mark.django_db
    def test_core_models_liveallowancebucket_current_balance_refills_since_modified(
        self,
    ):
        """**The refill is computed on read, not by a job.** Nothing is
        scheduled and nothing can be missed, and a key nobody watches costs one
        row and no work - so what `modified` means is "the balance was this,
        then", and the rest is arithmetic.
        """
        bucket = LiveAllowanceBucket.objects.create(
            key="B" * 58, balance=0.0, capacity=self.CAPACITY
        )
        LiveAllowanceBucket.objects.filter(pk=bucket.pk).update(
            modified=timezone.now() - datetime.timedelta(weeks=1)
        )
        bucket.refresh_from_db()

        left = bucket.current_balance(self.CAPACITY, self.PER_SECOND)

        assert round(left) == 15 * 60

    @pytest.mark.django_db
    def test_core_models_liveallowancebucket_current_balance_is_capped(self):
        """A key left alone for a year is worth what one left alone for a month
        is. Uncapped, a forgotten address would accumulate indefinitely and be
        worth farming precisely because nobody had used it."""
        bucket = LiveAllowanceBucket.objects.create(
            key="C" * 58, balance=self.CAPACITY, capacity=self.CAPACITY
        )
        LiveAllowanceBucket.objects.filter(pk=bucket.pk).update(
            modified=timezone.now() - datetime.timedelta(weeks=52)
        )
        bucket.refresh_from_db()

        assert bucket.current_balance(self.CAPACITY, self.PER_SECOND) == self.CAPACITY

    @pytest.mark.django_db
    def test_core_models_liveallowancebucket_current_balance_takes_a_given_now(self):
        """`now` exists so a test need not wait a week, and so the caller can
        read one consistent moment across several keys."""
        bucket = LiveAllowanceBucket.objects.create(
            key="D" * 58, balance=0.0, capacity=self.CAPACITY
        )

        later = bucket.modified + datetime.timedelta(weeks=2)

        assert (
            round(bucket.current_balance(self.CAPACITY, self.PER_SECOND, now=later))
            == 30 * 60
        )

    @pytest.mark.django_db
    def test_core_models_liveallowancebucket_a_backwards_clock_takes_nothing_away(
        self,
    ):
        """**A clock that steps backwards must not bill anyone.** The refill is
        `since_seconds * per_second`, so a negative interval - an NTP
        correction, a caller reading one moment across several keys that lands
        just before a row was written - would *subtract* from a balance the
        user never spent. The guard returns what is there instead.
        """
        bucket = LiveAllowanceBucket.objects.create(
            key="E" * 58, balance=1800.0, capacity=self.CAPACITY
        )

        earlier = bucket.modified - datetime.timedelta(weeks=4)

        assert (
            bucket.current_balance(self.CAPACITY, self.PER_SECOND, now=earlier) == 1800.0
        )

    @pytest.mark.django_db
    def test_core_models_liveallowancebucket_a_backwards_clock_still_caps(self):
        """The backwards branch caps too, and that is not redundant: `capacity`
        is stored per row so a tier change does not silently re-cap a balance
        earned under another grant, which means a balance legitimately *can*
        sit above the capacity it is now read against. Returning it whole
        because the interval happened to be negative would hand back the grant
        the downgrade was meant to end.
        """
        bucket = LiveAllowanceBucket.objects.create(
            key="F" * 58, balance=self.CAPACITY * 4, capacity=self.CAPACITY * 4
        )

        earlier = bucket.modified - datetime.timedelta(seconds=30)

        assert (
            bucket.current_balance(self.CAPACITY, self.PER_SECOND, now=earlier)
            == self.CAPACITY
        )


class TestAddressHoldingModel:
    """Testing class for :class:`core.models.AddressHolding`."""

    def test_address_holding_model_str(self):
        at = datetime.datetime(2026, 11, 9, tzinfo=datetime.UTC)
        holding = AddressHolding(address="ADDRESS", weight=5, at=at)
        assert str(holding) == f"ADDRESS 5 {at}"
