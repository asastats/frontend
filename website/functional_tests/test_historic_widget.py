"""Functional tests for the historic data widget's charts, snapshot and reset.

The live server speaks no websocket, so the browser gets a stand-in: what the page
sends is read from it, and the engine's answers are put into it.
"""

import json
from pathlib import Path
from unittest import mock

from asgiref.sync import async_to_sync
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import translation
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By

import widgets.inhouse.historic as historic
from api.client import BackendError
from utils.constants.users import SUBSCRIPTION_TIER_PERMISSIONS
from widgets.inhouse.historic.charts import consolidated_view_charts_from_assets_data
from widgets.inhouse.historic.consumers import HistoricConsumer
from widgets.inhouse.historic.wire import deserialize_assets_data

from .base import COOKIE_SEED_URL, TESTING_ADDRESS, FunctionalTest

BUNDLE = "0123456789ABCDEF0123456789ABCDEF01234567"
ASASTATSER = SUBSCRIPTION_TIER_PERMISSIONS["Asastatser"]
WIRE = Path(historic.__file__).parent / "tests" / "fixtures" / "assets_data_wire.json"
DAY = 86_400
START = 1_700_000_000
TIMESTAMPS = [START + index * DAY for index in range(4)]
#: As the engine's `historic/charts.py` makes them, in ALGO.
CHARTS = {
    "bars": {
        "data": {
            "labels": ["2023-11-14", "2023-11-15", "2023-11-16", "2023-11-17"],
            "datasets": [
                {
                    "label": unit,
                    "data": values,
                    "backgroundColor": color,
                    "borderWidth": 0,
                    "hoverOffset": 0,
                    "order": 1,
                }
                for unit, values, color in (
                    ("ALGO", [40, 50, 60, 70], "#4477aa"),
                    ("ASASTATS", [10, 10, 20, 30], "#ee6677"),
                )
            ],
        },
        "xmin": 0,
        "xmax": 3,
    },
    "candles": {
        "data": {
            "datasets": [
                {
                    "data": [
                        {
                            "x": stamp * 1000,
                            **{"o": 50, "h": 70, "l": 40, "c": 60},
                            **{
                                key: stamp + offset
                                for offset, key in enumerate(("ot", "ht", "lt", "ct"))
                            },
                        }
                        for stamp in TIMESTAMPS
                    ],
                    "barThickness": "flex",
                }
            ]
        },
        "xmin": TIMESTAMPS[0] * 1000,
        "xmax": TIMESTAMPS[-1] * 1000,
    },
}
#: A websocket that opens at once, keeps what is sent and gives what it is told.
STAND_IN = """
window.WebSocket = class extends EventTarget {
  constructor(url) {
    super();
    this.url = url;
    this.readyState = 0;
    this.sent = [];
    window.__socket = this;
    setTimeout(() => {
      this.readyState = 1;
      this.dispatchEvent(new Event("open"));
    });
  }
  send(data) { this.sent.push(data); }
  close() { this.readyState = 3; }
};
Object.assign(window.WebSocket, {CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3});
"""


def _snapshot_frames(language="en", chain_text=None, **extra):
    """Return the HTML frames the consumer streams for one snapshot.

    `chain_text` is what the creators of the asset and of an NFT wrote into them.
    """
    wire = json.loads(WIRE.read_text())
    if chain_text:
        wire["asa"][0]["info"].update(name=chain_text, unit=chain_text, url=chain_text)
        wire["nft"][0]["body"][0]["asset"].update(name=chain_text, unit=chain_text)
    # the fixture's prices are zeros: USD per ALGO 0.2, ALGO per USD 5
    wire["total"].update({"totalusdc": 5.166, "priceusdc": 5.0, "pricealgo": 0.2})
    assets_data = deserialize_assets_data(wire)
    consumer = HistoricConsumer()
    frames = []

    async def send(text_data):
        frames.append(text_data)

    consumer.send = send
    context = {
        "data": assets_data,
        **consolidated_view_charts_from_assets_data(assets_data),
        "label": "ASASTATS",
        "timestamp": TIMESTAMPS[1],
        "date": "2023-11-15 22:13",
        "base_cdn_url": settings.BASE_CDN_URL,
    }
    with translation.override(language):
        async_to_sync(consumer._stream_assets)({**context, **extra}, assets_data)
    return frames


