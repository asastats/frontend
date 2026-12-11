"""Testing module for :py:mod:`api.main` module."""

import pytest
from rest_framework.exceptions import ValidationError

from api.data import API_EXAMPLE_ADDRESS1, API_EXAMPLE_BUNDLE1
from api.main import (
    account_entities,
    fetch_and_serialize_account,
    filtered_asaitem,
    filtered_nftcollection,
    filtered_nftitem,
    processed_account,
    processed_asaitems,
    processed_nftcollections,
    processed_nftitems,
    values_price,
)


class TestApMainFunctions:
    """Testing class for :py:mod:`api.main` functions."""

    # # account_entities
    def test_api_main_account_entities_functionality(self, mocker):
        serialized_data = mocker.MagicMock()
        mocked_extract = mocker.patch("api.main.extract_account_entities")
        returned = account_entities(serialized_data)
        assert returned == mocked_extract.return_value
        mocked_extract.assert_called_once_with(serialized_data)

    # # fetch_and_serialize_account
    def test_api_main_fetch_and_serialize_account_functionality(self, mocker):
        value, addresses = API_EXAMPLE_BUNDLE1, "FOO BAR"
        mocked_bundle = mocker.patch("api.main.bundle_from_addresses")
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        returned = fetch_and_serialize_account(value, addresses)
        assert returned == mocked_fetch.return_value
        mocked_fetch.assert_called_once_with(
            mocked_bundle.return_value, addresses, light=False, permission=0, direct=False
        )

    def test_api_main_fetch_and_serialize_account_serves_a_fresh_snapshot(self, mocker):
        """A live snapshot answers the request, and the engine is not asked."""
        snapshot = {"asaitems": [{"asset": {"id": 1}, "programs": []}]}
        mocker.patch("api.main.live.snapshot", return_value=snapshot)
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        mocked_annotate = mocker.patch("api.main.annotate_positions")

        returned = fetch_and_serialize_account(API_EXAMPLE_ADDRESS1, API_EXAMPLE_ADDRESS1, fresh=True)

        assert returned is snapshot
        mocked_fetch.assert_not_called()
        mocked_annotate.assert_called_once_with(1, [])

    def test_api_main_fetch_and_serialize_account_passes_direct_on(self, mocker):
        mocked_snapshot = mocker.patch("api.main.live.snapshot")
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        value = API_EXAMPLE_ADDRESS1

        fetch_and_serialize_account(value, value, light=True, fresh=True, direct=True)

        mocked_snapshot.assert_not_called()
        assert mocked_fetch.call_args.kwargs["direct"] is True

    def test_api_main_fetch_and_serialize_account_for_single_address(self, mocker):
        value = API_EXAMPLE_ADDRESS1
        mocked_bundle = mocker.patch("api.main.bundle_from_addresses")
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        returned = fetch_and_serialize_account(value, value)
        assert returned == mocked_fetch.return_value
        mocked_fetch.assert_called_once_with(value, value, light=False, permission=0, direct=False)
        mocked_bundle.assert_not_called()

    def test_api_main_fetch_and_serialize_account_asks_for_light_records(self, mocker):
        """The address page asks for the thinner NFT records; nothing else does.

        `light` has to reach the client rather than being decided there, because
        this app's own JSON API calls the same function and what it serves is
        the shared contract.
        """
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")

        fetch_and_serialize_account(API_EXAMPLE_ADDRESS1, API_EXAMPLE_ADDRESS1, True)

        assert mocked_fetch.call_args.kwargs["light"] is True

    def test_api_main_fetch_and_serialize_account_defaults_to_the_full_payload(
        self, mocker
    ):
        """A caller that says nothing gets the shared shape - which is what the
        JSON API and every existing caller rely on."""
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")

        fetch_and_serialize_account(API_EXAMPLE_ADDRESS1, API_EXAMPLE_ADDRESS1)

        assert mocked_fetch.call_args.kwargs["light"] is False

    def test_api_main_fetch_and_serialize_account_names_every_position(self, mocker):
        """The engine does not emit ``pid``; this layer adds it.

        It is the website's identifier for a position, and it has to be applied
        where the *page* gets its payload rather than only in
        ``AsaItemSerializer``, which runs when we serve ``/api/v2/``. Without
        it the address page renders every position anonymous, and therefore
        renders no pin control at all -- silently. See
        ``integration_tests/test_address_dynamic_integration.py``, which is what
        caught it against the live backend.
        """
        value = API_EXAMPLE_ADDRESS1
        payload = {
            "asaitems": [
                {
                    "asset": {"id": 31566704},
                    "programs": [
                        {"program": {"type": "Balance"}, "value": "1.0"},
                        {
                            "program": {"type": "Staked", "name": "CompX"},
                            "value": "2.0",
                        },
                    ],
                }
            ]
        }
        mocker.patch("api.main.fetch_serialized_account", return_value=payload)

        returned = fetch_and_serialize_account(value, value)

        programs = returned["asaitems"][0]["programs"]
        assert all(program["pid"] for program in programs)
        assert programs[0]["pid"] != programs[1]["pid"]
        # Always written, never omitted: a flag absent when false forces every
        # consumer to tell "not ambiguous" from "this build does not report it".
        assert all(program["pid_ambiguous"] is False for program in programs)

    def test_api_main_fetch_and_serialize_account_survives_a_thin_payload(self, mocker):
        """An asset with no positions, and a payload with no assets.

        Both are legitimate -- a freshly opted-in address holds nothing -- and
        neither may turn the busiest page on the site into a 500.
        """
        value = API_EXAMPLE_ADDRESS1
        payload = {"asaitems": [{"asset": {"id": 0}}, {}]}
        mocker.patch("api.main.fetch_serialized_account", return_value=payload)

        assert fetch_and_serialize_account(value, value) == payload

        mocker.patch("api.main.fetch_serialized_account", return_value={})
        assert fetch_and_serialize_account(value, value) == {}

    # # filtered_asaitem
    def test_api_main_filtered_asaitem_for_usd(self, mocker):
        asset_id = mocker.MagicMock()
        asaitems = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {
            "asaitems": asaitems,
            "total": {"pricealgo": pricealgo},
        }
        query_params = {"usd": "true"}
        asaitem = mocker.MagicMock()
        mocked_extract = mocker.patch("api.main.extract_asaitem", return_value=asaitem)
        converted = mocker.MagicMock()
        mocked_convert = mocker.patch(
            "api.main.convert_asaitems_values_to_usd", return_value=[converted]
        )
        returned = filtered_asaitem(asset_id, serialized_data, query_params)
        assert returned == converted
        mocked_extract.assert_called_once_with(asset_id, asaitems)
        mocked_convert.assert_called_once_with([asaitem], pricealgo)

    def test_api_main_filtered_asaitem_functionality(self, mocker):
        asset_id = mocker.MagicMock()
        asaitems = mocker.MagicMock()
        serialized_data = {"asaitems": asaitems}
        query_params = {"foo": "true"}
        asaitem = mocker.MagicMock()
        mocked_extract = mocker.patch("api.main.extract_asaitem", return_value=asaitem)
        mocked_convert = mocker.patch("api.main.convert_asaitems_values_to_usd")
        returned = filtered_asaitem(asset_id, serialized_data, query_params)
        assert returned == asaitem
        mocked_extract.assert_called_once_with(asset_id, asaitems)
        mocked_convert.assert_not_called()

    # # filtered_nftcollection
    def test_api_main_filtered_nftcollection_for_usd(self, mocker):
        collection = mocker.MagicMock()
        nftcollections = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {
            "nftcollections": nftcollections,
            "total": {"pricealgo": pricealgo},
        }
        query_params = {"usd": "true"}
        nftcollection = mocker.MagicMock()
        mocked_extract = mocker.patch(
            "api.main.extract_nftcollection", return_value=nftcollection
        )
        converted = mocker.MagicMock()
        mocked_convert = mocker.patch(
            "api.main.convert_nftcollections_values_to_usd", return_value=[converted]
        )
        returned = filtered_nftcollection(collection, serialized_data, query_params)
        assert returned == converted
        mocked_extract.assert_called_once_with(collection, nftcollections)
        mocked_convert.assert_called_once_with([nftcollection], pricealgo)

    def test_api_main_filtered_nftcollection_functionality(self, mocker):
        collection = mocker.MagicMock()
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {"foo": "true"}
        nftcollection = mocker.MagicMock()
        mocked_extract = mocker.patch(
            "api.main.extract_nftcollection", return_value=nftcollection
        )
        mocked_convert = mocker.patch("api.main.convert_nftcollections_values_to_usd")
        returned = filtered_nftcollection(collection, serialized_data, query_params)
        assert returned == nftcollection
        mocked_extract.assert_called_once_with(collection, nftcollections)
        mocked_convert.assert_not_called()

    # # filtered_nftitem
    def test_api_main_filtered_nftitem_for_usd(self, mocker):
        nft_id = mocker.MagicMock()
        nftcollections = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {
            "nftcollections": nftcollections,
            "total": {"pricealgo": pricealgo},
        }
        query_params = {"usd": "true"}
        nftitem = mocker.MagicMock()
        mocked_extract = mocker.patch("api.main.extract_nftitem", return_value=nftitem)
        converted = mocker.MagicMock()
        mocked_convert = mocker.patch(
            "api.main.convert_items_values_to_usd", return_value=[converted]
        )
        returned = filtered_nftitem(nft_id, serialized_data, query_params)
        assert returned == converted
        mocked_extract.assert_called_once_with(nft_id, nftcollections)
        mocked_convert.assert_called_once_with(
            [nftitem], pricealgo, process_keys=["value", "price"]
        )

    def test_api_main_filtered_nftitem_functionality(self, mocker):
        nft_id = mocker.MagicMock()
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {"foo": "true"}
        nftitem = mocker.MagicMock()
        mocked_extract = mocker.patch("api.main.extract_nftitem", return_value=nftitem)
        mocked_convert = mocker.patch("api.main.convert_items_values_to_usd")
        returned = filtered_nftitem(nft_id, serialized_data, query_params)
        assert returned == nftitem
        mocked_extract.assert_called_once_with(nft_id, nftcollections)
        mocked_convert.assert_not_called()

    # # processed_account
    def test_api_main_processed_account_for_no_query_params(self, mocker):
        serialized_data = mocker.MagicMock()
        query_params = {}
        mocked_top = mocker.patch("api.main.extract_top_account_items")
        mocked_headers = mocker.patch("api.main.extract_account_headers")
        mocked_convert = mocker.patch("api.main.convert_account_values_to_usd")
        returned = processed_account(serialized_data, query_params)
        assert returned == serialized_data
        mocked_top.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_account_for_limit_0(self, mocker):
        serialized_data = mocker.MagicMock()
        query_params = {"limit": "0", "headers": "false"}
        mocked_top = mocker.patch("api.main.extract_top_account_items")
        mocked_headers = mocker.patch("api.main.extract_account_headers")
        mocked_convert = mocker.patch("api.main.convert_account_values_to_usd")
        returned = processed_account(serialized_data, query_params)
        assert returned == mocked_top.return_value
        mocked_top.assert_called_once_with(serialized_data, 0)
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_account_functionality(self, mocker):
        serialized_data = mocker.MagicMock()
        query_params = {
            "limit": "10",
            "headers": "true",
            "usd": "true",
        }
        mocked_top = mocker.patch("api.main.extract_top_account_items")
        pricealgo = mocker.MagicMock()
        headers_serialized_data = {"foo": "bar", "total": {"pricealgo": pricealgo}}
        mocked_headers = mocker.patch(
            "api.main.extract_account_headers", return_value=headers_serialized_data
        )
        mocked_convert = mocker.patch("api.main.convert_account_values_to_usd")
        returned = processed_account(serialized_data, query_params)
        assert returned == mocked_convert.return_value
        mocked_top.assert_called_once_with(serialized_data, 10)
        mocked_headers.assert_called_once_with(mocked_top.return_value)
        mocked_convert.assert_called_once_with(headers_serialized_data, pricealgo, "USD")

    # # processed_asaitems
    def test_api_main_processed_asaitems_for_no_query_params(self, mocker):
        asaitems = mocker.MagicMock()
        serialized_data = {"asaitems": asaitems}
        query_params = {}
        mocked_provider = mocker.patch("api.main.extract_asaitems_provider")
        mocked_program = mocker.patch("api.main.extract_asaitems_program")
        mocked_type = mocker.patch("api.main.extract_asaitems_program_type")
        mocked_headers = mocker.patch("api.main.extract_asaitems_headers")
        mocked_convert = mocker.patch("api.main.convert_asaitems_values_to_usd")
        returned = processed_asaitems(serialized_data, query_params)
        assert returned == asaitems
        mocked_provider.assert_not_called()
        mocked_program.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_asaitems_for_limit_0(self, mocker):
        asaitems = mocker.MagicMock()
        serialized_data = {"asaitems": asaitems}
        query_params = {"limit": "0", "headers": "false"}
        mocked_provider = mocker.patch("api.main.extract_asaitems_provider")
        mocked_program = mocker.patch("api.main.extract_asaitems_program")
        mocked_type = mocker.patch("api.main.extract_asaitems_program_type")
        mocked_headers = mocker.patch("api.main.extract_asaitems_headers")
        mocked_convert = mocker.patch("api.main.convert_asaitems_values_to_usd")
        returned = processed_asaitems(serialized_data, query_params)
        assert returned == asaitems
        mocked_provider.assert_not_called()
        mocked_program.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_asaitems_functionality(self, mocker):
        asaitems = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {"asaitems": asaitems, "total": {"pricealgo": pricealgo}}
        query_params = {
            "provider": "provider",
            "program": "program",
            "type": "type",
            "limit": "10",
            "headers": "true",
            "usd": "true",
        }
        mocked_provider = mocker.patch("api.main.extract_asaitems_provider")
        mocked_program = mocker.patch("api.main.extract_asaitems_program")
        asaitems_type = [mocker.MagicMock() * 50]
        mocked_type = mocker.patch(
            "api.main.extract_asaitems_program_type", return_value=asaitems_type
        )
        mocked_headers = mocker.patch("api.main.extract_asaitems_headers")
        mocked_convert = mocker.patch("api.main.convert_asaitems_values_to_usd")
        returned = processed_asaitems(serialized_data, query_params)
        assert returned == mocked_convert.return_value
        mocked_provider.assert_called_once_with("provider", asaitems)
        mocked_program.assert_called_once_with("program", mocked_provider.return_value)
        mocked_type.assert_called_once_with("type", mocked_program.return_value)
        mocked_headers.assert_called_once_with(asaitems_type[:10])
        mocked_convert.assert_called_once_with(mocked_headers.return_value, pricealgo)

    # # processed_nftcollections
    def test_api_main_processed_nftcollections_for_no_query_params(self, mocker):
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {}
        mocked_market = mocker.patch("api.main.extract_nftcollections_market")
        mocked_type = mocker.patch("api.main.extract_nftcollections_sale_type")
        mocked_headers = mocker.patch("api.main.extract_nftcollections_headers")
        mocked_convert = mocker.patch("api.main.convert_nftcollections_values_to_usd")
        returned = processed_nftcollections(serialized_data, query_params)
        assert returned == nftcollections
        mocked_market.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_nftcollections_for_limit_0(self, mocker):
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {"limit": "0", "headers": "false"}
        mocked_market = mocker.patch("api.main.extract_nftcollections_market")
        mocked_type = mocker.patch("api.main.extract_nftcollections_sale_type")
        mocked_headers = mocker.patch("api.main.extract_nftcollections_headers")
        mocked_convert = mocker.patch("api.main.convert_nftcollections_values_to_usd")
        returned = processed_nftcollections(serialized_data, query_params)
        assert returned == nftcollections
        mocked_market.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_nftcollections_functionality(self, mocker):
        nftcollections = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {
            "nftcollections": nftcollections,
            "total": {"pricealgo": pricealgo},
        }
        query_params = {
            "market": "market",
            "type": "type",
            "limit": "10",
            "headers": "true",
            "usd": "true",
        }
        mocked_market = mocker.patch("api.main.extract_nftcollections_market")
        nftcollections_type = [mocker.MagicMock() * 50]
        mocked_type = mocker.patch(
            "api.main.extract_nftcollections_sale_type",
            return_value=nftcollections_type,
        )
        mocked_headers = mocker.patch("api.main.extract_nftcollections_headers")
        mocked_convert = mocker.patch("api.main.convert_nftcollections_values_to_usd")
        returned = processed_nftcollections(serialized_data, query_params)
        assert returned == mocked_convert.return_value
        mocked_market.assert_called_once_with("market", nftcollections)
        mocked_type.assert_called_once_with("type", mocked_market.return_value)
        mocked_headers.assert_called_once_with(nftcollections_type[:10])
        mocked_convert.assert_called_once_with(mocked_headers.return_value, pricealgo)

    # # processed_nftitems
    def test_api_main_processed_nftitems_for_no_query_params(self, mocker):
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {}
        mocked_nftitems = mocker.patch(
            "api.main.extract_nftitems_from_nftcollections",
            return_value=[
                {"value": "10.1"},
                {"value": "100.1"},
                {"value": "40.8"},
                {"value": "0.1"},
                {"value": "1000"},
                {"value": "5.0"},
                {"value": "250.40"},
            ],
        )
        mocked_market = mocker.patch("api.main.extract_nftitems_market")
        mocked_type = mocker.patch("api.main.extract_nftitems_sale_type")
        mocked_headers = mocker.patch("api.main.extract_nftitems_headers")
        mocked_convert = mocker.patch("api.main.convert_items_values_to_usd")
        returned = processed_nftitems(serialized_data, query_params)
        assert returned == [
            {"value": "1000"},
            {"value": "250.40"},
            {"value": "100.1"},
            {"value": "40.8"},
            {"value": "10.1"},
            {"value": "5.0"},
            {"value": "0.1"},
        ]
        mocked_nftitems.assert_called_once_with(nftcollections)
        mocked_market.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_nftitems_for_limit_0(self, mocker):
        nftcollections = mocker.MagicMock()
        serialized_data = {"nftcollections": nftcollections}
        query_params = {"limit": "0", "headers": "false"}
        mocked_nftitems = mocker.patch(
            "api.main.extract_nftitems_from_nftcollections",
            return_value=[
                {"value": "10.1"},
                {"value": "100.1"},
                {"value": "40.8"},
                {"value": "0.1"},
                {"value": "1000"},
                {"value": "5.0"},
                {"value": "250.40"},
            ],
        )
        mocked_market = mocker.patch("api.main.extract_nftitems_market")
        mocked_type = mocker.patch("api.main.extract_nftitems_sale_type")
        mocked_headers = mocker.patch("api.main.extract_nftitems_headers")
        mocked_convert = mocker.patch("api.main.convert_items_values_to_usd")
        returned = processed_nftitems(serialized_data, query_params)
        assert returned == [
            {"value": "1000"},
            {"value": "250.40"},
            {"value": "100.1"},
            {"value": "40.8"},
            {"value": "10.1"},
            {"value": "5.0"},
            {"value": "0.1"},
        ]
        mocked_nftitems.assert_called_once_with(nftcollections)
        mocked_market.assert_not_called()
        mocked_type.assert_not_called()
        mocked_headers.assert_not_called()
        mocked_convert.assert_not_called()

    def test_api_main_processed_nftitems_functionality(self, mocker):
        nftcollections = mocker.MagicMock()
        pricealgo = mocker.MagicMock()
        serialized_data = {
            "nftcollections": nftcollections,
            "total": {"pricealgo": pricealgo},
        }
        query_params = {
            "market": "market",
            "type": "type",
            "limit": "5",
            "headers": "true",
            "usd": "true",
        }
        mocked_nftitems = mocker.patch("api.main.extract_nftitems_from_nftcollections")
        mocked_market = mocker.patch("api.main.extract_nftitems_market")
        mocked_type = mocker.patch("api.main.extract_nftitems_sale_type")
        nftitems_headers = [
            {"value": "10.1"},
            {"value": "100.1"},
            {"value": "40.8"},
            {"value": "0.1"},
            {"value": "1000"},
            {"value": "5.0"},
            {"value": "250.40"},
        ]
        mocked_headers = mocker.patch(
            "api.main.extract_nftitems_headers",
            return_value=nftitems_headers,
        )
        mocked_convert = mocker.patch("api.main.convert_items_values_to_usd")
        returned = processed_nftitems(serialized_data, query_params)
        assert returned == mocked_convert.return_value
        mocked_nftitems.assert_called_once_with(nftcollections)
        mocked_market.assert_called_once_with("market", mocked_nftitems.return_value)
        mocked_type.assert_called_once_with("type", mocked_market.return_value)
        mocked_headers.assert_called_once_with(mocked_type.return_value)
        mocked_convert.assert_called_once_with(
            [
                {"value": "1000"},
                {"value": "250.40"},
                {"value": "100.1"},
                {"value": "40.8"},
                {"value": "10.1"},
            ],
            pricealgo,
            process_keys=["value", "price"],
        )


