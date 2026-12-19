"""Check a deployed site and its engine, only reading: python scripts/deploy_check.py

Exits 1 if anything fails. Needs no key; standard library only, and `jsonschema` for
the API's answers. What each check is for: docs/logbook.md.
"""

import http.client
import json
import re
import sys
import time
from urllib.parse import urlsplit

SITE = "https://www.asastats.com"
ENGINE = "https://api.asastats.com"
ADDRESS = "2EVGZ4BGOSL3J64UYDE2BUGTNTBZZZLI54VUQQNZZLYCDODLY33UGXNSIU"
BUNDLE = "540A5D8CEC896E073F9170AF0A962503E69147CF"
USDC = 31566704
#: Seconds between requests: nginx limits pages per address.
PAUSE = 1
TIMEOUT = 60

PAGES = {
    "/": b"ASA Stats",
    f"/{ADDRESS}": b"consolidated",
    f"/{BUNDLE}": b"consolidated",
    "/about/": b"ASA Stats",
    "/faq/": b"ASA Stats",
    "/subscriptions/": b"ASA Stats",
    "/dao/": b"ASA Stats",
    "/nft/market/": b"ASA Stats",
    f"/holders/{USDC}/": b"ASA Stats",
    "/methodology/": b"ASA Stats",
    "/accounts/login/": b"password",
    "/api/v2/schema/swagger-ui/": b"swagger",
}
#: Template of the published schema, and the path asked for.
API = {
    "/api/v2/prices/{asset_id}/daily/": f"/api/v2/prices/{USDC}/daily/",
    "/api/v2/asas/{asset_id}/supply/": f"/api/v2/asas/{USDC}/supply/",
    "/api/v2/asas/{asset_id}/staking/": f"/api/v2/asas/{USDC}/staking/",
}
#: Where a signed-out reader goes: to sign in, or nowhere.
PRIVATE = (
    "/home/",
    "/profile/",
    f"/widgets/historic/{BUNDLE}",
    f"/widgets/pnl/{BUNDLE}",
    f"/widgets/alerts/{BUNDLE}",
)
KEYED = (
    f"/api/v2/{ADDRESS}/",
    f"/api/v2/{BUNDLE}/",
    "/api/v2/asastats.algo/",
    "/api/v2/settings/",
)
failures = []


def ask(method, url, headers=None, body=None):
    """Return the status, headers and body of one request, no redirect followed."""
    time.sleep(PAUSE)
    parts = urlsplit(url)
    secure = parts.scheme == "https"
    kind = http.client.HTTPSConnection if secure else http.client.HTTPConnection
    connection = kind(parts.netloc, timeout=TIMEOUT)
    target = parts.path + (f"?{parts.query}" if parts.query else "")
    try:
        connection.putrequest(method, target, skip_accept_encoding=True)
        for name, value in {"User-Agent": "deploy-check", **(headers or {})}.items():
            connection.putheader(name, value)
        if body is not None:
            connection.putheader("Content-Length", str(len(body)))
        connection.endheaders(body)
        response = connection.getresponse()
        content = b"" if response.status == 101 else response.read()
        return response.status, response.headers, content
    finally:
        connection.close()


def check(what, good, found=""):
    """Print one result, and keep a failure."""
    print(f"{'ok  ' if good else 'FAIL'}  {what}{'' if good else f'  -> {found}'}")
    if not good:
        failures.append(what)


def answer(method, url, what, good, **kwargs):
    """Check one request with `good`, a function of the status, headers and body."""
    try:
        status, headers, body = ask(method, url, **kwargs)
    except (OSError, http.client.HTTPException) as error:
        check(what, False, repr(error))
        return None
    found = f"{status} {headers.get('Location', '')} {body[:80]!r}"
    check(what, good(status, headers, body), found)
    return body


def status_is(*wanted):
    """Return a check that the status is one of `wanted`."""
    return lambda status, headers, body: status in wanted


def pages():
    """The main pages answer, whole."""
    for path, text in PAGES.items():
        answer(
            "GET",
            SITE + path,
            f"page {path}",
            # a page cut short has no closing tag, and its scripts are dead
            lambda status, headers, body, text=text: (
                status == 200 and text in body and b"</html>" in body[-200:].lower()
            ),
        )


