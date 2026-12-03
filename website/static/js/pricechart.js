/**
 * @file Price history chart in an asset row, both address designs.
 * Fetched on the row's first open, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/pricechart.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-pricechart-bound";

  /** Ranges as the chart endpoint names them: label and bucket seconds. */
  var RANGES = {
    "7d": { label: "7D", step: 3600, buckets: 168, noun: "hours" },
    "1y": { label: "1Y", step: 86400, buckets: 365, noun: "days" },
  };
  var DEFAULT_RANGE = "7d";

  /** Under this share of buckets with a price change, the market is called thin. */
  var THIN_SHARE = 0.25;

  /** SVG user space; the element itself stretches to the row's width. */
  var WIDTH = 300;
  var HEIGHT = 80;
  var PAD = 4;

  var SVG_NS = "http://www.w3.org/2000/svg";

  var MESSAGES = {
    404: gettext("No price history for this asset yet."),
    429: gettext("Too many chart requests; try again in a minute."),
    error: gettext("Price history is unavailable right now."),
    few: gettext("Not enough price changes in this range to draw."),
  };

  var NUMBER = new Intl.NumberFormat("en-US", { maximumSignificantDigits: 6 });
  var PERCENT = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 2,
    signDisplay: "exceptZero",
  });

  /** @returns {string} "ALGO" or the reader's fiat code; the designs' shared `cur` key. */
  function currency() {
    var stored = null;
    try {
      stored = localStorage.getItem("cur");
    } catch (error) {
      stored = null;
    }
    return Fiat.isFiatSide(stored) ? Fiat.code() : "ALGO";
  }

  /**
   * The engine quotes ALGO, USD and EUR; another fiat is USD at today's rate.
   * @param {string} ccy - "ALGO" or a fiat code.
   * @param {string} assetId - the row's asset id.
   * @returns {{quote: string, unit: string, factor: number}}
   */
  function quoteFor(ccy, assetId) {
    if (ccy === "ALGO") {
      // ALGO in ALGO is a flat line at 1
      return assetId === "0"
        ? { quote: "usd", unit: "USD", factor: 1 }
        : { quote: "algo", unit: "ALGO", factor: 1 };
    }
    if (ccy === "USD" || ccy === "EUR") {
      return { quote: ccy.toLowerCase(), unit: ccy, factor: 1 };
    }
    return { quote: "usd", unit: ccy, factor: Fiat.rate() };
  }

  /**
   * Closes as (time, value) points; an empty bucket holds the previous close.
   * @param {Array.<object>} candles - the endpoint's candles, ascending.
   * @param {number} step - bucket seconds.
   * @param {number} factor - multiplier into the shown currency.
   * @returns {Array.<Array.<number>>}
   */
  function points(candles, step, factor) {
    var out = [];
    candles.forEach(function (candle, index) {
      if (index && candle.t - candles[index - 1].t > step) {
        out.push([candle.t, candles[index - 1].c * factor]);
      }
      out.push([candle.t, candle.c * factor]);
    });
    return out;
  }

  /**
   * @param {Array.<Array.<number>>} series - (time, value) points, two or more.
   * @returns {{line: string, area: string}} SVG path data in the user space.
   */
  function paths(series) {
    var t0 = series[0][0];
    var span = series[series.length - 1][0] - t0 || 1;
    var values = series.map(function (point) {
      return point[1];
    });
    var low = Math.min.apply(null, values);
    var high = Math.max.apply(null, values);
    var coords = series.map(function (point) {
      var x = ((point[0] - t0) / span) * WIDTH;
      var y =
        high === low
          ? HEIGHT / 2
          : HEIGHT - PAD - ((point[1] - low) / (high - low)) * (HEIGHT - 2 * PAD);
      return x.toFixed(1) + "," + y.toFixed(1);
    });
    var line = "M" + coords.join("L");
    return { line: line, area: line + "L" + WIDTH + "," + HEIGHT + "L0," + HEIGHT + "Z" };
  }

  /**
   * @param {string} name - SVG element name.
   * @param {object} attrs - its attributes.
   * @returns {Element}
   */
  function svg(name, attrs) {
    var node = document.createElementNS(SVG_NS, name);
    Object.keys(attrs).forEach(function (key) {
      node.setAttribute(key, attrs[key]);
    });
    return node;
  }

  /**
   * @param {string} tag - element name.
   * @param {string} className - its classes.
   * @param {string} text - its text.
   * @returns {Element}
   */
  function element(tag, className, text) {
    var node = document.createElement(tag);
    node.className = className;
    node.textContent = text || "";
    return node;
  }

  /**
   * The range buttons, the selected one pressed.
   * @param {string} selected - range key.
   * @returns {Element}
   */
  function controls(selected) {
    var group = element("span", "flex gap-1", "");
    Object.keys(RANGES).forEach(function (key) {
      var button = element(
        "button",
        "btn btn-xs btn-ghost" + (key === selected ? " btn-active" : ""),
        RANGES[key].label
      );
      button.type = "button";
      button.setAttribute("data-pricechart-range", key);
      button.setAttribute("aria-pressed", key === selected ? "true" : "false");
      group.appendChild(button);
    });
    return group;
  }

  /**
   * Replace the chart's contents: controls, a summary or message, the drawing.
   * @param {Element} box - the `.pricechart` element.
   * @param {string} range - range key.
   * @param {object|null} drawing - `{series, unit, count}`, or null with `message`.
   * @param {string} [message] - text shown instead of a drawing.
   */
  function render(box, range, drawing, message) {
    var head = element("div", "flex items-center justify-between gap-1", "");
    head.appendChild(controls(range));
    box.textContent = "";
    box.appendChild(head);
    if (!drawing) {
      head.appendChild(element("span", "text-xs text-base-content/60", message));
      return;
    }

    var series = drawing.series;
    var first = series[0][1];
    var last = series[series.length - 1][1];
    var change = first ? ((last - first) / first) * 100 : 0;
    var summary = element("span", "text-xs tabular-nums", "");
    summary.appendChild(document.createTextNode(NUMBER.format(last) + " " + drawing.unit + " "));
    summary.appendChild(
      element(
        "span",
        change > 0 ? "text-success" : change < 0 ? "text-error" : "text-base-content/60",
        PERCENT.format(change) + "%"
      )
    );
    head.appendChild(summary);

    var shape = paths(series);
    var label =
      RANGES[range].label + " price: " + NUMBER.format(first) + " to " +
      NUMBER.format(last) + " " + drawing.unit;
    var chart = svg("svg", {
      viewBox: "0 0 " + WIDTH + " " + HEIGHT,
      preserveAspectRatio: "none",
      width: "100%",
      height: HEIGHT,
      role: "img",
      "aria-label": label,
      class: "mt-3 w-full text-primary",
    });
    var title = svg("title", {});
    title.textContent = label;
    chart.appendChild(title);
    chart.appendChild(svg("path", { d: shape.area, fill: "currentColor", "fill-opacity": "0.12", stroke: "none" }));
    chart.appendChild(
      svg("path", {
        d: shape.line,
        fill: "none",
        stroke: "currentColor",
        "stroke-width": "1.5",
        "vector-effect": "non-scaling-stroke",
      })
    );
    box.appendChild(chart);

    // Missing buckets are held flat, never invented; say how few there were.
    if (drawing.count < RANGES[range].buckets * THIN_SHARE) {
      box.appendChild(
        element(
          "p",
          "text-xs text-base-content/60",
          interpolate(
            RANGES[range].noun === "hours"
              ? gettext("Thin market: the price changed in %(count)s of the last %(buckets)s hours.")
              : gettext("Thin market: the price changed in %(count)s of the last %(buckets)s days."),
            { count: drawing.count, buckets: RANGES[range].buckets },
            true
          )
        )
      );
    }
  }

  /**
   * Fetch and draw `range` in the reader's current currency.
   * @param {Element} box - the `.pricechart` element.
   * @param {string} range - range key.
   * @returns {Promise}
   */
  function load(box, range) {
    var assetId = box.getAttribute("data-asset");
    var quoted = quoteFor(currency(), assetId);
    box.setAttribute("data-range", range);
    box.setAttribute("data-ccy", quoted.unit);
    return fetch(
      "/api/v2/prices/" + encodeURIComponent(assetId) + "/chart/?range=" + range +
        "&quote=" + quoted.quote,
      { credentials: "same-origin", headers: { Accept: "application/json" } }
    )
      .then(function (response) {
        if (!response.ok) throw response.status;
        return response.json();
      })
      .then(function (body) {
        var series = points(body.candles, RANGES[range].step, quoted.factor);
        if (series.length < 2) {
          render(box, range, null, MESSAGES.few);
        } else {
          render(box, range, { series: series, unit: quoted.unit, count: body.candles.length });
        }
      })
      .catch(function (status) {
        render(box, range, null, MESSAGES[status] || MESSAGES.error);
      });
  }

  /**
   * On a row's open: draw its chart, again only if the currency changed since.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   */
  function onToggle(event) {
    var row = event.target;
    if (!row.open || !row.matches || !row.matches("details.fitem, details.witem")) return;
    var box = row.querySelector(".pricechart");
    if (!box) return;
    if (box.getAttribute("data-ccy") === quoteFor(currency(), box.getAttribute("data-asset")).unit) {
      return;
    }
    load(box, box.getAttribute("data-range") || DEFAULT_RANGE);
  }

  /** @param {Event} event - a click anywhere; acts on the range buttons. */
  function onClick(event) {
    var button = event.target.closest && event.target.closest("[data-pricechart-range]");
    if (!button) return;
    var box = button.closest(".pricechart");
    if (box) load(box, button.getAttribute("data-pricechart-range"));
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("toggle", onToggle, true);
    document.addEventListener("click", onClick);
  }

  init();

  // The jest suite reads window.PriceChart.
  window.PriceChart = {
    currency: currency,
    quoteFor: quoteFor,
    points: points,
    paths: paths,
    load: load,
    onToggle: onToggle,
    onClick: onClick,
    init: init,
  };
})();
