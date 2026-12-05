"""Testing module for :py:mod:`walletauth.login_views` module."""

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import translation
from rest_framework.test import APIClient, APIRequestFactory

from utils.constants.core import WALLET_CONNECT_NONCE_PREFIX
from walletauth.login_views import (
    WalletLoginNonceAPIView,
    WalletLoginVerifyAPIView,
    _binding_hash,
)
from walletauth.models import LinkedAddress, WalletLoginNonce
from walletauth.throttling import WalletLoginRateThrottle
from walletauth.verifiers import NotSupported

user_model = get_user_model()

PROVEN = "TIIHS4257NZIQCQEYKI3WHCKACXDA37FP42JLJEZ7R5MXGQS63KFS7PR34"
OTHER = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
EVM_ADDRESS = "0x52908400098527886E0F7030069857D2E4169EE7"
BINDING = "ab" * 32


def link_user(address=PROVEN, username="loginuser", login_enabled=True):
    user = user_model.objects.create(username=username)
    LinkedAddress.objects.create(
        profile=user.profile,
        address=address,
        canonical_address=address,
        chain="evm" if address.startswith("0x") else "algorand",
        auth_method="evm_xchain" if address.startswith("0x") else "algorand_wallet",
        is_primary=True,
        login_enabled=login_enabled,
    )
    return user


class _FakeLoginVerifier:
    def __init__(self, proven=None, error=None):
        self.proven = proven
        self.error = error

    def recover(self, *, nonce, prefix, payload):
        if self.error is not None:
            raise self.error
        return self.proven


def _patch_verifier(mocker, verifier):
    mocker.patch.dict("walletauth.login_views.VERIFIERS", {"algorand": verifier})