def voting():
    """Voting is on, and its newest session opens."""
    body = answer(
        "GET",
        f"{SITE}/dao/",
        "voting available",
        # the page itself answers 200 with voting off
        lambda status, headers, body: (
            status == 200 and b"id-dao-unavailable" not in body
        ),
    )
    sessions = [int(found) for found in re.findall(rb"/dao/session/(\d+)/", body or b"")]
    check("voting sessions listed", sessions, "no link to a session on /dao/")
    if sessions:
        path = f"/dao/session/{max(sessions)}/"
        answer(
            "GET",
            SITE + path,
            f"page {path}",
            lambda status, headers, body: (
                status == 200 and b"</html>" in body[-200:].lower()
            ),
        )


def as_json_schema(node):
    """Return OpenAPI 3.0 `node` as JSON schema: `nullable` becomes a null type."""
    if isinstance(node, list):
        return [as_json_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    node = {key: as_json_schema(value) for key, value in node.items()}
    # `properties` may hold a field called "nullable", which is a schema, not True
    if node.pop("nullable", None) is True:
        return {"anyOf": [node, {"type": "null"}]}
    return node


def api():
    """The keyless API answers what its published schema says."""
    body = answer(
        "GET", f"{SITE}/api/v2/schema/?format=json", "API schema", status_is(200)
    )
    try:
        from jsonschema import Draft202012Validator

        schema = as_json_schema(json.loads(body))
    except ImportError:
        print("      (no jsonschema here: answers aren't compared with the schema)")
        schema = None
    except (TypeError, ValueError):
        return

    for template, path in API.items():
        found = answer("GET", SITE + path, f"API {path}", status_is(200))
        if schema is None or found is None:
            continue
        try:
            response = schema["paths"][template]["get"]["responses"]["200"]
            declared = response["content"]["application/json"]["schema"]
            declared = {**declared, "components": schema["components"]}
            errors = list(Draft202012Validator(declared).iter_errors(json.loads(found)))
        except (KeyError, ValueError) as error:
            errors = [error]
        check(f"API {path} against the schema", not errors, str(errors[:2])[:300])

    for path in KEYED:
        answer("GET", SITE + path, f"API {path} without a key", status_is(401))
    answer("GET", f"{SITE}/api/v2/junk/{ADDRESS}/", "API junk path", status_is(404))
    answer(
        "POST",
        f"{SITE}/api/v2/token/?format=yaml",
        "API token, malformed",
        status_is(400, 404),
        headers={"Content-Type": "application/json"},
        body=b"",
    )


def refusals():
    """A signed-out reader is refused what is private, and the holes stay closed."""
    for path in PRIVATE:
        answer(
            "GET",
            SITE + path,
            f"signed out {path}",
            lambda status, headers, body: (
                status == 302
                and urlsplit(headers.get("Location", "")).path
                in ("/accounts/login/", "/subscriptions/")
            ),
        )
    answer(
        "GET",
        f"{SITE}/export/download/?report=a_b_{ADDRESS}",
        "export download, signed out",
        lambda status, headers, body: (
            status == 302
            and urlsplit(headers.get("Location", "")).path == "/accounts/login/"
        ),
    )
    # a hit would return only the key's own tier
    answer(
        "GET",
        f"{SITE}/export/download/?report=a_b_../capabilities/%3Fz=",
        "export download to another engine address",
        lambda status, headers, body: status in (302, 404) and b"permission" not in body,
    )
    answer(
        "GET",
        f"{SITE}/widgets/historic/{BUNDLE}/",
        "historic websocket, signed out",
        status_is(403),
        headers={
            "Connection": "Upgrade",
            "Upgrade": "websocket",
            "Origin": SITE,
            "Sec-WebSocket-Version": "13",
            "Sec-WebSocket-Key": "ZGVwbG95LWNoZWNrLWtleQ==",
        },
    )


def engine():
    """The engine refuses without a key, and an address that isn't an account's."""
    for path in (
        f"internal/accounts/{ADDRESS}/",
        "capabilities/",
        f"exports/{BUNDLE}/status/",
        f"historic/{BUNDLE}/events/",
        f"pnl/{BUNDLE}/state/",
    ):
        answer("GET", f"{ENGINE}/api/v2/{path}", f"engine {path}, no key", status_is(401))
    # GET only, and never with a key: an engine without the fix answers 401 here
    for path in ("historic/x/events/", "pnl/x/events/", "exports/x/status/"):
        answer("GET", f"{ENGINE}/api/v2/{path}", f"engine {path}", status_is(404))


if __name__ == "__main__":
    for part in (pages, voting, api, refusals, engine):
        print(f"\n{part.__doc__}")
        part()
    print(f"\n{len(failures)} failed" if failures else "\nAll is well")
    sys.exit(bool(failures))
