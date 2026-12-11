"""Generated requests to every operation of the published API never answer 5xx.

Each answer also has a status, and a JSON body, the published schema declares.

Engine, Redis and network are stubbed: never point this at a running site, as
POST stores bundles. Scope and how to widen it: docs/logbook.md.
"""

import copy
import json
import logging
import socket
from pathlib import Path

import pytest
from algosdk.encoding import is_valid_address
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.signals import request_finished, request_started
from django.core.wsgi import get_wsgi_application
from django.db import close_old_connections
from drf_spectacular.generators import SchemaGenerator
from rest_framework.throttling import SimpleRateThrottle

from utils.constants.core import INVALID_ADDRESS_TEXT

schemathesis = pytest.importorskip("schemathesis")

from hypothesis import HealthCheck, settings  # noqa: E402
from schemathesis.checks import not_a_server_error  # noqa: E402
from schemathesis.specs.openapi.checks import (  # noqa: E402
    response_schema_conformance,
    status_code_conformance,
)

ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
BUNDLE = "a" * 40
SAMPLE = json.loads(
    (
        Path(__file__).resolve().parents[2] / "utils/tests/sample_serialized_540A5.json"
    ).read_text()
)
PHRASE = {"msgid": "{0} days left", "args": ["3"], "plural": "x", "count": 3}


def _as_sent_now(payload):
    """Return the captured `payload` with the fields the engine added since.

    :param payload: the engine's answer of June 2026
    :type payload: dict
    :return: dict
    """
    for item in payload["notevals"]:
        item.update(id=item["asset"]["id"], reason="", note="")
    # the engine sends no asset it knows nothing of
    payload["notevals"][0]["asset"] = None
    for item in payload["asaitems"]:
        item["asset"]["category"] = None
        for link in item["asset"]["links"]:
            link["title_phrase"] = PHRASE
        for program in item["programs"]:
            program["program"]["name_phrase"] = PHRASE
            for linked in program.get("linked") or ():
                linked["info_phrase"] = PHRASE
    for collection in payload["nftcollections"]:
        collection["id"] = None
    return payload


SAMPLE = _as_sent_now(SAMPLE)

schema = schemathesis.openapi.from_dict(
    json.loads(
        json.dumps(SchemaGenerator().get_schema(request=None, public=True), default=str)
    )
)
schema.app = get_wsgi_application()
# a crash is a 500 page, as in production, so the check reports it
schema.raise_app_exceptions = False


def _checked_address(entry, raise_error=False):
    """Return the address `entry` names, with no nameservice asked.

    :param entry: address or name
    :type entry: str
    :param raise_error: should an invalid entry raise
    :type raise_error: Boolean
    :return: str
    """
    if entry.lower().endswith(".algo") and len(entry) % 2:
        return ADDRESS  # the names of even length are the unregistered ones
    if is_valid_address(entry):
        return entry
    if raise_error:
        raise ValidationError(INVALID_ADDRESS_TEXT)
    return ""


@pytest.fixture
def kept_connection():
    """Keep the test's database connection open between requests.

    Django's test client does the same; a bare WSGI call closes it.
    """
    signals = (request_started, request_finished)
    for signal in signals:
        signal.disconnect(close_old_connections)
    yield
    for signal in signals:
        signal.connect(close_old_connections)


@pytest.fixture
def stubbed(db, kept_connection, mocker, caplog):
    """Sign every request in and replace what the API reads from elsewhere."""

    def no_network(_, address):
        raise AssertionError(f"not stubbed: connection to {address}")

    mocker.patch.object(socket.socket, "connect", no_network)
    # thousands of expected 400s would bury a failure
    caplog.set_level(logging.ERROR)

    user = User.objects.create(username="properties")
    mocker.patch(
        "api.authentication.RevocableJWTAuthentication.authenticate",
        return_value=(user, "token"),
    )
    mocker.patch.object(SimpleRateThrottle, "allow_request", return_value=True)
    mocker.patch("api.prices.PriceTierThrottle.allow_request", return_value=True)
    mocker.patch("api.views.live.subscribe", return_value=False)
    for module in ("api.helpers", "core.helpers"):
        mocker.patch(f"{module}.check_algorand_address", _checked_address)
    for module in ("api.helpers", "api.views"):
        mocker.patch(
            f"{module}.check_bundle_addresses", return_value=f"{ADDRESS} {ADDRESS}"
        )
        mocker.patch(f"{module}.create_bundle", return_value=BUNDLE)
    mocker.patch(
        "api.main.fetch_serialized_account",
        side_effect=lambda *args, **kwargs: copy.deepcopy(SAMPLE),
    )
    mocker.patch("api.main.latest_rates", return_value={"EUR": 0.9})
    mocker.patch("api.value._algo_usd", return_value=0.2)
    mocker.patch(
        "api.client.asset_value",
        side_effect=lambda asset_id, amount: {
            "asset_id": asset_id,
            "amount": amount,
            "value_algo": 1.5,
            "venues": [],
        },
    )
    mocker.patch(
        "api.client.asset_supply",
        side_effect=lambda asset_id: {
            "asset_id": asset_id,
            "decimals": 6,
            "total": "10",
            "circulating": "5",
            "circulating_share": 0.5,
            "method": "reserve",
            "reserve": None,
            "burned": None,
        },
    )
    mocker.patch(
        "api.client.asset_staking",
        side_effect=lambda asset_id: {"asset_id": asset_id, "options": []},
    )
    mocker.patch(
        "api.client.price_candles",
        side_effect=lambda asset_id, params: {
            "asset": {"id": asset_id, "name": "A", "unit": "A", "decimals": 6},
            "quote": params["quote"],
            "interval": params["interval"],
            "as_of": 100,
            "next": None,
            "candles": [],
        },
    )
    mocker.patch(
        "api.client.prices_latest",
        side_effect=lambda ids, quote: [
            {"asset_id": asset_id, "price": 1.0, "lockup": 2.0} for asset_id in ids
        ],
    )


# derandomize: the same requests on every run, so a push never fails by chance
@schema.parametrize()
@settings(
    max_examples=50,
    deadline=None,
    derandomize=True,
    database=None,
    suppress_health_check=list(HealthCheck),
)
def test_api_answers_as_the_schema_says(stubbed, case):
    case.call_and_validate(
        checks=[
            not_a_server_error,
            status_code_conformance,
            response_schema_conformance,
        ]
    )


def test_api_schema_covers_the_api():
    """An empty or shrunken schema would pass the test above by testing nothing."""
    operations = {result.ok().label for result in schema.get_all_operations()}
    assert len(operations) >= 34
    assert {
        "POST /api/v2/",
        "GET /api/v2/{address}/asas/",
        "POST /api/v2/token/",
    } <= operations
