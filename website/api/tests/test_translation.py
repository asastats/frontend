"""Testing module for :py:mod:`api.translation` module."""

import copy

import pytest
from django.contrib.auth.models import User
from django.utils import translation
from rest_framework.exceptions import NotAuthenticated
from rest_framework.test import APIClient

from api.data import API_EXAMPLE_ADDRESS1
from api.main import fiat_choices_text
from api.tiers import bundle_limit_text
from api.translation import translated_engine_text


@pytest.fixture(autouse=True)
def _english_after():
    """A request through the middleware leaves its language active in this thread."""
    yield
    translation.activate("en")


def _payload():
    return {
        "account_info": {"addresses": [API_EXAMPLE_ADDRESS1], "online": True},
        "asaitems": [
            {
                "value": "1.5",
                "asset": {
                    "id": 31566704,
                    "name": "USDC",
                    "links": [
                        {
                            "provider": {"name": "DEX Screener", "info": "x"},
                            "link": "https://dexscreener.com/algorand/31566704",
                            "title": "ALGO page on DEX Screener",
                        }
                    ],
                },
                "programs": [
                    {
                        "program": {
                            "type": "Staked",
                            "name": "Bid on Algogems",
                            "name_phrase": {"msgid": "Bid on {0}", "args": ["Algogems"]},
                            "code": "PACT",
                        },
                        "amount": 5,
                        "linked": [
                            {"text": "Available", "value": "2"},
                            {
                                "text": "Expiry",
                                "info": "Expires in 3 days",
                                "info_phrase": {
                                    "msgid": "Expires in {0} day",
                                    "plural": "Expires in {0} days",
                                    "count": 3,
                                    "args": ["3"],
                                },
                            },
                        ],
                    }
                ],
            }
        ],
        "programs": [{"type": "Staked", "name": "Pact farm", "code": "PF"}],
    }


class TestApiTranslation:
    """Testing class for :py:func:`api.translation.translated_engine_text`."""

    def test_api_translation_english_returns_the_same_object(self):
        data = _payload()
        with translation.override("en"):
            assert translated_engine_text(data) is data

    def test_api_translation_translates_the_engine_fields(self):
        with translation.override("hr"):
            result = translated_engine_text(_payload())
        position = result["asaitems"][0]["programs"][0]
        assert position["program"]["type"] == "U stakingu"
        assert position["program"]["name"] == "Ponuda za Algogems"
        assert position["linked"][0]["text"] == "Dostupno"
        assert position["linked"][1]["info"] == "Ističe nakon 3 dana"
        assert result["asaitems"][0]["asset"]["links"][0]["title"] == (
            "Stranica ALGO-a na DEX Screeneru"
        )
        assert result["programs"][0] == {
            "type": "U stakingu",
            "name": "Pact farma",
            "code": "PF",
        }

    def test_api_translation_keeps_codes_numbers_and_phrases(self):
        data = _payload()
        with translation.override("hr"):
            result = translated_engine_text(data)
        position = result["asaitems"][0]["programs"][0]
        assert position["program"]["code"] == "PACT"
        assert position["program"]["name_phrase"] == {
            "msgid": "Bid on {0}",
            "args": ["Algogems"],
        }
        assert position["amount"] == 5
        assert position["linked"][0]["value"] == "2"
        assert result["asaitems"][0]["asset"]["name"] == "USDC"
        assert result["account_info"] == data["account_info"]

    def test_api_translation_leaves_the_input_unchanged(self):
        data = _payload()
        original = copy.deepcopy(data)
        with translation.override("de"):
            translated_engine_text(data)
        assert data == original

    def test_api_translation_unknown_text_stays_english(self):
        data = {"programs": [{"program": {"type": "", "name": "Algogems"}}]}
        with translation.override("hr"):
            result = translated_engine_text(data)
        assert result["programs"][0]["program"] == {"type": "", "name": "Algogems"}

    def test_api_translation_other_links_and_values_pass_through(self):
        data = {"links": [{"link": "https://x"}], "linked": [None], "nfts": [1, "a"]}
        with translation.override("hr"):
            assert translated_engine_text(data) == data