class TestApiMainClassSignal:
    """The reader's class reaching the engine through this layer.

    `fetch_and_serialize_account` is the only path the address page takes to
    the engine, so a class that stops here reaches nothing.
    """

    def test_api_main_fetch_and_serialize_account_passes_the_class_on(self, mocker):
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        value = API_EXAMPLE_ADDRESS1

        fetch_and_serialize_account(value, value, permission=258_885_438_200)

        assert mocked_fetch.call_args.kwargs["permission"] == 258_885_438_200

    def test_api_main_fetch_and_serialize_account_defaults_to_anonymous(self, mocker):
        """Every caller that has no reader - this app's own JSON API among
        them - states no class rather than a wrong one."""
        mocked_fetch = mocker.patch("api.main.fetch_serialized_account")
        value = API_EXAMPLE_ADDRESS1

        fetch_and_serialize_account(value, value)

        assert mocked_fetch.call_args.kwargs["permission"] == 0


class TestApiMainResolvedNftLinks:
    """Testing class for :func:`api.main.resolved_nft_links`."""

    def _payload(self):
        nft = {
            "id": 1,
            "listings": [{"price": "1", "link": "application=678788407"}],
            "floor": [{"price": "2", "link": "https://exa.market/asset/1"}],
            "last_purchase": {"price": "3", "link": "group=a/b+c="},
            "max_purchase": {"price": "4", "link": "transaction=TXID"},
        }
        return {"total": {}, "nftcollections": [{"name": "c", "nfts": [{"nft": nft}]}]}

    def test_api_main_resolved_nft_links_resolves_to_default_explorer(self):
        from api.main import resolved_nft_links

        nft = resolved_nft_links(self._payload())["nftcollections"][0]["nfts"][0]["nft"]
        assert nft["listings"][0]["link"] == "https://allo.info/application/678788407"
        assert nft["floor"][0]["link"] == "https://exa.market/asset/1"
        assert nft["last_purchase"]["link"] == "https://allo.info/tx/group/a%2Fb%2Bc%3D"
        assert nft["max_purchase"]["link"] == "https://allo.info/tx/TXID"

    def test_api_main_resolved_nft_links_leaves_input_untouched(self):
        from api.main import resolved_nft_links

        payload = self._payload()
        resolved_nft_links(payload)
        nft = payload["nftcollections"][0]["nfts"][0]["nft"]
        assert nft["listings"][0]["link"] == "application=678788407"
        assert nft["last_purchase"]["link"] == "group=a/b+c="

    def test_api_main_resolved_nft_links_without_collections(self):
        from api.main import resolved_nft_links

        payload = {"total": {}}
        assert resolved_nft_links(payload) is payload


