"""The engine's real answers are what the published API schema declares.

The Schemathesis module checks a payload of June 2026; this checks today's engine.
"""

import functools
import json
from urllib.parse import quote

import pytest
from django.contrib.auth.models import User
from drf_spectacular.generators import SchemaGenerator
from jsonschema import Draft202012Validator
from rest_framework.test import APIClient

from api.data import API_EXAMPLE_ADDRESS1, API_EXAMPLE_BUNDLE1, API_EXAMPLE_NFD_NAME1
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS

ACCOUNTS = {
    "address": API_EXAMPLE_ADDRESS1,
    "bundle": API_EXAMPLE_BUNDLE1,
    "nfdname": API_EXAMPLE_NFD_NAME1,
}
LISTS = ("", "asas/", "nfts/", "nftcollections/", "entities/")
QUERIES = ("", "?usd=true", "?limit=2", "?headers=true", "?lang=de", "?direct=true")
ASSET_ROUTES = (
    "/api/v2/prices/{id}/candles/",
    "/api/v2/prices/{id}/daily/",
    "/api/v2/asas/{id}/supply/",
    "/api/v2/asas/{id}/staking/",
    "/api/v2/asas/{id}/value/?amount=1000000",
)
USDC = 31566704
NO_SUCH_ASSET = 99999999999


def _as_json_schema(node):
    """Return OpenAPI 3.0 `node` as JSON schema: `nullable` becomes a null type."""
    if isinstance(node, list):
        return [_as_json_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    node = {key: _as_json_schema(value) for key, value in node.items()}
    # `properties` may hold a field called "nullable", which is a schema, not True
    if node.pop("nullable", None) is True:
        return {"anyOf": [node, {"type": "null"}]}
    return node


@functools.cache
def _schema():
    generated = SchemaGenerator().get_schema(request=None, public=True)
    return _as_json_schema(json.loads(json.dumps(generated, default=str)))


def _declared(path):
    """Return the schema's responses of GET `path`, told apart by its literal parts."""
    wanted = path.partition("?")[0].strip("/").split("/")
    best = None
    for template, operations in _schema()["paths"].items():
        parts = template.strip("/").split("/")
        if len(parts) != len(wanted) or "get" not in operations:
            continue
        pairs = list(zip(parts, wanted, strict=True))
        if all(part == value or part[0] == "{" for part, value in pairs):
            literal = sum(part == value for part, value in pairs)
            # the three account kinds have the same shape of path, and of answer
            if best is None or literal > best[0]:
                best = literal, operations["get"]["responses"]
    assert best, f"the schema has no GET {path}"
    return best[1]


def _errors(path, response):
    """Return what in `response` the schema doesn't declare for GET `path`."""
    declared = _declared(path).get(str(response.status_code))
    if declared is None:
        return [f"{path}: status {response.status_code} is not declared"]
    body = declared.get("content", {}).get("application/json", {}).get("schema")
    if body is None:
        return []
    validator = Draft202012Validator({**body, "components": _schema()["components"]})
    return [
        f"{path}: {'/'.join(map(str, error.absolute_path))}: {error.message[:150]}"
        for error in validator.iter_errors(response.json())
    ]


def _undeclared(value, schema, where=""):
    """Yield the fields of `value` that `schema` doesn't have."""
    seen = set()
    while "$ref" in schema or "allOf" in schema or "anyOf" in schema:
        if "$ref" in schema:
            schema = _schema()["components"]["schemas"][schema["$ref"].split("/")[-1]]
        else:
            schema = (schema.get("allOf") or schema["anyOf"])[0]
        if id(schema) in seen:
            return
        seen.add(id(schema))
    if isinstance(value, list):
        for item in value:
            yield from _undeclared(item, schema.get("items", {}), where)
    elif isinstance(value, dict) and schema.get("properties"):
        for key, item in value.items():
            if key not in schema["properties"]:
                yield f"{where}.{key}"
            else:
                yield from _undeclared(item, schema["properties"][key], f"{where}.{key}")


@pytest.fixture
def client(db):
    """Return an API client at the highest tier."""
    user = User.objects.create(username="schema")
    user.profile.permission = SUBSCRIPTION_TIER_PERMISSIONS["Cluster"]
    user.profile.save()
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.parametrize("query", QUERIES)
@pytest.mark.parametrize("account", ACCOUNTS.values(), ids=ACCOUNTS)
def test_integration_account_answers_match_the_schema(client, account, query):
    errors = []
    for route in LISTS:
        path = f"/api/v2/{account}/{route}{query}"
        response = client.get(path)
        assert response.status_code == 200, f"{path}: {response.content[:200]}"
        assert response.json(), f"{path} is empty, so nothing is checked"
        errors += _errors(path, response)
    assert not errors, f"{len(errors)} errors, such as {errors[:10]}"


@pytest.mark.parametrize("query", ["", "?usd=true"])
@pytest.mark.parametrize("account", ACCOUNTS.values(), ids=ACCOUNTS)
def test_integration_account_item_answers_match_the_schema(client, account, query):
    whole = client.get(f"/api/v2/{account}/").json()
    collections = whole["nftcollections"][:5]
    paths = [f"asas/{item['asset']['id']}/" for item in whole["asaitems"][:20]]
    paths += [f"nftcollections/{quote(c['name'], safe='')}/" for c in collections]
    paths += [f"nfts/{c['nfts'][0]['nft']['id']}/" for c in collections]
    assert len(paths) > 3
    errors = []
    for part in [*paths, f"asas/{NO_SUCH_ASSET}/", f"nfts/{NO_SUCH_ASSET}/"]:
        path = f"/api/v2/{account}/{part}{query}"
        errors += _errors(path, client.get(path))
    assert not errors, f"{len(errors)} errors, such as {errors[:10]}"


@pytest.mark.parametrize("asset", [0, USDC, NO_SUCH_ASSET])
@pytest.mark.parametrize("route", ASSET_ROUTES)
def test_integration_asset_answers_match_the_schema(client, route, asset):
    path = route.format(id=asset)
    errors = _errors(path, client.get(path))
    assert not errors, errors[:10]


@pytest.mark.parametrize("account", ACCOUNTS.values(), ids=ACCOUNTS)
def test_integration_the_engine_sends_no_undeclared_field(client, account):
    path = f"/api/v2/{account}/"
    body = _declared(path)["200"]["content"]["application/json"]["schema"]
    assert sorted(set(_undeclared(client.get(path).json(), body))) == []


@pytest.mark.parametrize(
    "broken",
    [{}, {"asaitems": 1}, {"asaitems": [{"asset": {"id": "x"}, "programs": []}]}],
)
def test_integration_a_wrong_answer_would_be_found(broken):
    class Answer:
        status_code = 200

        def json(self):
            return broken

    assert _errors(f"/api/v2/{API_EXAMPLE_ADDRESS1}/", Answer())
