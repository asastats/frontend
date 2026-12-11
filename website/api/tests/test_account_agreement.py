"""The 24 account routes agree with one another about the same account.

Only the engine, Redis and the name service are replaced, under the code that resolves
the account: the routes, their arguments and every filter are the real ones.
"""

import copy
import json
from pathlib import Path
from urllib.parse import quote

import pytest
from algosdk.encoding import encode_address
from django.contrib.auth.models import User
from rest_framework.test import APIClient

SAMPLE = json.loads(
    (Path(__file__).resolve().parents[2] / "utils/tests/sample_serialized_540A5.json")
    .read_text()
)
ONE, TWO = SAMPLE["account_info"]["addresses"]
OTHER = encode_address(b"\x07" * 32)
BUNDLE = "540A5D8CEC896E073F9170AF0A962503E69147CF"
NAMES = {"one.algo": ONE, "two.algo": f"{ONE} {TWO}"}
#: Every spelling of an account: what the URL says, and the one it must equal.
ACCOUNTS = {ONE: ONE, "one.algo": ONE, BUNDLE: BUNDLE, "two.algo": BUNDLE}

ASA = SAMPLE["asaitems"][0]["asset"]["id"]
#: Its linked value is the price in USD.
LOFTY = 393401013
COLLECTION = SAMPLE["nftcollections"][0]
NFT = COLLECTION["nfts"][0]["nft"]["id"]
ROUTES = (
    "",
    "asas/",
    f"asas/{ASA}/",
    "nfts/",
    f"nfts/{NFT}/",
    "nftcollections/",
    f"nftcollections/{quote(COLLECTION['name'])}/",
    "entities/",
)
QUERIES = ("", "?usd=true", "?fiat=EUR", "?limit=3", "?headers=true", "?limit=2&usd=true")
CURRENCIES = ("", "?usd=true", "?fiat=EUR")


def _of(value):
    """Return the engine's payload of `value`, told apart by its amounts."""
    factor = {ONE: 1, BUNDLE: 2}.get(value, 5)
    payload = copy.deepcopy(SAMPLE)
    for item in payload["asaitems"] + payload["nftcollections"]:
        item["amount"] = item["amount"] * factor
    return payload


@pytest.fixture
def asked(mocker):
    """Return the mocked engine call; names and bundles resolve, nothing is remote."""
    mocker.patch("utils.helpers.check_name", lambda name, client: NAMES.get(name, name))
    mocker.patch("utils.helpers.algod_instance")
    redis = mocker.patch("utils.helpers.redis_instance").return_value
    redis.get.side_effect = {BUNDLE: f"{ONE} {TWO}".encode()}.get
    mocker.patch("api.views.live.subscribe", return_value=False)
    mocker.patch("api.main.latest_rates", return_value={"EUR": 0.9})
    return mocker.patch(
        "api.main.fetch_serialized_account",
        side_effect=lambda value, addresses, **kwargs: _of(value),
    )


@pytest.fixture
def read(db, asked):
    """Return a function that gets one API path and returns its JSON."""
    client = APIClient()
    client.force_authenticate(user=User.objects.create(username="agreement"))

    def get(account, path):
        response = client.get(f"/api/v2/{account}/{path}")
        assert response.status_code == 200, response.content
        return response.json()

    return get


def _comparable(item):
    """Return `item` in a form that can be sorted."""
    return json.dumps(item, sort_keys=True)


@pytest.mark.parametrize("query", QUERIES)
@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize("name", ["one.algo", "two.algo"])
def test_api_a_name_answers_as_its_account(read, asked, name, route, query):
    by_name = read(name, route + query)
    by_name_asked = asked.call_args
    by_account = read(ACCOUNTS[name], route + query)
    assert by_name == by_account
    # the order of a bundle's addresses is not part of the account
    assert by_name_asked.args[0] == asked.call_args.args[0]
    assert sorted(by_name_asked.args[1].split()) == sorted(asked.call_args.args[1].split())


def test_api_a_bundle_asks_the_engine_for_all_its_addresses(read, asked):
    read(BUNDLE, "")
    assert asked.call_args.args[0] == BUNDLE
    assert sorted(asked.call_args.args[1].split()) == sorted([ONE, TWO])


@pytest.mark.parametrize("query", CURRENCIES)
@pytest.mark.parametrize("account", ACCOUNTS)
class TestApiPartsAgreeWithTheWholeAccount:
    """A sub-route's answer is the same part of the whole account's answer."""

    def test_api_asas(self, read, account, query):
        assert read(account, "asas/" + query) == read(account, query)["asaitems"]

    def test_api_one_asa(self, read, account, query):
        for item in read(account, query)["asaitems"][::15]:
            assert read(account, f"asas/{item['asset']['id']}/{query}") == item

    def test_api_nftcollections(self, read, account, query):
        assert read(account, "nftcollections/" + query) == read(account, query)[
            "nftcollections"
        ]

    def test_api_one_nftcollection(self, read, account, query):
        for item in read(account, query)["nftcollections"][::15]:
            path = f"nftcollections/{quote(item['name'])}/{query}"
            assert read(account, path) == item

    def test_api_nfts(self, read, account, query):
        whole = [n for c in read(account, query)["nftcollections"] for n in c["nfts"]]
        parts = read(account, "nfts/" + query)
        assert sorted(map(_comparable, parts)) == sorted(map(_comparable, whole))

    def test_api_one_nft(self, read, account, query):
        for item in read(account, "nfts/" + query)[::15]:
            assert read(account, f"nfts/{item['nft']['id']}/{query}") == item


