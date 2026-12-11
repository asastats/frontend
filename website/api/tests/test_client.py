"""Testing module for :py:mod:`api.client` module."""

import pytest
import requests

from api.client import (
    nft_market_stats,
    cancel_export,
    BackendError,
    _headers,
    _request,
    account_consensus,
    account_optins,
    asset_holders,
    asset_staking,
    asset_supply,
    asset_value,
    download_export,
    engine_request,
    delete_export_run,
    download_export_run,
    export_run,
    export_status,
    fetch_account_holdings,
    fetch_asset_matches,
    fetch_capabilities,
    fetch_collection_items,
    fetch_price,
    fetch_serialized_account,
    pnl_state,
    price_candles,
    prices_latest,
    queue_asset_holders,
    reset_export,
    start_export,
)
from api.data import (
    API_EXAMPLE_ADDRESS1,
    API_EXAMPLE_ADDRESS2,
    API_EXAMPLE_BUNDLE1,
)
from utils.helpers import bundle_from_addresses


class TestApiClientFunctions:
    """Testing class for :py:mod:`api.client` functions."""

    # # _headers
    def test_api_client_headers_functionality(self, mocker):
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_KEY = "secret-key"
        assert _headers() == {"Authorization": "Bearer secret-key"}

    # # _request
    def test_api_client_request_functionality(self, mocker):
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocked_headers = mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        mocked_requests.request.return_value.status_code = 200
        returned = _request("GET", "/path/")
        assert returned == mocked_requests.request.return_value
        mocked_requests.request.assert_called_once_with(
            "GET",
            "https://api.test/path/",
            headers=mocked_headers.return_value,
            timeout=30,
        )

    def test_api_client_request_passes_extra_kwargs(self, mocker):
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        mocked_requests.request.return_value.status_code = 200
        params = {"addresses": "foo bar"}
        _request("GET", "/path/", params=params)
        assert mocked_requests.request.call_args.kwargs["params"] == params

    def test_api_client_request_raises_backenderror_on_error_status(self, mocker):
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        mocked_requests.request.return_value.status_code = 404
        mocked_requests.request.return_value.text = "missing"
        with pytest.raises(BackendError):
            _request("GET", "/path/")

    def test_api_client_request_carries_the_backends_own_explanation(self, mocker):
        """The refusal a caller can pass on, rather than a 500.

        The engine's router endpoints depend on this: a restricted deployment
        answers 503 with a sentence explaining *why* no group can be built, and
        that sentence is the only thing a reader could act on.
        """
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        response = mocked_requests.request.return_value
        response.status_code = 503
        response.text = '{"detail": "this deployment may not build groups"}'
        response.json.return_value = {"detail": "this deployment may not build groups"}

        with pytest.raises(BackendError) as raised:
            _request("GET", "/router/quote/")

        assert raised.value.status_code == 503
        assert raised.value.detail == "this deployment may not build groups"

    def test_api_client_request_survives_an_error_body_that_is_not_json(self, mocker):
        """An error page, a proxy's plain text, a truncated response.

        The backend is not the only thing that can answer: a gateway between
        here and it returns HTML, and `resp.json()` then raises. Letting that
        propagate would replace the backend's status - which the caller can act
        on - with a ValueError from inside the client, so the status and the
        response text survive and only the structured detail is dropped.
        """
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        response = mocked_requests.request.return_value
        response.status_code = 502
        response.text = "<html><body>502 Bad Gateway</body></html>"
        response.json.side_effect = ValueError("not json")

        with pytest.raises(BackendError) as raised:
            _request("GET", "/path/")

        assert raised.value.status_code == 502
        assert raised.value.detail is None
        assert "502 Bad Gateway" in str(raised.value)

    def test_api_client_request_truncates_a_long_error_body(self, mocker):
        """A gateway's error page can be megabytes; a log line should not be.

        Pinned because the slice is the only thing standing between an
        exception message and the whole of whatever answered.
        """
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_settings.ASASTATS_API_TIMEOUT = 30
        mocker.patch("api.client._headers")
        mocked_requests = mocker.patch("api.client.requests")
        response = mocked_requests.request.return_value
        response.status_code = 500
        response.text = "x" * 5000
        response.json.side_effect = ValueError("not json")

        with pytest.raises(BackendError) as raised:
            _request("GET", "/path/")

        assert len(str(raised.value)) < 300

    @pytest.mark.parametrize(
        "path",
        [
            "/api/v2/exports/../internal/accounts/X",
            "/api/v2/exports/%2e%2e/internal/accounts/X",
            "/api/v2/exports/..\\internal",
            "/api/v2/exports/./X",
        ],
    )
    def test_api_client_request_refuses_dot_segments(self, mocker, path):
        sent = mocker.patch("api.client.requests.request")
        with pytest.raises(BackendError):
            _request("GET", path)
        sent.assert_not_called()

    def test_api_client_request_refuses_a_relative_path(self, mocker):
        """A path without a leading slash is refused before it is sent.

        The URL is built by concatenation, so ``router/quote/`` produced
        ``http://host:8001router/quote/`` - a host that does not exist and a
        request that never reached the engine. The asastats widget shipped with
        exactly that. Refused here rather than left to `requests` to reject,
        because InvalidURL names neither the caller nor the bad path.
        """
        mocked_settings = mocker.patch("api.client.settings")
        mocked_settings.ASASTATS_API_URL = "https://api.test"
        mocked_requests = mocker.patch("api.client.requests")

        with pytest.raises(BackendError) as raised:
            _request("GET", "router/quote/")

        assert "must start with '/'" in str(raised.value)
        assert not mocked_requests.request.called

    # # fetch_price
    def test_api_client_fetch_price_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"price": 0.25}
        returned = fetch_price()
        assert returned == 0.25
        mocked_request.assert_called_once_with("GET", "/api/v2/price/")

    # # prices_latest
    def test_api_client_prices_latest_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"quote": "usd", "prices": [1]}
        assert prices_latest([386192725, 0], "usd") == [1]
        mocked_request.assert_called_once_with(
            "GET",
            "/api/v2/internal/prices/latest/",
            params={"asset_ids": "386192725,0", "quote": "usd"},
        )

    # # price_candles
    def test_api_client_price_candles_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"candles": []}
        assert price_candles(386192725, {"interval": "1d"}) == {"candles": []}
        mocked_request.assert_called_once_with(
            "GET",
            "/api/v2/internal/prices/386192725/candles/",
            params={"interval": "1d"},
        )

    # # asset_supply
    def test_api_client_asset_supply_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"total": 1}
        assert asset_supply(386192725) == {"total": 1}
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/internal/assets/386192725/supply/"
        )

    # # asset_value
    def test_api_client_asset_value_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"value": 2.5}
        assert asset_value("386192725", "1000000") == {"value": 2.5}
        mocked_request.assert_called_once_with(
            "GET",
            "/api/v2/internal/assets/386192725/value/",
            params={"amount": 1000000},
        )

    # # asset_staking
    def test_api_client_asset_staking_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"options": []}
        assert asset_staking(0) == {"options": []}
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/internal/assets/0/staking/"
        )

    # # asset_holders
    def test_api_client_asset_holders_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"state": "running"}
        assert asset_holders(386192725) == {"state": "running"}
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/internal/assets/386192725/holders/"
        )

    def test_api_client_asset_holders_404_is_none(self, mocker):
        mocker.patch("api.client._request", side_effect=BackendError("x", status_code=404))
        assert asset_holders(1) == {"state": "none"}

    def test_api_client_asset_holders_other_errors_raise(self, mocker):
        mocker.patch("api.client._request", side_effect=BackendError("x", status_code=503))
        with pytest.raises(BackendError):
            asset_holders(1)

    # # queue_asset_holders
    def test_api_client_queue_asset_holders_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"state": "queued"}
        assert queue_asset_holders(386192725) == {"state": "queued"}
        mocked_request.assert_called_once_with(
            "POST", "/api/v2/internal/assets/386192725/holders/"
        )

    # # account_consensus
    def test_api_client_account_consensus_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"accounts": []}
        assert account_consensus(["A", "B"]) == {"accounts": []}
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/internal/consensus/", params={"addresses": "A,B"}
        )
        account_consensus(["A"], proposals=True)
        assert mocked_request.call_args.kwargs["params"] == {
            "addresses": "A",
            "proposals": "1",
        }

    # # account_optins
    def test_api_client_account_optins_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        mocked_request.return_value.json.return_value = {"apps": []}
        assert account_optins("A") == {"apps": []}
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/internal/accounts/A/optins"
        )

    # # fetch_serialized_account
    def test_api_client_fetch_serialized_account_without_addresses(self, mocker):
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")
        returned = fetch_serialized_account(value)
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with(
            "GET", f"/api/v2/internal/accounts/{value}/", params=None
        )

    def test_api_client_fetch_serialized_account_with_addresses(self, mocker):
        value = API_EXAMPLE_BUNDLE1
        addresses = "FOO BAR"
        mocked_request = mocker.patch("api.client._request")
        returned = fetch_serialized_account(value, addresses)
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{value}/",
            params={"addresses": addresses},
        )

    def test_api_client_fetch_serialized_account_states_the_readers_class(self, mocker):
        """**The class signal, and it is stated here rather than accepted.**

        This layer holds the deployment credential and is the only party that
        knows who the reader is, which is the trust `linked_addresses` already
        travels on. The engine sizes admission by class instead of by a
        per-minute limit that punishes a lone reader on an idle box.
        """
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value, permission=258_885_438_200)

        assert mocked_request.call_args.kwargs["params"] == {
            "permission": 258_885_438_200
        }

    def test_api_client_fetch_serialized_account_sends_class_beside_addresses(
        self, mocker
    ):
        value = API_EXAMPLE_BUNDLE1
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value, "FOO BAR", permission=100)

        assert mocked_request.call_args.kwargs["params"] == {
            "addresses": "FOO BAR",
            "permission": 100,
        }

    def test_api_client_fetch_serialized_account_omits_an_absent_class(self, mocker):
        """An anonymous reader has none, and `params=None` is the shape every
        other caller of this already produces - sending `permission=0` would
        make the engine parse a value that says nothing."""
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(API_EXAMPLE_ADDRESS1, permission=0)

        assert mocked_request.call_args.kwargs["params"] is None

    def test_api_client_fetch_serialized_account_asks_for_direct_prices(self, mocker):
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value, light=True, direct=True)

        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{value}/batched",
            params={"pricing": "direct"},
        )

    def test_api_client_fetch_serialized_account_direct_only_on_the_light_path(
        self, mocker
    ):
        """The shared endpoint is a contract; direct pricing is the website's."""
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(API_EXAMPLE_ADDRESS1, direct=True)

        assert mocked_request.call_args.kwargs["params"] is None

    def test_api_client_fetch_serialized_account_light_uses_the_batched_path(
        self, mocker
    ):
        """**The one thing that makes the address page cheaper.** A light
        request that silently hit the shared endpoint would be correct and
        useless, and nothing else in the app would notice."""
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value, light=True)

        mocked_request.assert_called_once_with(
            "GET", f"/api/v2/internal/accounts/{value}/batched", params=None
        )

    def test_api_client_fetch_serialized_account_light_keeps_the_addresses(self, mocker):
        """A bundle hash is meaningless to the engine without them."""
        value, addresses = API_EXAMPLE_BUNDLE1, "FOO BAR"
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value, addresses, light=True)

        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{value}/batched",
            params={"addresses": addresses},
        )

    def test_api_client_fetch_serialized_account_defaults_to_the_shared_endpoint(
        self, mocker
    ):
        """The mobile app and third parties read that one, and every caller that
        does not ask for light must keep reaching it."""
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")

        fetch_serialized_account(value)

        assert mocked_request.call_args[0][1].endswith(f"{value}/")

    # # fetch_collection_items
    def test_api_client_fetch_collection_items_asks_by_name(self, mocker):
        value = API_EXAMPLE_ADDRESS1
        mocked_request = mocker.patch("api.client._request")

        returned = fetch_collection_items(value, "Goannas")

        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{value}/collection",
            params={"name": "Goannas"},
        )

    def test_api_client_fetch_collection_items_carries_bundle_addresses(self, mocker):
        value, addresses = API_EXAMPLE_BUNDLE1, "FOO BAR"
        mocked_bundle = mocker.patch("api.client.bundle_from_addresses")
        mocked_request = mocker.patch("api.client._request")

        fetch_collection_items(value, "Goannas", addresses)

        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{mocked_bundle.return_value}/collection",
            params={"name": "Goannas", "addresses": addresses},
        )

    def test_api_client_fetch_collection_items_rehashes_an_old_bookmark(self, mocker):
        """**A bundle URL saved before the hash changed must still work.**

        `core.helpers.resolve_addresses` recomputes the hash over the addresses
        supplied and refuses a request whose path disagrees. The page survives
        that because `api.main.fetch_and_serialize_account` normalises first;
        this call did not, so a reader on an old bookmark got a collection that
        never filled - 44 refusals in one day on one page, once a minute.

        Asserted on the real hash rather than a mock, because the whole point is
        that the value sent is *not* the one passed in.
        """
        addresses = f"{API_EXAMPLE_ADDRESS1} {API_EXAMPLE_ADDRESS2}"
        stale = "0" * 40
        mocked_request = mocker.patch("api.client._request")

        fetch_collection_items(stale, "Goannas", addresses)

        sent = mocked_request.call_args.args[1]
        assert stale not in sent
        assert bundle_from_addresses(addresses) in sent

    def test_api_client_fetch_collection_items_leaves_one_address_alone(self, mocker):
        """A single address is not a bundle and must not be re-hashed."""
        value = API_EXAMPLE_ADDRESS1
        mocked_bundle = mocker.patch("api.client.bundle_from_addresses")
        mocked_request = mocker.patch("api.client._request")

        fetch_collection_items(value, "Goannas", value)

        mocked_bundle.assert_not_called()
        mocked_request.assert_called_once_with(
            "GET",
            f"/api/v2/internal/accounts/{value}/collection",
            params={"name": "Goannas", "addresses": value},
        )

    def test_api_client_fetch_collection_items_sends_an_empty_name(self, mocker):
        """The NFTs belonging to no collection are a collection the page renders
        like any other, and the engine distinguishes an absent `name` from an
        empty one - so this must send the parameter rather than drop it."""
        mocked_request = mocker.patch("api.client._request")

        fetch_collection_items(API_EXAMPLE_ADDRESS1, "")

        assert mocked_request.call_args.kwargs["params"] == {"name": ""}

    # # fetch_account_holdings
    def test_api_client_fetch_account_holdings_functionality(self, mocker):
        mocked_engine = mocker.patch("api.client.engine_request")
        scopes = ["account:holdings", "assets:lookup"]
        returned = fetch_account_holdings("ADDRESS", scopes)
        assert returned == mocked_engine.return_value.json.return_value
        mocked_engine.assert_called_once_with(
            "account:holdings",
            "GET",
            "/api/v2/internal/accounts/ADDRESS/holdings",
            scopes,
        )

    # # fetch_asset_matches
    def test_api_client_fetch_asset_matches_functionality(self, mocker):
        mocked_engine = mocker.patch("api.client.engine_request")
        scopes = ["account:holdings", "assets:lookup"]
        returned = fetch_asset_matches("usdc", scopes)
        assert returned == mocked_engine.return_value.json.return_value
        mocked_engine.assert_called_once_with(
            "assets:lookup",
            "GET",
            "/api/v2/internal/assets",
            scopes,
            params={"q": "usdc"},
        )

    # # fetch_capabilities
    def test_api_client_fetch_capabilities_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = fetch_capabilities()
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with("GET", "/api/v2/capabilities/")

    # # start_export
    def test_api_client_start_export_functionality(self, mocker):
        value = API_EXAMPLE_BUNDLE1
        addresses = "FOO BAR"
        mocked_request = mocker.patch("api.client._request")
        returned = start_export(value, addresses)
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with(
            "POST",
            "/api/v2/exports/",
            json={"bundle": value, "addresses": addresses, "options": {}},
        )

    def test_api_client_start_export_sends_the_reader_and_the_earlier_run(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        start_export(API_EXAMPLE_BUNDLE1, "FOO", {}, reader=5, since="run")
        sent = mocked_request.call_args.kwargs["json"]
        assert (sent["reader"], sent["since"]) == (5, "run")

    def test_api_client_start_export_sends_the_options(self, mocker):
        options = {"provider": "koinly", "use_mve": True, "non_zero": False}
        mocked_request = mocker.patch("api.client._request")
        start_export(API_EXAMPLE_BUNDLE1, "FOO BAR", options)
        mocked_request.assert_called_once_with(
            "POST",
            "/api/v2/exports/",
            json={
                "bundle": API_EXAMPLE_BUNDLE1,
                "addresses": "FOO BAR",
                "options": options,
            },
        )

    # # export_status
    def test_api_client_export_status_canonicalises_an_old_bookmark(self, mocker):
        """**The export is not stored under the hash the URL carries.**

        `ExportView` ignores the bundle it is posted and keys the export by
        `_cache_key(addresses)` - the hash recomputed from the addresses -
        while this poll looked the value up verbatim. So a pre-sort bookmark
        started an export that ran, finished, and was never found again.

        Nothing logged it, which is why it outlived the collection bug beside
        it: an empty status is exactly what "not ready yet" looks like, so the
        page waits for ever and a reader who gives up and retries buys another
        full CSV export.
        """
        mocked_canonical = mocker.patch("api.client.canonical_bundle")
        mocked_request = mocker.patch("api.client._request")

        export_status("0" * 40)

        mocked_canonical.assert_called_once_with("0" * 40)
        assert str(mocked_canonical.return_value) in mocked_request.call_args.args[1]

    def test_api_client_download_export_canonicalises_an_old_bookmark(self, mocker):
        """Same key, same reason - otherwise the archive 404s for ever."""
        mocked_canonical = mocker.patch("api.client.canonical_bundle")
        mocked_request = mocker.patch("api.client._request")

        download_export("0" * 40)

        mocked_canonical.assert_called_once_with("0" * 40)
        assert str(mocked_canonical.return_value) in mocked_request.call_args.args[1]

    def test_api_client_reset_export_canonicalises_an_old_bookmark(self, mocker):
        """Worst of the three: a delete that silently removes nothing.

        The reader asks to be rid of an archive and is told it is gone, while
        it stays exactly where it was under the canonical key.
        """
        mocked_canonical = mocker.patch("api.client.canonical_bundle")
        mocked_request = mocker.patch("api.client._request")

        reset_export("0" * 40)

        mocked_canonical.assert_called_once_with("0" * 40)
        assert str(mocked_canonical.return_value) in mocked_request.call_args.args[1]

    def test_api_client_nft_market_stats(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = nft_market_stats()
        mocked_request.assert_called_once_with("GET", "/api/v2/internal/nft/market-stats/")
        assert returned == mocked_request.return_value.json.return_value

    # # export_run, download_export_run, delete_export_run
    def test_api_client_export_run_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = export_run("KEY", "run")
        mocked_request.assert_called_once_with("GET", "/api/v2/exports/KEY/runs/run/")
        assert returned == mocked_request.return_value.json.return_value

    def test_api_client_download_export_run_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = download_export_run("KEY", "run")
        mocked_request.assert_called_once_with(
            "GET", "/api/v2/exports/KEY/runs/run/download/", stream=True
        )
        assert returned == mocked_request.return_value.content

    def test_api_client_delete_export_run_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = delete_export_run("KEY", "run")
        mocked_request.assert_called_once_with("DELETE", "/api/v2/exports/KEY/runs/run/")
        assert returned == mocked_request.return_value.json.return_value

    def test_api_client_cancel_export_posts_to_the_canonical_key(self, mocker):
        mocker.patch("api.client.canonical_bundle", return_value="KEY")
        mocked_request = mocker.patch("api.client._request")
        returned = cancel_export("0" * 40)
        mocked_request.assert_called_once_with("POST", "/api/v2/exports/KEY/cancel/")
        assert returned == mocked_request.return_value.json.return_value

    def test_api_client_export_status_functionality(self, mocker):
        bundle = API_EXAMPLE_BUNDLE1
        mocked_request = mocker.patch("api.client._request")
        returned = export_status(bundle)
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with("GET", f"/api/v2/exports/{bundle}/status/")

    # # pnl_state
    def test_api_client_pnl_state_functionality(self, mocker):
        mocked_request = mocker.patch("api.client._request")
        returned = pnl_state("PNLBUNDLE")
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with("GET", "/api/v2/pnl/PNLBUNDLE/state/")

    # # download_export
    def test_api_client_download_export_functionality(self, mocker):
        bundle = API_EXAMPLE_BUNDLE1
        mocked_request = mocker.patch("api.client._request")
        returned = download_export(bundle)
        assert returned == mocked_request.return_value.content
        mocked_request.assert_called_once_with(
            "GET", f"/api/v2/exports/{bundle}/download/", stream=True
        )

    # # reset_export
    def test_api_client_reset_export_functionality(self, mocker):
        bundle = API_EXAMPLE_BUNDLE1
        mocked_request = mocker.patch("api.client._request")
        returned = reset_export(bundle)
        assert returned == mocked_request.return_value.json.return_value
        mocked_request.assert_called_once_with("DELETE", f"/api/v2/exports/{bundle}/")


class TestApiClientEngineRequest:
    """Testing class for :py:func:`api.client.engine_request`."""

    def test_api_client_engine_request_for_undeclared_scope(self, mocker):
        mocked = mocker.patch("api.client._request")
        with pytest.raises(BackendError):
            engine_request("historic:evaluate", "POST", "/p/", ["historic:process"])
        mocked.assert_not_called()

    def test_api_client_engine_request_delegates_for_declared_scope(self, mocker):
        mocked = mocker.patch("api.client._request")
        returned = engine_request(
            "historic:evaluate", "POST", "/p/", ["historic:evaluate"], json={"a": 1}
        )
        assert returned == mocked.return_value
        mocked.assert_called_once_with("POST", "/p/", json={"a": 1})


class TestApiClientTransportFailures:
    """Testing class for a backend that cannot be reached at all.

    **The gap this closes.** Everything else in `client.py` raises
    `BackendError` and every caller catches it - but a transport failure came
    out of `requests` as its own exception and went past all of them. Opening an
    NFT collection while the engine was restarting answered a **500** rather
    than the "could not be loaded" the template already carries.
    """

    @pytest.mark.parametrize(
        "failure",
        [
            requests.ConnectionError("connection refused"),
            requests.Timeout("read timed out"),
            requests.TooManyRedirects("too many redirects"),
        ],
    )
    def test_api_client_a_transport_failure_is_a_backend_error(self, mocker, failure):
        """Every `requests` failure, not just the one that was reported: they
        share a base class precisely because a caller should not have to
        enumerate them."""
        mocker.patch("api.client.requests.request", side_effect=failure)

        with pytest.raises(BackendError):
            _request("GET", "/api/v2/anything/")

    def test_api_client_a_transport_failure_carries_no_status(self, mocker):
        """There was no response to have one, and a caller branching on
        `status_code` must not read a zero as an HTTP zero."""
        mocker.patch(
            "api.client.requests.request",
            side_effect=requests.ConnectionError("refused"),
        )

        with pytest.raises(BackendError) as caught:
            _request("GET", "/api/v2/anything/")

        assert caught.value.status_code is None

    def test_api_client_a_transport_failure_says_what_happened(self, mocker):
        mocker.patch(
            "api.client.requests.request",
            side_effect=requests.ConnectionError("connection refused"),
        )

        with pytest.raises(BackendError) as caught:
            _request("GET", "/api/v2/anything/")

        assert "could not reach the backend" in str(caught.value)

    def test_api_client_the_original_is_kept_as_the_cause(self, mocker):
        """`raise ... from error`, so a traceback still names the socket failure
        rather than stopping at our own wrapper."""
        original = requests.ConnectionError("refused")
        mocker.patch("api.client.requests.request", side_effect=original)

        with pytest.raises(BackendError) as caught:
            _request("GET", "/api/v2/anything/")

        assert caught.value.__cause__ is original
