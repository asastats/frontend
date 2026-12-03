/**
 * @file "By wallet" chart on a bundle page, both address designs (#17).
 * Loaded on the reader's press, one address per request, never rendered into
 * the shared page cache. See docs/logbook.md, static/js/bywallet.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second handler. */
  var BOUND_ATTR = "data-bywallet-bound";

  var TITLE = gettext("By wallet");

  var MESSAGES = {
    403: gettext("By wallet is part of the Asastatser, Professional and Cluster subscriptions."),
    429: gettext("Too many requests; try again in a minute."),
    error: gettext("Wallet values are unavailable right now."),
  };

  var NOTE =
    gettext("Each wallet is valued on its own, so together they can differ slightly from the bundle total.");

  /**
   * Return the colour of the `index`th wallet, spread round the wheel.
   * @param {number} index - the wallet's position.
   * @returns {string} a CSS colour.
   */
  function color(index) {
    return "hsl(" + Math.round((index * 137.508) % 360) + ", 55%, 55%)";
  }

  /**
   * Return a short, still distinct, label for an address.
   * @param {string} address - a 58-character Algorand address.
   * @returns {string} the first six and last four characters.
   */
  function shortAddress(address) {
    return address.slice(0, 6) + "…" + address.slice(-4);
  }

  /**
   * Turn the wallets fetched so far into chart parts, in bundle order.
   * @param {Array} wallets - `{address, total}` per index, holes for failures.
   * @returns {Array} `[{label, value, color, id}]`.
   */
  function parts(wallets) {
    var result = [];
    // forEach skips the holes a failed wallet leaves
    wallets.forEach(function (wallet, index) {
      result.push({
        label: (window.asastatsNfdNames || {})[wallet.address] || shortAddress(wallet.address),
        value: parseFloat(wallet.total) || 0,
        color: color(index),
        id: wallet.address,
      });
    });
    return result;
  }

  /**
   * Draw the chart with the dynamic designs' donut (dynamic.js), in the charts grid.
   * @param {Element} grid - `#charts-grid`.
   * @param {Array} items - the chart parts.
   */
  function drawDynamic(grid, items) {
    var existing = grid.querySelector('[data-chart="bywallet"]');
    var element = window.asastatsDynamic.chart(TITLE, items, 1);
    if (!element) {
      if (existing) existing.remove();
      return;
    }
    element.setAttribute("data-chart", "bywallet");
    if (existing) grid.replaceChild(element, existing);
    else grid.appendChild(element);
  }

  /**
   * Return the visible wallets' sum, formatted in ALGO.
   * @param {Object} chart - a Chart.js instance.
   * @returns {string} the title text.
   */
  function classicTitle(chart) {
    var data = chart.data.datasets[0].data;
    var sum = 0;
    data.forEach(function (value, index) {
      if (chart.getDataVisibility(index)) sum += value;
    });
    return (
      sum.toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }) + " ALGO"
    );
  }

  /**
   * Draw the chart with Chart.js, as the classic design's other charts are.
   * @param {Element} target - the chart's container.
   * @param {Array} items - the chart parts.
   */
  function drawClassic(target, items) {
    var canvas = target.querySelector("canvas");
    var existing = canvas ? window.Chart.getChart(canvas) : null;
    if (existing) existing.destroy();
    target.textContent = "";
    if (!items.length) return;

    canvas = document.createElement("canvas");
    canvas.width = 500;
    canvas.height = 500;
    canvas.setAttribute("aria-label", TITLE);
    // In `.canvas`, as the other classic charts: a canvas straight in the
    // flex `.chart-container` lets Chart.js's resize keep growing it.
    var holder = document.createElement("div");
    holder.className = "canvas";
    holder.appendChild(canvas);
    target.appendChild(holder);

    var chart = new window.Chart(canvas.getContext("2d"), {
      type: "doughnut",
      data: {
        labels: items.map(function (item) {
          return item.label;
        }),
        datasets: [
          {
            data: items.map(function (item) {
              return Math.max(item.value, 0);
            }),
            backgroundColor: items.map(function (item) {
              return item.color;
            }),
          },
        ],
      },
      options: {
        responsive: true,
        animation: { duration: 300 },
        plugins: {
          title: {
            display: true,
            color: "#ababab",
            position: "bottom",
            text: "",
          },
          legend: {
            position: "left",
            labels: { color: "#ababab" },
            // Crossing a wallet out takes it off the total, as on the other charts.
            onClick: function (event, item, legend) {
              legend.chart.toggleDataVisibility(item.index);
              legend.chart.options.plugins.title.text = classicTitle(legend.chart);
              legend.chart.update();
            },
          },
        },
      },
    });
    chart.options.plugins.title.text = classicTitle(chart);
    chart.update();
  }

  /**
   * Fetch one wallet's total.
   * @param {string} url - the endpoint, ending in a slash.
   * @param {number} index - the address's position in the bundle.
   * @returns {Promise<Object>} `{status, body}`.
   */
  function fetchWallet(url, index) {
    return window
      .fetch(url + index + "/", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      })
      .then(function (response) {
        if (!response.ok) return { status: response.status, body: null };
        return response.json().then(function (body) {
          return { status: response.status, body: body };
        });
      })
      .catch(function () {
        return { status: 0, body: null };
      });
  }

  /**
   * Load every wallet of the bundle, one after another, redrawing as each lands.
   * One at a time: every request can be a full evaluation on the engine.
   * @param {Element} box - the `[data-bywallet-url]` element.
   * @returns {Promise} resolved when loading has stopped.
   */
  function load(box) {
    var url = box.getAttribute("data-bywallet-url").replace(/0\/$/, "");
    var dynamic = box.getAttribute("data-bywallet-layout") === "dynamic";
    var target = dynamic
      ? document.getElementById("charts-grid")
      : box.querySelector(".bywallet-chart");
    var note = box.querySelector(".bywallet-note");
    var button = box.querySelector(".bywallet-load");
    var wallets = [];
    var failed = 0;

    button.disabled = true;
    note.textContent = gettext("Valuing the first wallet…");

    var draw = function () {
      (dynamic ? drawDynamic : drawClassic)(target, parts(wallets));
    };

    var step = function (index, count, totalAddresses) {
      if (index >= count) {
        var text = NOTE;
        if (failed) text += " " + interpolate(ngettext("%s could not be valued.", "%s could not be valued.", failed), [failed]);
        if (totalAddresses > count) {
          text += " " + interpolate(gettext("The first %(count)s of %(total)s addresses."), { count: count, total: totalAddresses }, true);
        }
        note.textContent = text;
        button.hidden = true;
        return Promise.resolve();
      }
      return fetchWallet(url, index).then(function (result) {
        if (result.status === 403 || result.status === 429) {
          note.textContent = MESSAGES[result.status];
          if (result.status === 403) {
            var link = document.createElement("a");
            link.href = box.getAttribute("data-subscriptions-url");
            link.className = "link";
            link.textContent = " " + gettext("See subscriptions.");
            note.appendChild(link);
          }
          button.disabled = result.status === 403;
          return;
        }
        if (result.body) {
          wallets[index] = result.body;
          count = result.body.count;
          totalAddresses = result.body.total_addresses;
          draw();
        } else if (index === 0) {
          note.textContent = MESSAGES.error;
          button.disabled = false;
          return;
        } else {
          failed += 1;
        }
        note.textContent = interpolate(gettext("Valued %(done)s of %(count)s wallets…"), { done: index + 1, count: count }, true);
        return step(index + 1, count, totalAddresses);
      });
    };

    return step(0, 1, 1);
  }

  /** Bind the "By wallet" buttons, delegated from the document. */
  function init() {
    if (document.documentElement.hasAttribute(BOUND_ATTR)) return;
    document.documentElement.setAttribute(BOUND_ATTR, "true");
    document.addEventListener("click", function (event) {
      var button = event.target.closest ? event.target.closest(".bywallet-load") : null;
      if (!button || button.disabled) return;
      var box = button.closest("[data-bywallet-url]");
      if (box) load(box);
    });
  }

  init();

  window.asastatsByWallet = {
    color: color,
    shortAddress: shortAddress,
    parts: parts,
    drawDynamic: drawDynamic,
    drawClassic: drawClassic,
    classicTitle: classicTitle,
    fetchWallet: fetchWallet,
    load: load,
    init: init,
  };
})();