class TestApiMainValuesPrice:
    """Testing class for :py:func:`api.main.values_price`."""

    DATA = {"total": {"pricealgo": "0.2"}}

    @pytest.mark.parametrize(
        "query,expected",
        [
            ({}, None),
            ({"usd": "false"}, None),
            ({"usd": "true"}, ("USD", "0.2")),
            ({"fiat": "usd"}, ("USD", "0.2")),
            ({"fiat": "EUR", "usd": "true"}, ("EUR", "0.1")),
        ],
    )
    def test_api_main_values_price(self, mocker, settings, query, expected):
        settings.FIAT_CURRENCIES = ("USD", "EUR")
        mocker.patch("api.main.latest_rates", return_value={"EUR": 0.5})
        assert values_price(query, self.DATA) == expected

    @pytest.mark.parametrize("query,rates", [({"fiat": "GBP"}, {}), ({"fiat": "EUR"}, {})])
    def test_api_main_values_price_refuses(self, mocker, settings, query, rates):
        settings.FIAT_CURRENCIES = ("USD", "EUR")
        mocker.patch("api.main.latest_rates", return_value=rates)
        with pytest.raises(ValidationError):
            values_price(query, self.DATA)

    def test_api_main_values_price_needs_no_total_without_a_fiat(self):
        assert values_price({}, {}) is None

    def test_api_main_processed_account_in_eur(self, mocker, settings):
        settings.FIAT_CURRENCIES = ("USD", "EUR")
        mocker.patch("api.main.latest_rates", return_value={"EUR": 0.5})
        convert = mocker.patch("api.main.convert_account_values_to_usd")
        processed_account(self.DATA, {"fiat": "EUR"})
        convert.assert_called_once_with(self.DATA, "0.1", "EUR")
