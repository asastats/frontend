/**
 * @file Chart.js in the reader's theme. A canvas follows no CSS variables, so
 * the colours are resolved here and the charts repainted when the theme changes.
 */
(function () {
  "use strict";

  /** The payload's category colours, and the theme's (input.css `.charts`) drawn instead. */
  var CATEGORIES = {
    "#005a34": "--c-balance",
    "#00c896": "--c-staked",
    "#575757": "--c-liquidity",
    "#ababab": "--c-defi",
    "#8a3fbf": "--c-stable",
    "#c82500": "--c-nft",
  };

  /** The charts split by category; in the others #ababab is "Others". */
  var BY_CATEGORY = ["distchart", "ratiochart", "ratiochartfloor"];

  /**
   * @param {string} value - a CSS colour, `var()` included.
   * @returns {string} the colour the current theme makes of it.
   */
  function color(value) {
    var probe = document.createElement("span");
    probe.style.color = value;
    (document.querySelector(".charts") || document.body).appendChild(probe);
    var resolved = window.getComputedStyle(probe).color;
    probe.remove();
    return resolved;
  }

  /**
   * @param {string} name - the chart's name, "ratiochart" for `#id-ratiochart`.
   * @param {Object} payload - its parsed JSON, changed in place.
   * @returns {Object} the payload, its category colours in the theme's values.
   */
  function data(name, payload) {
    if (BY_CATEGORY.indexOf(name) === -1) return payload;
    var themed = function (hex) {
      return CATEGORIES[hex] ? color("var(" + CATEGORIES[hex] + ", " + hex + ")") : hex;
    };
    payload.datasets.forEach(function (dataset) {
      var colors = dataset.backgroundColor;
      dataset.backgroundColor = Array.isArray(colors) ? colors.map(themed) : themed(colors);
    });
    return payload;
  }

  /** Text, grid lines and the gaps between slices; charts that set none use them. */
  function setDefaults() {
    var card = color("var(--color-base-100)");
    window.Chart.defaults.set({
      color: color("color-mix(in oklab, var(--color-base-content) 70%, transparent)"),
      borderColor: color("var(--color-base-300)"),
      elements: { arc: { borderColor: card, hoverBorderColor: card } },
    });
  }

  /** Chart.js copies the defaults into each axis when it draws the chart. */
  function repaintAxes(chart) {
    var scales = chart.options.scales || {};
    Object.keys(scales).forEach(function (axis) {
      scales[axis].ticks.color = window.Chart.defaults.color;
      scales[axis].grid.color = window.Chart.defaults.borderColor;
      scales[axis].border.color = window.Chart.defaults.borderColor;
      if (scales[axis].title) scales[axis].title.color = window.Chart.defaults.color;
    });
  }

  /** @param {Object} payloads - as for `follow`. */
  function repaint(payloads) {
    setDefaults();
    Object.keys(window.Chart.instances).forEach(function (key) {
      var chart = window.Chart.instances[key];
      if (!chart.canvas.isConnected) return; // an earlier snapshot on the historic page
      var name = chart.canvas.id.replace(/^id-/, "");
      if (payloads[name]) {
        var fresh = data(name, JSON.parse(JSON.stringify(payloads[name])));
        chart.data.datasets.forEach(function (dataset, index) {
          dataset.backgroundColor = fresh.datasets[index].backgroundColor;
        });
      }
      repaintAxes(chart);
      chart.update(); // "none" leaves the bars in their old colours
    });
  }

  /**
   * Draw the page's charts in the theme, now and after every switch.
   * @param {Object} payloads - the page's parsed chart JSON by chart name.
   */
  function follow(payloads) {
    var again = function () {
      repaint(payloads);
    };
    setDefaults();
    new MutationObserver(again).observe(document.documentElement, { attributeFilter: ["data-theme"] });
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", again);
  }

  window.ChartTheme = { color: color, data: data, follow: follow };
})();
