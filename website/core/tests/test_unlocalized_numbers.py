"""Numbers that scripts read stay in English notation in every language.

Rendered under German, where Django writes 1.5 as "1,5". See docs/logbook.md
(website/languages).
"""

import re

import pytest
from django.template.loader import render_to_string
from django.utils import translation

from core.tests.test_address_templates import (  # noqa: F401
    _build_context,
    sample_payload,
)
from utils.charts import _ratio_chart_data
from utils.tests.test_charts import Total

#: Attributes that hold text a reader sees, where "1,5" is right in German.
VISIBLE = {"data-tip", "data-farm-line", "data-noun", "data-collection-name"}
ATTRIBUTE = re.compile(r'\s((?:data-[\w-]+)|style|value)="([^"]*)"')
LOCALIZED = re.compile(r"\d,\d")
JSON_SCRIPT = re.compile(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', re.S)


def _localized_attributes(html):
    return sorted(
        {
            (name, value[:80])
            for name, value in ATTRIBUTE.findall(html)
            if name not in VISIBLE and LOCALIZED.search(value)
        }
    )


@pytest.fixture(scope="module", params=["address.html", "address_dynamic.html"])
def german_page(request, sample_payload):  # noqa: F811
    context = _build_context(sample_payload)
    if request.param == "address_dynamic.html":
        context["layout"] = "dynamic"
        context["compact"] = False
    with translation.override("de"):
        return render_to_string(request.param, context)


class TestUnlocalizedNumbers:
    """Machine-read numbers under ``de``."""

    def test_unlocalized_numbers_german_is_really_active(self, german_page):
        assert re.search(r">[^<]*\d+,\d\d[^<]*<", german_page), "no German figures"

    def test_unlocalized_numbers_attributes_use_a_point(self, german_page):
        assert _localized_attributes(german_page) == []

    def test_unlocalized_numbers_json_scripts_use_a_point(self, german_page):
        for body in JSON_SCRIPT.findall(german_page):
            assert not re.search(r"\d,\d", body), body[:200]

    def test_unlocalized_numbers_chart_data_uses_a_point(self):
        total = Total(1, 1, 500, 2300, 1, 1, 1, 1)
        with translation.override("de"):
            returned = _ratio_chart_data(total, (100, 200, 500, 1000, 2000))
        assert returned["data"][0] == "4.34782609"
