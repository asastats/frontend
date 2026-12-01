"""Integration tests of the NFT market statistics page (#44), through to the engine."""

from django.test import TestCase

from api.client import BackendError, nft_market_stats


class NftMarketIntegrationTest(TestCase):
    """The engine's `internal/nft/market-stats/`, and the page over it."""

    def test_nft_market_integration_engine_answers_the_file_or_404(self):
        try:
            stats = nft_market_stats()
        except BackendError as error:
            # before the first `nftmarketstats` run
            self.assertEqual(error.status_code, 404)
        else:
            self.assertEqual(set(stats["windows"]), {"24h", "7d", "30d", "all"})

    def test_nft_market_integration_page_renders(self):
        response = self.client.get("/nft/market/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "NFT market statistics")
