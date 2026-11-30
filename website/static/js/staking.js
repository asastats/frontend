/**
 * @file Open staking pools in an asset row, both address designs (request #25).
 * Fetched on the row's first open, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/staking.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-staking-bound";

  var MESSAGES = {
    empty: "none known",
    429: "too many requests, try again in a minute",
    error: "unavailable right now",
  };

  var KINDS = {
    farm: "liquidity token farm",
    liquid: "liquid staking",
    stake: "staking",
  };

  /**
   * @param {Object} option - one entry of the endpoint's `options`.
   * @returns {HTMLElement} a link to the provider's page, or plain text.
   */
  function link(option) {
    var safe = /^https:\/\//.test(option.url || "");
    var element = document.createElement(safe ? "a" : "span");
    element.textContent = option.name;
    element.title = option.provider + ", " + (KINDS[option.kind] || option.kind) + ", app " + option.app_id;
    if (safe) {
      element.href = option.url;
      element.target = "_blank";
      element.rel = "noopener";
      element.className = "link link-hover";
    }
    return element;
  }

  /**
   * Replace `cell`'s content with `options`' links, comma separated.
   * @param {HTMLElement} cell - `[data-staking-asset]`.
   * @param {Array} options - the endpoint's `options`.
   */
  function fill(cell, options) {
    cell.textContent = "";
    if (!options.length) {
      cell.textContent = MESSAGES.empty;
      return;
    }
    options.forEach(function (option, index) {
      if (index) cell.appendChild(document.createTextNode(", "));
      cell.appendChild(link(option));
    });
  }

  /**
   * Fill `cell` with its asset's open staking pools.
   * @param {HTMLElement} cell - `[data-staking-asset]`.
   * @returns {Promise}
   */
  function load(cell) {
    cell.setAttribute("data-staking-state", "loading");
    return fetch(
      "/api/v2/asas/" + encodeURIComponent(cell.getAttribute("data-staking-asset")) + "/staking/",
      { credentials: "same-origin", headers: { Accept: "application/json" } }
    )
      .then(function (response) {
        if (!response.ok) throw response.status;
        return response.json();
      })
      .then(function (body) {
        fill(cell, body.options || []);
        cell.setAttribute("data-staking-state", "done");
      })
      .catch(function (status) {
        cell.textContent = MESSAGES[status] || MESSAGES.error;
        // a refusal may pass; the next open asks again
        cell.removeAttribute("data-staking-state");
      });
  }

  /**
   * On a row's open: load its staking options once.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   */
  function onToggle(event) {
    var row = event.target;
    if (!row.open || !row.matches || !row.matches("details.fitem")) return;
    var cell = row.querySelector("[data-staking-asset]");
    if (!cell || cell.hasAttribute("data-staking-state")) return;
    load(cell);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("toggle", onToggle, true);
  }

  init();

  // The jest suite reads window.Staking.
  window.Staking = {
    link: link,
    fill: fill,
    load: load,
    onToggle: onToggle,
    init: init,
  };
})();