class HistoricWidgetTest(FunctionalTest):
    """The page, driven over its websocket."""

    def setUp(self):
        super().setUp()
        for name, target, options in (
            (None, "core.context_processors.fetch_capabilities", {"return_value": {}}),
            (
                None,
                "widgets.inhouse.historic.views.bundle_and_addresses_from_path",
                {"return_value": (BUNDLE, TESTING_ADDRESS)},
            ),
            ("engine", "widgets.inhouse.historic.views.engine_request", {}),
        ):
            patcher = mock.patch(target, **options)
            started = patcher.start()
            self.addCleanup(patcher.stop)
            if name:
                setattr(self, name, started)

        cookie = self.create_session_cookie(
            username="historic@example.com",
            password="top_secret",
            permission=ASASTATSER,
        )
        self.browser.get(self.server_url + COOKIE_SEED_URL)
        self.browser.add_cookie(cookie)
        self.record_javascript_errors()
        self.browser.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument", {"source": STAND_IN}
        )
        self.open_page()

    def open_page(self):
        self.browser.get(f"{self.server_url}/widgets/historic/{BUNDLE}")
        self.wait_until(
            lambda: self.browser.execute_script(
                "return !!window.__socket && window.__socket.readyState === 1;"
            )
        )

    def receive(self, frame):
        """Give the page one message from the engine."""
        self.browser.execute_script(
            "window.__socket.dispatchEvent("
            "  new MessageEvent('message', {data: arguments[0]}));",
            frame if isinstance(frame, str) else json.dumps(frame),
        )

    def sent(self):
        """Return what the page sent, oldest first."""
        return [
            json.loads(each)
            for each in self.browser.execute_script("return window.__socket.sent;")
        ]

    def wait_sent(self, source, **values):
        """Wait until the last message sent came from form `source` with `values`."""

        def arrived():
            messages = self.sent()
            return (
                messages
                and messages[-1]["headers"]["HX-Source"] == f"form#{source}"
                and values.items() <= messages[-1].items()
            )

        self.wait_until(arrived)

    def draw_charts(self):
        """Give the page what a reader whose data is ready gets on opening it."""
        self.receive({"type": "update_charts", "data": CHARTS})
        self.receive({"type": "lock_interaction", "locked": False})
        self.wait_until(
            lambda: self.browser.execute_script(
                "return !!(window.chartCandles && window.chartBars);"
            )
            and self.find_elem_by_css("#id-reset-bars .reset").is_enabled()
        )

    def press(self, css):
        """Click where the page stands: a shown snapshot scrolls it for a while."""
        self.browser.execute_script("arguments[0].click();", self.find_elem_by_css(css))

    def tab(self, panel):
        self.press(f'.historic-tabs [href="#{panel}"]')

    def panels(self):
        return [
            each.get_attribute("id")
            for each in self.browser.find_elements(By.CSS_SELECTOR, ".historic-tab-panel")
            if each.is_displayed()
        ]

    def click_chart(self, chart, index, dataset=0):
        """Click the middle of one drawn bar or candle of `chart`."""
        place = (
            f"var p = {chart}.getDatasetMeta(arguments[0]).data[arguments[1]]"
            ".getCenterPoint();"
            f"var r = {chart}.canvas.getBoundingClientRect();"
            "return [p.x - r.width / 2, p.y - r.height / 2, r.left, r.top];"
        )
        self.browser.execute_script(
            f"{chart}.update('none');"
            f"{chart}.canvas.scrollIntoView({{block: 'center', behavior: 'instant'}});"
        )
        seen = []

        def still():
            # a chart just revealed is resized, and what it draws moves
            seen.append(self.browser.execute_script(place, dataset, index))
            return len(seen) > 1 and seen[-1] == seen[-2] and seen[-1]

        x, y, _, _ = self.wait_until(still)
        canvas = self.browser.execute_script(f"return {chart}.canvas;")
        ActionChains(self.browser).move_to_element_with_offset(
            canvas, round(x), round(y)
        ).click().perform()

    def painted(self, canvas):
        """Return whether anything is drawn on `canvas`."""
        return self.browser.execute_script(
            "var c = document.getElementById(arguments[0]);"
            "return c.getContext('2d').getImageData(0, 0, c.width, c.height)"
            "  .data.some(function (v) { return v; });",
            canvas,
        )

    def test_the_page_connects_to_its_own_bundle(self):
        self.assertTrue(
            self.browser.execute_script("return window.__socket.url;").endswith(
                f"/widgets/historic/{BUNDLE}/"
            )
        )
        self.assertEqual(self.panels(), ["tbars"])
        self.assertFalse(self.find_elem_by_css("#id-reset-bars .reset").is_enabled())

    def test_the_tabs_show_one_panel_each(self):
        self.draw_charts()
        for panel in ("tcandles", "tupdate", "tsettings", "tbars"):
            self.tab(panel)
            self.assertEqual(self.panels(), [panel])
            marked = self.browser.find_elements(
                By.CSS_SELECTOR, ".historic-tabs [aria-selected=true]"
            )
            self.assertEqual(
                [each.get_attribute("href").split("#")[1] for each in marked], [panel]
            )
        self.assertEqual(self.javascript_errors(), [])

    def test_both_charts_are_drawn(self):
        self.draw_charts()
        self.wait_until(lambda: self.painted("id-bars"))
        self.assertFalse(
            self.find_elem_by_css("progress.historic-progress").is_displayed()
        )

        self.tab("tcandles")

        self.wait_until(lambda: self.painted("id-candles"))
        self.assertEqual(self.javascript_errors(), [])

    def test_reset_chart_asks_for_the_whole_range(self):
        self.draw_charts()
        self.find_elem_by_css("#id-reset-bars .reset").click()
        self.wait_sent("id-reset-bars")

        self.tab("tcandles")
        self.find_elem_by_css("#id-reset-candles .reset").click()
        self.wait_sent("id-reset-candles")

    def test_zooming_asks_for_the_shown_range(self):
        self.draw_charts()
        self.browser.execute_script("chartBars.zoomScale('x', {min: 1, max: 2});")
        self.browser.execute_script("viewChanged({chart: chartBars});")

        self.wait_sent("id-view", **{"type": "zoom", "x-min": "1", "x-max": "2"})

    def test_a_clicked_bar_shows_the_portfolio_of_that_day(self):
        self.draw_charts()

        self.click_chart("chartBars", 1)

        self.wait_sent("id-show", **{"type": "show", "x-val": "1", "label": "ALGO"})
        self.assertIn("2023-11-15", self.find_elem_by_id("id-assets").text)

        self.receive({"type": "assets_begin"})
        for frame in _snapshot_frames():
            self.receive(frame)
        self.receive({"type": "assets_end"})

        self.wait_until(
            lambda: "2023-11-15 22:13" in self.find_elem_by_id("id-assets").text
            and not self.find_elem_by_css("progress.historic-progress").is_displayed()
        )
        text = self.find_elem_by_id("id-assets").text
        for wanted in ("25.83 ALGO", "ASASTATS", "16.53 ALGO", "Algoseas Pirates"):
            self.assertIn(wanted, text)
        self.assertEqual(
            len(self.browser.find_elements(By.CSS_SELECTOR, "#id-asa-list > details")), 1
        )
        self.tab("tsettings")
        self.press(".switch input")
        self.assertIn("5.17 USD", self.find_elem_by_id("id-assets").text)
        self.assertEqual(self.javascript_errors(), [])

    def test_the_snapshot_charts_follow_the_theme(self):
        colors = (
            "var chart = Chart.getChart('id-distchart');"
            "return chart && chart.data.datasets.map((set, index) =>"
            "  [set.backgroundColor, chart.getDatasetMeta(index).data[0].options.backgroundColor]);"
        )
        theme = "document.documentElement.dataset.theme = arguments[0];"
        self.draw_charts()
        self.browser.execute_script(theme, "asastats")
        for _ in range(2):  # the second snapshot leaves the first one's charts behind
            self.receive({"type": "assets_begin"})
            for frame in _snapshot_frames():
                self.receive(frame)
            self.receive({"type": "assets_end"})
        light = self.wait_until(lambda: self.browser.execute_script(colors))
        self.assertNotIn("#005a34", [wanted for wanted, _ in light])

        self.browser.execute_script(theme, "asastats-dark")

        def dark():
            shown = self.browser.execute_script(colors)
            return shown != light and all(wanted == drawn for wanted, drawn in shown)

        self.wait_until(dark)
        self.assertEqual(self.javascript_errors(), [])

    def test_text_from_the_chain_is_shown_as_text(self):
        written = "<b hx-post=/accounts/logout/ hx-trigger=load>gift</b>"
        self.receive({"type": "assets_begin"})
        for frame in _snapshot_frames(chain_text=written):
            self.receive(frame)
        self.receive({"type": "assets_end"})

        # the asset's name, unit, URL and balance, the NFT's unit and name
        shown = "return document.getElementById('id-assets').textContent;"
        self.wait_until(
            lambda: self.browser.execute_script(shown).count(written) == 6, timeout=10
        )
        self.assertEqual(
            self.browser.find_elements(By.CSS_SELECTOR, "#id-assets b[hx-post]"), []
        )
        self.assertEqual(self.javascript_errors(), [])

    def test_a_croatian_reader_gets_croatian_dates_and_figures_in_euros(self):
        profile = get_user_model().objects.get(username="historic@example.com").profile
        profile.language = "hr"
        profile.fiat = "EUR"
        profile.save()
        rates = mock.patch("utils.fiat.latest_rates", return_value={"EUR": 0.9})
        rates.start()
        self.addCleanup(rates.stop)
        self.open_page()
        self.browser.execute_script("localStorage.setItem('hcur', 'EUR');")
        charts = json.loads(json.dumps(CHARTS))
        charts["bars"]["data"]["labels"] = ["Nov 2023", "11/15/2023", "x", "Nov 2023"]
        self.receive({"type": "update_charts", "data": {**charts, "timestamps": TIMESTAMPS}})
        self.receive({"type": "lock_interaction", "locked": False})
        self.wait_until(
            lambda: self.browser.execute_script("return !!window.chartCandles;")
        )
        labels, candles = self.browser.execute_script(
            "return [chartBars.data.labels,"
            " chartCandles.scales.x.ticks.map((tick) => tick.label)];"
        )
        self.assertEqual(labels, ["stu 2023.", "15. 11. 2023.", "x", "stu 2023."])
        self.assertIn("stu", " ".join(map(str, candles)))

        self.receive({"type": "assets_begin"})
        fiat = {"code": "EUR", "rate": 0.9}
        for frame in _snapshot_frames("hr", snapshot_fiat=fiat):
            self.receive(frame)
        self.receive({"type": "assets_end"})
        # 25.83 ALGO at 5 ALGO per USD and 0.9 EUR per USD
        self.wait_until(
            lambda: "4,65 EUR" in self.find_elem_by_id("id-assets").text
        )
        self.assertNotIn("NaN", self.browser.find_element(By.TAG_NAME, "body").text)
        self.assertEqual(self.javascript_errors(), [])

    def test_a_clicked_candle_asks_for_its_lowest_moment(self):
        self.draw_charts()
        self.tab("tcandles")

        self.click_chart("chartCandles", 2)

        lowest = CHARTS["candles"]["data"]["datasets"][0]["data"][2]["lt"]
        self.wait_sent("id-show", **{"type": "show", "x-val": str(lowest)})

    def test_data_not_processed_yet_opens_the_update_tab(self):
        self.draw_charts()

        self.receive({"type": "show_update"})

        self.wait_until(lambda: self.panels() == ["tupdate"])
        self.find_elem_by_css("#id-process .process").click()
        self.wait_sent("id-process", bundle=BUNDLE, addresses=TESTING_ADDRESS)

    def test_the_charts_are_locked_while_data_is_processed(self):
        self.draw_charts()
        self.receive({"type": "lock_interaction", "locked": True})
        self.wait_until(
            lambda: not self.find_elem_by_css("#id-reset-bars .reset").is_enabled()
        )
        self.assertIn(
            "chart-blurred", self.find_elem_by_id("id-bars").get_attribute("class")
        )

    def open_reset_dialog(self):
        self.tab("tsettings")
        button = self.find_elem_by_css("#id-reset .danger")
        self.browser.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", button
        )
        button.click()
        dialog = self.find_elem_by_id("id_modalconfirm")
        self.wait_until(dialog.is_displayed)
        return dialog

    def test_resetting_the_data_is_asked_about_first(self):
        dialog = self.open_reset_dialog()
        self.engine.assert_not_called()

        self.find_elem_by_id("id_cclose").click()

        self.wait_until(lambda: not dialog.is_displayed())
        self.engine.assert_not_called()

    def test_confirmed_the_bundles_data_is_deleted(self):
        self.open_reset_dialog()

        self.find_elem_by_id("id_confirm").click()

        self.wait_until(lambda: self.engine.called)
        self.assertEqual(
            self.engine.call_args.args[:3],
            ("historic:reset", "DELETE", f"/api/v2/historic/{BUNDLE}/"),
        )
        self.wait_until(lambda: self.panels() == ["tbars"])
        self.assertEqual(self.engine.call_count, 1)
        self.assertEqual(self.javascript_errors(), [])

    def test_a_reset_the_engine_refuses_says_so(self):
        self.engine.side_effect = BackendError("down")
        self.open_reset_dialog()

        self.find_elem_by_id("id_confirm").click()

        self.wait_until(
            lambda: "Values are unavailable." in self.find_elem_by_tag("body").text
        )