@pytest.mark.django_db
class TestApiTranslationThroughTheApi:
    """`?lang=` from request to response."""

    @pytest.fixture
    def client(self, mocker):
        mocker.patch("api.views.live.subscribe", return_value=False)
        mocker.patch("api.views.fetch_and_serialize_account", return_value=_payload())
        client = APIClient()
        client.force_authenticate(user=User.objects.create(username="apilang"))
        return client

    def _name(self, response):
        return response.json()["asaitems"][0]["programs"][0]["program"]["name"]

    def test_api_translation_lang_translates_the_account(self, client):
        response = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/?lang=hr")
        assert response.status_code == 200
        assert self._name(response) == "Ponuda za Algogems"
        assert response["Content-Language"] == "hr"

    def test_api_translation_without_lang_is_english(self, client):
        response = client.get(
            f"/api/v2/{API_EXAMPLE_ADDRESS1}/", HTTP_ACCEPT_LANGUAGE="hr"
        )
        assert self._name(response) == "Bid on Algogems"

    def test_api_translation_unknown_lang_is_english(self, client):
        response = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/?lang=xx")
        assert self._name(response) == "Bid on Algogems"

    def test_api_translation_lang_changes_the_etag(self, client):
        english = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/")
        croatian = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/?lang=hr")
        assert english["ETag"] != croatian["ETag"]

    def test_api_translation_lang_translates_the_entities(self, client):
        response = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/entities/?lang=hr")
        assert response.status_code == 200
        program = response.json()["programs"][0]
        assert (program["type"], program["name"]) == ("U stakingu", "Ponuda za Algogems")

    def test_api_translation_lang_translates_drf_detail(self, db):
        response = APIClient().get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/?lang=de")
        with translation.override("de"):
            expected = str(NotAuthenticated.default_detail)
        assert response.status_code == 401
        assert response.json()["detail"] == expected
        assert expected != "Authentication credentials were not provided."

    def test_api_translation_drf_detail_without_lang_is_english(self, db):
        response = APIClient().get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/")
        assert response.json()["detail"] == (
            "Authentication credentials were not provided."
        )

    def test_api_translation_filters_match_the_english(self, client):
        response = client.get(f"/api/v2/{API_EXAMPLE_ADDRESS1}/asas/?type=staked&lang=hr")
        assert response.status_code == 200
        assert response.json()[0]["programs"][0]["program"]["type"] == "U stakingu"

    def test_api_translation_schema_stays_english(self, db):
        assert "lang" in APIClient().get("/api/v2/schema/?lang=hr").content.decode()


@pytest.mark.django_db
class TestApiTranslationDetailMessages:
    """Our own `detail` texts follow `?lang=`."""

    def test_api_translation_keyless_detail_in_lang(self):
        response = APIClient().get(f"/api/v2/asas/{2**64}/staking/?lang=hr")
        assert response.status_code == 404
        assert response.json() == {"detail": f"Nema tokena {2**64}."}

    def test_api_translation_keyless_detail_without_lang(self):
        response = APIClient().get(f"/api/v2/asas/{2**64}/supply/")
        assert response.json() == {"detail": f"No asset {2**64}."}

    def test_api_translation_validation_detail_in_lang(self):
        client = APIClient()
        client.force_authenticate(user=User.objects.create(username="apilangvalue"))
        response = client.get("/api/v2/asas/1/value/?amount=x&lang=de")
        assert response.status_code == 400
        assert response.json() == {
            "detail": "amount muss eine positive ganze Zahl von Basiseinheiten sein."
        }

    def test_api_translation_lazy_constant_in_lang(self):
        client = APIClient()
        client.force_authenticate(user=User.objects.create(username="apilangname"))
        response = client.get("/api/v2/somename/?lang=hr")
        assert response.status_code == 404
        assert response.json() == {"detail": "Nazivi skupina još nisu dostupni kroz API."}


class TestApiTranslationHelpers:
    def test_api_translation_fiat_choices_text(self, settings):
        settings.FIAT_CURRENCIES = ("USD", "EUR")
        with translation.override("hr"):
            assert fiat_choices_text() == "Jedno od: ['USD', 'EUR']."

    def test_api_translation_bundle_limit_text(self):
        with translation.override("hr"):
            assert bundle_limit_text(7, 5) == (
                "Broj adresa u ovoj skupini: 7; tvoja pretplata dopušta najviše 5 "
                "po zahtjevu."
            )
