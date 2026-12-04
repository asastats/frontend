/**
 * @file Open staking pools in an asset row and farms under its LP positions,
 * both address designs (request #25). Fetched on the row's first open, never
 * rendered into the shared page cache. See docs/logbook.md, static/js/staking.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-staking-bound";

  var MESSAGES = {
    empty: gettext("none known"),
    noFarm: gettext("none"),
    429: gettext("too many requests, try again in a minute"),
    error: gettext("unavailable right now"),
  };

  /** Signed-in readers only; it answers which LP tokens have an open farm. */
  var IDLE_URL = "/staking/idle/";
  var IDLE_TITLE = gettext("Some of this LP token is in the wallet, earning nothing, and a farm below takes it");

  var ENDED_TITLE = gettext("This farm no longer pays: no open farm of its name takes this LP token");

  /**
   * Farm names the staking index covers in full, so a missing one has ended.
   * "CompX LP staking" is out: CompX v1 shares the name and is not indexed.
   */
  var ENDED_CHECKED = ["Pact farm", "Alpha Arcade stake", "CyberSkulls LP staking"];

  /** LP token id -> promise of its options; an LP shows under both its assets. */
  var farms = {};

  /** False once the idle endpoint has refused this reader. */
  var signedIn = true;

  var KINDS = {
    farm: gettext("liquidity token farm"),
    liquid: gettext("liquid staking"),
    stake: gettext("staking"),
  };

  /**
   * @param {Object} option - one entry of the endpoint's `options`.
   * @returns {HTMLElement} a link to the provider's page, or plain text.
   */
  function link(option) {
    var safe = /^https:\/\//.test(option.url || "");
    var element = document.createElement(safe ? "a" : "span");
    element.textContent = option.name;
    element.title = interpolate(
      gettext("%(provider)s, %(kind)s, app %(app)s"),
      { provider: option.provider, kind: KINDS[option.kind] || option.kind, app: option.app_id },
      true
    );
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
   * @param {string} [empty] - the text when there are none.
   */
  function fill(cell, options, empty) {
    cell.textContent = "";
    if (!options.length) {
      cell.textContent = empty || MESSAGES.empty;
      return;
    }
    options.forEach(function (option, index) {
      if (index) cell.appendChild(document.createTextNode(", "));
      cell.appendChild(link(option));
    });
  }

  /**
   * @param {string} assetId - asset id, 0 for ALGO.
   * @returns {Promise<Array>} the asset's options; rejects with the status.
   */
  function fetchOptions(assetId) {
    return fetch("/api/v2/asas/" + encodeURIComponent(assetId) + "/staking/", {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    })
      .then(function (response) {
        if (!response.ok) throw response.status;
        return response.json();
      })
      .then(function (body) {
        return body.options || [];
      });
  }

  /**
   * Fill `cell` with its asset's open staking pools.
   * @param {HTMLElement} cell - `[data-staking-asset]`.
   * @returns {Promise}
   */
  function load(cell) {
    cell.setAttribute("data-staking-state", "loading");
    return fetchOptions(cell.getAttribute("data-staking-asset"))
      .then(function (options) {
        fill(cell, options);
        cell.setAttribute("data-staking-state", "done");
      })
      .catch(function (status) {
        cell.textContent = MESSAGES[status] || MESSAGES.error;
        // a refusal may pass; the next open asks again
        cell.removeAttribute("data-staking-state");
      });
  }

  /**
   * Fill an LP position's farms line.
   * @param {HTMLElement} cell - `[data-farms-lp]`.
   * @returns {Promise<boolean>} true when the LP token has an open farm.
   */
  function loadFarms(cell) {
    var lp = cell.getAttribute("data-farms-lp");
    var list = cell.querySelector("[data-farms-list]") || cell;
    cell.setAttribute("data-farms-state", "loading");
    if (!farms[lp]) farms[lp] = fetchOptions(lp);
    return farms[lp]
      .then(function (options) {
        fill(list, options, MESSAGES.noFarm);
        markEnded(cell, options);
        cell.setAttribute("data-farms-state", "done");
        return options.length > 0;
      })
      .catch(function (status) {
        delete farms[lp];
        list.textContent = MESSAGES[status] || MESSAGES.error;
        cell.removeAttribute("data-farms-state");
        return false;
      });
  }

  /**
   * Badge the position's staked farm lines that no open farm of `options` names.
   * @param {HTMLElement} cell - `[data-farms-lp]`; its siblings hold the lines.
   * @param {Array} options - the LP token's open farms.
   */
  function markEnded(cell, options) {
    var open = options.map(function (option) {
      return option.name;
    });
    var lines = cell.parentNode ? cell.parentNode.querySelectorAll("[data-farm-line]") : [];
    Array.prototype.forEach.call(lines, function (line) {
      var name = line.getAttribute("data-farm-line");
      if (ENDED_CHECKED.indexOf(name) < 0 || open.indexOf(name) >= 0) return;
      if (line.querySelector(".farms-ended")) return;
      var badge = document.createElement("span");
      badge.className = "farms-ended badge badge-xs badge-warning";
      // Translators: badge on a farm that no longer pays.
      badge.textContent = gettext("ended");
      badge.title = ENDED_TITLE;
      line.appendChild(document.createTextNode(" "));
      line.appendChild(badge);
    });
  }

  /**
   * Put the idle badge on `cells` whose LP token the endpoint confirms.
   * @param {Array<HTMLElement>} cells - idle `[data-farms-lp]` with an open farm.
   * @returns {Promise}
   */
  function markIdle(cells) {
    if (!cells.length || !signedIn) return Promise.resolve();
    var ids = [];
    cells.forEach(function (cell) {
      var lp = cell.getAttribute("data-farms-lp");
      if (ids.indexOf(lp) < 0) ids.push(lp);
    });
    return fetch(IDLE_URL + "?lp=" + ids.join(","), {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    })
      .then(function (response) {
        if (response.status === 403) signedIn = false;
        return response.ok ? response.json() : { farmable: [] };
      })
      .then(function (body) {
        var farmable = (body.farmable || []).map(String);
        cells.forEach(function (cell) {
          if (farmable.indexOf(cell.getAttribute("data-farms-lp")) < 0) return;
          if (cell.querySelector(".farms-idle")) return;
          var badge = document.createElement("span");
          badge.className = "farms-idle badge badge-xs badge-warning";
          // Translators: badge on an LP token left in the wallet; matches the features page.
          badge.textContent = gettext("idle");
          badge.title = IDLE_TITLE;
          cell.insertBefore(badge, cell.firstChild);
          cell.insertBefore(document.createTextNode(" "), badge.nextSibling);
        });
      })
      .catch(function () {
        // offline: the list is still there, only the badge is missing
      });
  }

  /**
   * On a row's open: load its staking options and its LP farms once.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   * @returns {Promise|undefined}
   */
  function onToggle(event) {
    var row = event.target;
    if (!row.open || !row.matches || !row.matches("details.fitem")) return;
    var cell = row.querySelector("[data-staking-asset]");
    if (cell && !cell.hasAttribute("data-staking-state")) load(cell);
    var lps = Array.prototype.filter.call(row.querySelectorAll("[data-farms-lp]"), function (lp) {
      return !lp.hasAttribute("data-farms-state");
    });
    if (!lps.length) return;
    return Promise.all(lps.map(loadFarms)).then(function (open) {
      return markIdle(
        lps.filter(function (lp, index) {
          return open[index] && lp.hasAttribute("data-farms-idle");
        })
      );
    });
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
    loadFarms: loadFarms,
    markEnded: markEnded,
    markIdle: markIdle,
    onToggle: onToggle,
    reset: function () {
      farms = {};
      signedIn = true;
    },
    init: init,
  };
})();