@pytest.mark.parametrize("account", ACCOUNTS)
class TestApiFiltersAgree:
    """What a filter returns is in the unfiltered answer, unchanged."""

    @pytest.mark.parametrize("route", ["asas/", "nfts/", "nftcollections/"])
    def test_api_limit_is_the_start_of_the_list(self, read, account, route):
        assert read(account, route + "?limit=4") == read(account, route)[:4]

    @pytest.mark.parametrize("query,rate", [("?usd=true", 1), ("?fiat=EUR", 0.9)])
    @pytest.mark.parametrize("route", ["asas/", "nfts/", "nftcollections/"])
    def test_api_a_currency_changes_only_the_values(self, read, account, route, query, rate):
        price = float(SAMPLE["total"]["pricealgo"]) * rate
        for algo, fiat in zip(read(account, route), read(account, route + query), strict=True):
            assert float(fiat["value"]) == pytest.approx(
                float(algo["value"]) * price, abs=1e-6
            )
            assert fiat["amount" if "amount" in algo else "nft"] == (
                algo.get("amount") or algo.get("nft")
            )

    def test_api_nft_price_is_in_the_currency_of_its_value(self, read, account):
        for item in read(account, "nfts/?usd=true"):
            assert item["price"] == item["value"] or item["amount"] != 1

    @pytest.mark.parametrize("program", ["balance", "staking"])
    def test_api_a_program_filter_keeps_whole_programs(self, read, account, program):
        whole = {i["asset"]["id"]: i["programs"] for i in read(account, "asas/")}
        for item in read(account, f"asas/?type={program}"):
            for kept in item["programs"]:
                assert kept in whole[item["asset"]["id"]]

    @pytest.mark.parametrize("query", ["", "&usd=true", "&fiat=EUR"])
    @pytest.mark.parametrize("chosen", ["type=balance", "provider=tinyman2"])
    def test_api_a_filtered_item_is_worth_its_programs(
        self, read, account, chosen, query
    ):
        items = read(account, f"asas/?{chosen}{query}")
        assert items
        for item in items:
            programs = sum(float(row["value"]) for row in item["programs"])
            assert float(item["value"]) == pytest.approx(programs, abs=1e-4)
        assert any(float(item["value"]) for item in items)

    @pytest.mark.parametrize("query", ["", "?usd=true", "?fiat=EUR"])
    def test_api_a_linked_value_in_usd_stays_in_usd(self, read, account, query):
        linked = [
            row
            for program in read(account, f"asas/{LOFTY}/{query}")["programs"]
            for row in program.get("linked", [])
        ]
        assert [(row["info"], row["value"]) for row in linked] == [
            ("USD/LFTY0046", "29.170000")
        ]

    def test_api_entities_are_those_of_the_account(self, read, account):
        entities = read(account, "entities/")
        whole = read(account, "")
        programs = {
            (row["program"].get("type"), row["program"].get("name"))
            for item in whole["asaitems"]
            for row in item["programs"]
        }
        markets = {
            entry["market"]["name"]
            for collection in whole["nftcollections"]
            for row in collection["nfts"]
            for key in ("listings", "floor", "last_purchase", "max_purchase")
            for entry in _listed(row["nft"].get(key))
        }
        assert {
            (entry.get("type"), entry.get("name")) for entry in entities["programs"]
        } == programs
        assert {entry["name"] for entry in entities["markets"]} == markets


def _listed(value):
    """Return `value` as a list: an NFT keeps some entries in lists, some alone."""
    return value if isinstance(value, list) else [value] if value else []


@pytest.mark.parametrize("route", ROUTES)
def test_api_an_unregistered_name_is_refused(asked, db, route):
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(user=User.objects.create(username="agreement"))
    assert client.get(f"/api/v2/nosuch.algo/{route}").status_code == 400
    assert not asked.called


@pytest.mark.parametrize("route", ROUTES)
def test_api_a_name_is_503_when_the_node_is_down(asked, mocker, db, route):
    mocker.patch("utils.helpers.check_name", side_effect=ConnectionResetError)
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(user=User.objects.create(username="agreement"))
    response = client.get(f"/api/v2/one.algo/{route}")
    assert response.status_code == 503
    assert response.json() == {"detail": "Values are unavailable."}


@pytest.mark.parametrize(
    "addresses,error,status",
    [
        ("A" * 58, None, 400),
        ("x" * 58, None, 400),
        (ONE, ConnectionResetError, 503),
        ("one.algo two.algo", ConnectionResetError, 503),
    ],
)
def test_api_posted_addresses_refused(asked, mocker, db, addresses, error, status):
    if error:
        mocker.patch("utils.helpers.check_name", side_effect=error)
    client = APIClient(raise_request_exception=False)
    client.force_authenticate(user=User.objects.create(username="agreement"))
    response = client.post("/api/v2/", {"addresses": addresses}, format="json")
    assert response.status_code == status
