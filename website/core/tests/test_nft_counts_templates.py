"""The NFT section's counts line in both designs (#29)."""

import pytest
from django.template.loader import render_to_string

COLLECTIONS = [
    {"name": "Al Goanna", "amount": 3, "nfts": [], "value": 0},
    {"name": "NFD 5 letters", "amount": 2, "nfts": [], "value": 0},
]


@pytest.mark.parametrize("template", ["snippets/nfts.html", "snippets/dynamic/nfts.html"])
def test_nft_section_shows_the_counts(template):
    rendered = render_to_string(
        template,
        {
            "nftcollections": COLLECTIONS,
            "ADDRESS_INITIAL_COLLECTIONS": 0,
            "url_value": "A" * 58,
        },
    )
    assert "data-nft-counts>3 NFTs in 1 collection · 2 NFDs<" in rendered