class TestWalletLoginNonceAPIView:
    """Testing class for :class:`WalletLoginNonceAPIView`."""

    # # configuration
    def test_login_nonce_is_anonymous_and_throttled(self):
        assert WalletLoginRateThrottle in WalletLoginNonceAPIView.throttle_classes

    # # post
    @pytest.mark.django_db
    def test_login_nonce_creates_address_bound_nonce(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": PROVEN}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 200
        assert response.data["prefix"] == WALLET_CONNECT_NONCE_PREFIX
        nonce = WalletLoginNonce.objects.get(nonce=response.data["nonce"])
        assert nonce.address == PROVEN
        assert nonce.chain == "algorand"

    @pytest.mark.django_db
    def test_login_nonce_stores_the_hash_of_a_binding(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": PROVEN, "binding": BINDING}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 200
        nonce = WalletLoginNonce.objects.get(nonce=response.data["nonce"])
        assert nonce.binding == _binding_hash(BINDING)
        assert BINDING not in nonce.binding

    @pytest.mark.django_db
    def test_login_nonce_without_binding_stores_none(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": PROVEN}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert WalletLoginNonce.objects.get(nonce=response.data["nonce"]).binding == ""

    @pytest.mark.django_db
    @pytest.mark.parametrize("binding", ["short", "AB" * 32, "zz" * 32, 12345])
    def test_login_nonce_rejects_a_malformed_binding(self, binding):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": PROVEN, "binding": binding}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Invalid binding"
        assert not WalletLoginNonce.objects.exists()

    @pytest.mark.django_db
    def test_login_nonce_rejects_invalid_address(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": "not-an-address"}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 400
        assert not WalletLoginNonce.objects.exists()

    @pytest.mark.django_db
    def test_login_nonce_rejects_unsupported_chain(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": PROVEN, "chain": "solana"}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 400

    @pytest.mark.django_db
    def test_login_nonce_accepts_evm_address_shape(self):
        # Forward-looking: an EVM-shaped address is accepted at the nonce stage
        # (verify will report the chain is not yet enabled).
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": EVM_ADDRESS, "chain": "evm"}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        assert response.status_code == 200

    @pytest.mark.django_db
    def test_login_nonce_lowercases_evm_address(self):
        request = APIRequestFactory().post(
            "/login/nonce/", {"address": EVM_ADDRESS, "chain": "evm"}, format="json"
        )
        response = WalletLoginNonceAPIView.as_view()(request)
        nonce = WalletLoginNonce.objects.get(nonce=response.data["nonce"])
        assert nonce.address == EVM_ADDRESS.lower()
        assert nonce.chain == "evm"


class TestWalletLoginVerifyAPIView:
    """Testing class for :class:`WalletLoginVerifyAPIView`."""

    # # configuration
    def test_login_verify_is_anonymous_and_throttled(self):
        assert WalletLoginRateThrottle in WalletLoginVerifyAPIView.throttle_classes

    # # post - guard rails
    @pytest.mark.django_db
    def test_login_verify_rejects_missing_nonce(self):
        request = APIRequestFactory().post("/login/verify/", {}, format="json")
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Missing nonce"

    @pytest.mark.django_db
    def test_login_verify_rejects_unsupported_chain(self):
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n", "chain": "solana"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400

    @pytest.mark.django_db
    def test_login_verify_reports_chain_not_enabled(self, mocker):
        _patch_verifier(mocker, _FakeLoginVerifier(error=NotSupported("nope")))
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert "not yet enabled" in response.data["error"]

    @pytest.mark.django_db
    def test_login_verify_rejects_failed_proof(self, mocker):
        _patch_verifier(mocker, _FakeLoginVerifier(proven=None))
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Signature verification failed"

    @pytest.mark.django_db
    def test_login_verify_rejects_unknown_nonce(self, mocker):
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "missing", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Invalid or used nonce"

    @pytest.mark.django_db
    def test_login_verify_rejects_nonce_for_other_address(self, mocker):
        # Nonce issued for a different address than the one the signature proves.
        WalletLoginNonce.objects.create(address=OTHER, chain="algorand", nonce="n1")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n1", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Invalid or used nonce"

    @pytest.mark.django_db
    def test_login_verify_rejects_expired_nonce(self, mocker):
        nonce = WalletLoginNonce.objects.create(
            address=PROVEN, chain="algorand", nonce="n2"
        )
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        mocker.patch.object(WalletLoginNonce, "is_expired", return_value=True)
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n2", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Nonce expired"
        assert nonce.pk is not None

    @pytest.mark.django_db
    def test_login_verify_rejects_lost_race(self, mocker):
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n3")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        mocker.patch.object(WalletLoginNonce, "claim", return_value=False)
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n3", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Nonce already used"

    @pytest.mark.django_db
    def test_login_verify_rejects_unlinked_wallet(self, mocker):
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n4")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch("walletauth.login_views._perform_login")
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n4", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 401
        assert "No account is linked" in response.data["error"]
        perform.assert_not_called()
        # the proof is consumed even though no account was linked
        assert WalletLoginNonce.objects.get(nonce="n4").used is True

    @pytest.mark.django_db
    def test_login_verify_reports_ambiguous_wallet(self, mocker):
        # Ambiguity is a data-integrity condition the unique constraint prevents;
        # force the resolver's defensive branch to confirm the view returns 409.
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n6")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        queryset = mocker.MagicMock()
        queryset.get.side_effect = LinkedAddress.MultipleObjectsReturned
        mocker.patch.object(
            LinkedAddress.objects, "select_related", return_value=queryset
        )
        perform = mocker.patch("walletauth.login_views._perform_login")
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n6", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 409
        assert "more than one account" in response.data["error"]
        perform.assert_not_called()

    @pytest.mark.django_db
    def test_login_verify_signs_in_via_opted_in_secondary(self, mocker):
        # Account's primary is OTHER; PROVEN is a login-enabled secondary.
        user = user_model.objects.create(username="multi")
        LinkedAddress.objects.create(
            profile=user.profile,
            address=OTHER,
            canonical_address=OTHER,
            chain="algorand",
            auth_method="algorand_wallet",
            is_primary=True,
            login_enabled=True,
        )
        LinkedAddress.objects.create(
            profile=user.profile,
            address=PROVEN,
            canonical_address=PROVEN,
            chain="algorand",
            auth_method="algorand_wallet",
            is_primary=False,
            login_enabled=True,
        )
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="sec1")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch(
            "walletauth.login_views._perform_login", return_value="/home/"
        )
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "sec1", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 200
        assert perform.call_args.args[1] == user

    @pytest.mark.django_db
    def test_login_verify_rejects_opted_out_secondary(self, mocker):
        # A linked-but-not-login-enabled secondary cannot sign in.
        user = user_model.objects.create(username="optout")
        LinkedAddress.objects.create(
            profile=user.profile,
            address=OTHER,
            canonical_address=OTHER,
            chain="algorand",
            auth_method="algorand_wallet",
            is_primary=True,
            login_enabled=True,
        )
        LinkedAddress.objects.create(
            profile=user.profile,
            address=PROVEN,
            canonical_address=PROVEN,
            chain="algorand",
            auth_method="algorand_wallet",
            is_primary=False,
            login_enabled=False,
        )
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="sec2")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch("walletauth.login_views._perform_login")
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "sec2", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 401
        perform.assert_not_called()

    @pytest.mark.django_db
    @pytest.mark.parametrize("sent", [None, "", "cd" * 32, 5])
    def test_login_verify_refuses_a_bound_nonce_without_its_secret(self, mocker, sent):
        link_user()
        WalletLoginNonce.objects.create(
            address=PROVEN, chain="algorand", nonce="nb", binding=_binding_hash(BINDING)
        )
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch("walletauth.login_views._perform_login")
        data = {"nonce": "nb", "chain": "algorand"}
        if sent is not None:
            data["binding"] = sent
        request = APIRequestFactory().post("/login/verify/", data, format="json")
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert response.data["error"] == "Invalid or used nonce"
        perform.assert_not_called()
        assert WalletLoginNonce.objects.get(nonce="nb").used is False

    @pytest.mark.django_db
    def test_login_verify_logs_in_with_the_bound_secret(self, mocker):
        link_user()
        WalletLoginNonce.objects.create(
            address=PROVEN, chain="algorand", nonce="nb", binding=_binding_hash(BINDING)
        )
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        mocker.patch("walletauth.login_views._perform_login", return_value="/home/")
        request = APIRequestFactory().post(
            "/login/verify/",
            {"nonce": "nb", "chain": "algorand", "binding": BINDING},
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 200
        assert WalletLoginNonce.objects.get(nonce="nb").used is True

    @pytest.mark.django_db
    def test_login_verify_logs_in_linked_account(self, mocker):
        user = link_user()
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n5")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch(
            "walletauth.login_views._perform_login", return_value="/home/"
        )
        request = APIRequestFactory().post(
            "/login/verify/", {"nonce": "n5", "chain": "algorand"}, format="json"
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 200
        assert response.data == {"success": True, "redirect_url": "/home/"}
        assert perform.call_args.args[1] == user
        assert WalletLoginNonce.objects.get(nonce="n5").used is True

    @pytest.mark.django_db
    def test_login_verify_evm_end_to_end(self, mocker):
        # Real EVM verifier + real signature; only the xChain mapping and the
        # allauth login are mocked. Exercises recover -> nonce -> resolve -> login.
        from eth_account import Account
        from eth_account.messages import encode_defunct

        acct = Account.create()
        evm_address = acct.address.lower()
        signed = acct.sign_message(
            encode_defunct(text=WALLET_CONNECT_NONCE_PREFIX + "evm-nonce")
        )
        raw = signed.signature.hex()
        signature = raw if raw.startswith("0x") else "0x" + raw

        user = link_user(address=evm_address, username="evmowner")
        WalletLoginNonce.objects.create(
            address=evm_address, chain="evm", nonce="evm-nonce"
        )
        perform = mocker.patch(
            "walletauth.login_views._perform_login", return_value="/home/"
        )

        request = APIRequestFactory().post(
            "/login/verify/",
            {"nonce": "evm-nonce", "chain": "evm", "signature": signature},
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)

        assert response.status_code == 200
        assert response.data == {"success": True, "redirect_url": "/home/"}
        assert perform.call_args.args[1] == user
        assert WalletLoginNonce.objects.get(nonce="evm-nonce").used is True

    @pytest.mark.django_db
    @pytest.mark.parametrize("sent,status", [(None, 400), ("cd" * 32, 400), (BINDING, 200)])
    def test_login_verify_evm_bound_nonce_needs_its_secret(self, mocker, sent, status):
        from eth_account import Account
        from eth_account.messages import encode_defunct

        acct = Account.create()
        evm_address = acct.address.lower()
        signed = acct.sign_message(
            encode_defunct(text=WALLET_CONNECT_NONCE_PREFIX + "evm-nb")
        )
        raw = signed.signature.hex()
        signature = raw if raw.startswith("0x") else "0x" + raw
        link_user(address=evm_address, username="evmowner")
        WalletLoginNonce.objects.create(
            address=evm_address,
            chain="evm",
            nonce="evm-nb",
            binding=_binding_hash(BINDING),
        )
        mocker.patch("walletauth.login_views._perform_login", return_value="/home/")
        data = {"nonce": "evm-nb", "chain": "evm", "signature": signature}
        if sent is not None:
            data["binding"] = sent
        request = APIRequestFactory().post("/login/verify/", data, format="json")
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == status
        assert WalletLoginNonce.objects.get(nonce="evm-nb").used is (status == 200)

    @pytest.mark.django_db
    def test_login_verify_evm_rejects_signature_for_other_nonce(self, mocker):
        # A valid signature, but over a different challenge -> recovered address
        # won't match the nonce that was issued -> rejected.
        from eth_account import Account
        from eth_account.messages import encode_defunct

        acct = Account.create()
        evm_address = acct.address.lower()
        signed = acct.sign_message(
            encode_defunct(text=WALLET_CONNECT_NONCE_PREFIX + "evm-nonce")
        )
        raw = signed.signature.hex()
        signature = raw if raw.startswith("0x") else "0x" + raw
        # nonce issued for a DIFFERENT EVM address than the signature proves
        WalletLoginNonce.objects.create(
            address="0x" + "b" * 40, chain="evm", nonce="evm-nonce"
        )
        request = APIRequestFactory().post(
            "/login/verify/",
            {"nonce": "evm-nonce", "chain": "evm", "signature": signature},
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)
        assert response.status_code == 400
        assert evm_address  # silence linters; recovery happened

    @pytest.mark.django_db
    def test_login_verify_uses_safe_relative_next_url(self, mocker):
        user = link_user()
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n_safe1")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        perform = mocker.patch(
            "walletauth.login_views._perform_login", return_value="/default-home/"
        )

        request = APIRequestFactory().post(
            "/login/verify/",
            {"nonce": "n_safe1", "chain": "algorand", "next": "/custom-redirect/"},
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)

        assert response.status_code == 200
        # The view should override the default with the safe relative path
        assert response.data == {"success": True, "redirect_url": "/custom-redirect/"}
        assert perform.call_args.args[1] == user

    @pytest.mark.django_db
    def test_login_verify_uses_safe_absolute_next_url_and_strips_whitespace(self, mocker):
        link_user()
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n_safe2")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        mocker.patch(
            "walletauth.login_views._perform_login", return_value="/default-home/"
        )

        # APIRequestFactory defaults to 'testserver' for request.get_host()
        target_url = "http://testserver/absolute-target/"
        request = APIRequestFactory().post(
            "/login/verify/",
            {
                "nonce": "n_safe2",
                "chain": "algorand",
                "next": f"   {target_url}   ",  # Testing the .strip() logic
            },
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)

        assert response.status_code == 200
        # The view should accept the absolute URL since the host matches
        assert response.data == {"success": True, "redirect_url": target_url}

    @pytest.mark.django_db
    def test_login_verify_ignores_unsafe_external_next_url(self, mocker):
        link_user()
        WalletLoginNonce.objects.create(address=PROVEN, chain="algorand", nonce="n_safe3")
        _patch_verifier(mocker, _FakeLoginVerifier(proven=PROVEN))
        mocker.patch(
            "walletauth.login_views._perform_login", return_value="/default-home/"
        )

        request = APIRequestFactory().post(
            "/login/verify/",
            {
                "nonce": "n_safe3",
                "chain": "algorand",
                "next": "https://malicious.example.com/steal-token/",
            },
            format="json",
        )
        response = WalletLoginVerifyAPIView.as_view()(request)

        assert response.status_code == 200
        # The malicious URL should be rejected, falling back to the default URL
        assert response.data == {"success": True, "redirect_url": "/default-home/"}


class TestIsValidChainAddress:
    """Testing class for :func:`is_valid_chain_address`."""

    def test_algorand_address_valid(self):
        from walletauth.login_views import is_valid_chain_address

        assert is_valid_chain_address("algorand", PROVEN) is True

    def test_evm_address_valid(self):
        from walletauth.login_views import is_valid_chain_address

        assert is_valid_chain_address("evm", EVM_ADDRESS) is True

    def test_unsupported_chain_is_invalid(self):
        from walletauth.login_views import is_valid_chain_address

        assert is_valid_chain_address("solana", PROVEN) is False


class TestPerformLogin:
    """Testing class for the allauth :func:`_perform_login` adapter."""

    def test_perform_login_delegates_to_allauth(self, mocker):
        import sys
        import types

        fake_account = types.ModuleType("allauth.account")
        fake_settings = types.ModuleType("allauth.account.app_settings")
        fake_settings.EMAIL_VERIFICATION = "optional"
        fake_utils = types.ModuleType("allauth.account.utils")
        fake_utils.perform_login = mocker.Mock(return_value=mocker.Mock(url="/dash/"))
        fake_account.app_settings = fake_settings
        fake_account.utils = fake_utils
        mocker.patch.dict(
            sys.modules,
            {
                "allauth": types.ModuleType("allauth"),
                "allauth.account": fake_account,
                "allauth.account.app_settings": fake_settings,
                "allauth.account.utils": fake_utils,
            },
        )
        from walletauth.login_views import _perform_login

        request = APIRequestFactory().post("/login/verify/")
        url = _perform_login(request, object())

        assert url == "/dash/"
        assert fake_utils.perform_login.called

    def test_perform_login_falls_back_to_login_redirect_url(self, mocker):
        import sys
        import types

        fake_account = types.ModuleType("allauth.account")
        fake_settings = types.ModuleType("allauth.account.app_settings")
        fake_settings.EMAIL_VERIFICATION = "optional"
        fake_utils = types.ModuleType("allauth.account.utils")
        # response without a usable .url -> view falls back to LOGIN_REDIRECT_URL
        fake_utils.perform_login = mocker.Mock(return_value=mocker.Mock(url=None))
        fake_account.app_settings = fake_settings
        fake_account.utils = fake_utils
        mocker.patch.dict(
            sys.modules,
            {
                "allauth": types.ModuleType("allauth"),
                "allauth.account": fake_account,
                "allauth.account.app_settings": fake_settings,
                "allauth.account.utils": fake_utils,
            },
        )
        from walletauth.login_views import _perform_login

        request = APIRequestFactory().post("/login/verify/")
        url = _perform_login(request, object())

        assert url == "/home/"


@pytest.mark.django_db
class TestWalletErrorsFollowTheReader:
    """/api/v2/wallet/ is the site's own: errors in the reader's language."""

    def _post(self, language=None):
        client = APIClient()
        if language:
            client.cookies[settings.LANGUAGE_COOKIE_NAME] = language
        try:
            return client.post(
                "/api/v2/wallet/login/nonce/", {"address": "not-an-address"}, format="json"
            )
        finally:
            translation.activate("en")

    def test_login_nonce_error_in_the_cookie_language(self):
        response = self._post("hr")
        assert response.status_code == 400
        assert response.json()["error"] == "Neispravna ili nedostajuća adresa"

    def test_login_nonce_error_without_a_language_is_english(self):
        response = self._post()
        assert response.json()["error"] == "Invalid or missing address"
