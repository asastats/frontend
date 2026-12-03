/**
 * @file Consensus participation in the ALGO row, both address designs (request #32).
 * Fetched on the row's first open, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/consensus.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-consensus-bound";

  /** Seconds per round, for the key's days left; an estimate, hence "~". */
  var ROUND_SECONDS = 2.8;

  var MESSAGES = {
    offline: gettext("not participating"),
    404: gettext("unavailable for this page"),
    429: gettext("too many requests, try again in a minute"),
    error: gettext("unavailable right now"),
  };

  function number(value) {
    return Numbers.format(Number(value));
  }

  function share(percent) {
    return percent < 0.01 ? "<" + Numbers.format(0.01, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%" : Numbers.format(percent, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
  }

  /**
   * @param {Object} account - one online entry of the endpoint's `accounts`.
   * @returns {string} what the key's range says now.
   */
  function key(account) {
    if (!account.last_valid) return gettext("no participation key");
    if (account.round && account.last_valid <= account.round) return gettext("key expired");
    var days = Math.floor(((account.last_valid - (account.round || 0)) * ROUND_SECONDS) / 86400);
    return interpolate(
      ngettext("key valid ~%(days)s day (to round %(round)s)", "key valid ~%(days)s days (to round %(round)s)", days),
      { days: days, round: number(account.last_valid) },
      true
    );
  }

  /**
   * @param {Object} account - one online entry.
   * @param {boolean} signedIn - the endpoint's `signed_in`.
   * @returns {string} the blocks proposed part.
   */
  function proposed(account, signedIn) {
    if (!signedIn) return gettext("sign in to see blocks proposed");
    var counted = account.proposals;
    if (!counted) return gettext("blocks proposed unavailable");
    var count = counted.capped ? number(counted.count) + "+" : number(counted.count);
    return interpolate(
      ngettext("%(count)s blocks proposed in %(days)s day", "%(count)s blocks proposed in %(days)s days", counted.days),
      { count: count, days: counted.days },
      true
    );
  }

  /**
   * @param {Object} account - one online entry.
   * @param {boolean} signedIn - the endpoint's `signed_in`.
   * @returns {string} one line for the account.
   */
  function describe(account, signedIn) {
    var parts = [account.eligible ? gettext("online, earns rewards") : gettext("online, not eligible for rewards")];
    parts.push(key(account));
    if (account.stake_share) parts.push(interpolate(gettext("%s of online stake"), [share(account.stake_share)]));
    if (account.last_proposed) parts.push(interpolate(gettext("last proposed round %s"), [number(account.last_proposed)]));
    parts.push(proposed(account, signedIn));
    return parts.join(", ");
  }

  /**
   * Replace `cell`'s content with a line per online account.
   * @param {HTMLElement} cell - `[data-consensus-url]`.
   * @param {Object} body - the endpoint's answer.
   */
  function fill(cell, body) {
    var accounts = body.accounts || [];
    var online = accounts.filter(function (account) {
      return account.online;
    });
    cell.textContent = "";
    if (!online.length) {
      cell.textContent = MESSAGES.offline;
      return;
    }
    online.forEach(function (account) {
      var line = document.createElement("div");
      var text = describe(account, body.signed_in === true);
      if (accounts.length > 1) {
        var address = account.address || "";
        text = address.slice(0, 5) + "…" + address.slice(-5) + ": " + text;
      }
      line.textContent = text;
      cell.appendChild(line);
    });
  }

  /**
   * Fill `cell` from its endpoint.
   * @param {HTMLElement} cell - `[data-consensus-url]`.
   * @returns {Promise}
   */
  function load(cell) {
    cell.setAttribute("data-consensus-state", "loading");
    return fetch(cell.getAttribute("data-consensus-url"), {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    })
      .then(function (response) {
        if (!response.ok) throw response.status;
        return response.json();
      })
      .then(function (body) {
        fill(cell, body);
        cell.setAttribute("data-consensus-state", "done");
      })
      .catch(function (status) {
        cell.textContent = MESSAGES[status] || MESSAGES.error;
        // a refusal may pass; the next open asks again
        cell.removeAttribute("data-consensus-state");
      });
  }

  /**
   * On a row's open: load its consensus line once.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   */
  function onToggle(event) {
    var row = event.target;
    if (!row.open || !row.matches || !row.matches("details.fitem")) return;
    var cell = row.querySelector("[data-consensus-url]");
    if (!cell || cell.hasAttribute("data-consensus-state")) return;
    load(cell);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("toggle", onToggle, true);
  }

  init();

  // The jest suite reads window.Consensus.
  window.Consensus = {
    describe: describe,
    fill: fill,
    load: load,
    onToggle: onToggle,
    init: init,
  };
})();
