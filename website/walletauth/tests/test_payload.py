"""Testing module for :py:mod:`walletauth.payload` module."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.exceptions import ParseError
from rest_framework.test import APIClient

from walletauth.payload import request_payload

ENDPOINTS = (
    "wallet_nonce",
    "wallet_verify",
    "wallet_login_nonce",
    "wallet_login_verify",
    "wallet_link_nonce",
    "wallet_link_verify",
    "wallet_swap_gate",
)


class TestWalletauthPayload:
    """Testing class for :py:func:`request_payload` and the endpoints that use it."""

    @pytest.mark.parametrize("data", [[], None, "x", 5])
    def test_walletauth_payload_refuses_a_body_that_is_no_object(self, mocker, data):
        with pytest.raises(ParseError):
            request_payload(mocker.MagicMock(data=data))

    @pytest.mark.parametrize("value", [1, [], {}, "a\x00", "\ud800"])
    @pytest.mark.parametrize("field", ["address", "chain", "nonce", "signature"])
    def test_walletauth_payload_refuses_a_field_that_is_no_text(
        self, mocker, field, value
    ):
        with pytest.raises(ParseError):
            request_payload(mocker.MagicMock(data={field: value}))

    def test_walletauth_payload_returns_the_body(self, mocker):
        data = {"address": "A", "nonce": None, "binding": 5}
        assert request_payload(mocker.MagicMock(data=data)) is data

    @pytest.mark.django_db
    @pytest.mark.parametrize("body", ["[]", "null", '"x"', '{"address": 1}'])
    @pytest.mark.parametrize("name", ENDPOINTS)
    def test_walletauth_payload_endpoints_answer_400(self, name, body):
        client = APIClient(raise_request_exception=False)
        client.force_login(get_user_model().objects.create(username="payload"))
        response = client.post(reverse(name), body, content_type="application/json")
        assert response.status_code == 400

    @pytest.mark.django_db
    @pytest.mark.parametrize("addresses", [[1], [None], ["a\x00"], "x"])
    def test_walletauth_payload_gate_refuses_addresses(self, addresses):
        client = APIClient(raise_request_exception=False)
        response = client.post(
            reverse("wallet_swap_gate"), {"addresses": addresses}, format="json"
        )
        assert response.status_code == 400
