"""Integration tests of one NFT collection's items, through to the engine.

The address page's light payload leaves out each collection's items; opening a
collection (``/nft-collection/<value>/``) and the My NFT groups widget
(``/widgets/nftgroups/<value>/items``) fetch them with
:func:`api.client.fetch_collection_items`. Nothing called that against the real
engine before. docs/logbook.md#websiteintegration_teststest_nft_collection_items_integrationpy-2026-12-18
"""

import json
import re
from urllib.parse import quote

from django.core.cache import cache
from django.test import TestCase
from django.utils.html import escape

from api.client import BackendError, fetch_collection_items
from api.main import fetch_and_serialize_account

#: The light address the address-page integration tests use: 2 NFT collections.
LIGHT_ADDRESS = "OGRUNXPSMO7Z7EGOGONA7BVEIN7YIJZZB372GZGJIAPB363C6KB42CEN2M"


class NftCollectionItemsIntegrationTest(TestCase):
    """Every collection the page lists can be opened, with its items."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cache.clear()
        account = fetch_and_serialize_account(LIGHT_ADDRESS, LIGHT_ADDRESS, light=True)
        cls.names = [
            collection["name"] for collection in account.get("nftcollections") or []
        ]

    def setUp(self):
        if not self.names:
            self.skipTest("the light payload lists no NFT collection")

    def test_integration_engine_returns_every_listed_collection_with_items(self):
        for name in self.names:
            with self.subTest(name=name):
                collection = fetch_collection_items(LIGHT_ADDRESS, name)
                self.assertEqual(collection["name"], name)
                self.assertTrue(collection["nfts"], "a listed collection came back empty")
                for row in collection["nfts"]:
                    self.assertIn("nft", row)

    def test_integration_engine_refuses_an_unknown_collection(self):
        with self.assertRaises(BackendError) as raised:
            fetch_collection_items(LIGHT_ADDRESS, "no such collection 0")
        self.assertEqual(raised.exception.status_code, 404)

    def test_integration_collection_page_renders_the_engine_items(self):
        name = self.names[0]
        response = self.client.get(f"/nft-collection/{LIGHT_ADDRESS}/?name={quote(name)}")

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["coll"], "the engine call failed")
        self.assertEqual(response.context["coll"]["name"], name)

    def test_integration_nft_group_of_a_whole_collection_renders_every_item(self):
        name = self.names[0]
        expected = len(fetch_collection_items(LIGHT_ADDRESS, name)["nfts"])
        group = {"name": "integration", "items": [{"c": name, "all": True}]}

        response = self.client.post(
            f"/widgets/nftgroups/{LIGHT_ADDRESS}/items",
            data=json.dumps({"group": group}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertNotIn("nft-items-unavailable", content)
        marker = f'data-nftgroups-collection="{escape(name)}"'
        self.assertEqual(len(re.findall(re.escape(marker), content)), expected)
