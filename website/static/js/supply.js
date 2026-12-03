/**
 * @file Circulating supply in an asset row, both address designs (request #13).
 * Fetched on the row's first open, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/supply.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-supply-bound";

  var MESSAGES = {
    404: gettext("unknown"),
    429: gettext("too many requests, try again in a minute"),
    error: gettext("unavailable right now"),
  };

  var AMOUNT = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });
  var SHARE = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });

  /**
   * @param {Object} body - the supply endpoint's answer.
   * @returns {string} how the figure was worked out, for the tooltip.
   */
  function explain(body) {
    if (body.method === "arc62") {
      return gettext("From the asset's ARC-62 circulating supply app.");
    }
    return interpolate(
      gettext("Total supply minus the reserve address' balance (%(reserve)s) and burned tokens (%(burned)s), as ARC-62 defines it."),
      { reserve: AMOUNT.format(Number(body.reserve)), burned: AMOUNT.format(Number(body.burned)) },
      true
    );
  }

  /**
   * @param {Object} body - the supply endpoint's answer.
   * @returns {string} the figure and its share of the total.
   */
  function text(body) {
    return (
      AMOUNT.format(Number(body.circulating)) +
      " (" +
      SHARE.format(body.circulating_share) +
      "%)"
    );
  }

  /**
   * Fill `cell` with its asset's circulating supply.
   * @param {HTMLElement} cell - `[data-supply-asset]`.
   * @returns {Promise}
   */
  function load(cell) {
    cell.setAttribute("data-supply-state", "loading");
    return fetch(
      "/api/v2/asas/" + encodeURIComponent(cell.getAttribute("data-supply-asset")) + "/supply/",
      { credentials: "same-origin", headers: { Accept: "application/json" } }
    )
      .then(function (response) {
        if (!response.ok) throw response.status;
        return response.json();
      })
      .then(function (body) {
        cell.textContent = text(body);
        cell.title = explain(body);
        cell.setAttribute("data-supply-state", "done");
      })
      .catch(function (status) {
        cell.textContent = MESSAGES[status] || MESSAGES.error;
        cell.removeAttribute("title");
        // a refusal may pass; the next open asks again
        cell.removeAttribute("data-supply-state");
      });
  }

  /**
   * On a row's open: load its supply once.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   */
  function onToggle(event) {
    var row = event.target;
    if (!row.open || !row.matches || !row.matches("details.fitem")) return;
    var cell = row.querySelector("[data-supply-asset]");
    if (!cell || cell.hasAttribute("data-supply-state")) return;
    load(cell);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("toggle", onToggle, true);
  }

  init();

  // The jest suite reads window.Supply.
  window.Supply = {
    explain: explain,
    text: text,
    load: load,
    onToggle: onToggle,
    init: init,
  };
})();
