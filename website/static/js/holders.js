/**
 * @file Top holders of an asset (#26, #28) and a bundle from them (#20). The
 * page is the same for everyone; this asks `data-holders` and fills it. See
 * docs/logbook.md, static/js/holders.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-holders-bound";

  /** Seconds between checks while a run is going. */
  var POLL_SECONDS = 15;

  var MESSAGES = {
    signedOut: gettext("Sign in with a Professional or Cluster subscription to see the top holders."),
    tier: gettext("Top holders come with the Professional and Cluster subscriptions."),
    none: gettext("Nobody has looked up this asset's top holders this week."),
    running: gettext("Finding the top holders. It can take a few minutes; this page updates by itself."),
    quota: gettext("You have looked up as many new assets as your subscription allows today."),
    slots: gettext("All your bundle slots are taken; delete a bundle to create this one."),
    notReady: gettext("The top holders are not ready yet."),
    unknown: gettext("Top holders are for assets, not ALGO."),
    throttled: gettext("Too many requests; try again in a minute."),
    error: gettext("Top holders are unavailable right now."),
    stakersIntro:
      gettext("The accounts with the most staked in this app, as each account's page shows it. Share is of the total these accounts stake."),
  };

  /** Runs stored before the engine's `stakers` flag: escrows get no "Stakers" link. */
  var NO_STAKERS_LINK = ["pact escrow"];

  var NUMBER = Numbers.formatter({ maximumFractionDigits: 2 });

  /** {section, csrf, result}; null until the data endpoint answers. */
  var state = null;
  var timer = null;

  /**
   * @param {string} url - endpoint.
   * @param {boolean} [post] - POST instead of GET.
   * @returns {Promise<Object>} the answer's JSON; rejects with its `error` or the status.
   */
  function call(url, post) {
    var options = { credentials: "same-origin", headers: { Accept: "application/json" } };
    if (post) {
      options.method = "POST";
      options.headers["X-CSRFToken"] = state && state.csrf;
    }
    return fetch(url, options).then(function (response) {
      return response.json().then(
        function (json) {
          if (!response.ok) throw json.error || response.status;
          return json;
        },
        function () {
          throw response.status;
        }
      );
    });
  }

  /** @returns {HTMLElement|null} the element `name` marks inside the section. */
  function part(name) {
    return state.section.querySelector("[data-" + name + "]");
  }

  /** @param {string} text - the note under the heading. */
  function note(text) {
    part("holders-note").textContent = text;
  }

  /**
   * @param {number} amount - base units.
   * @param {number} decimals - the asset's decimals.
   * @returns {string} the amount in whole tokens.
   */
  function tokens(amount, decimals) {
    return NUMBER.format(amount / Math.pow(10, decimals || 0));
  }

  /**
   * @param {number} amount - base units.
   * @param {number} circulating - base units.
   * @returns {string} the share of the circulating supply.
   */
  function share(amount, circulating) {
    if (!circulating) return "";
    var percent = (amount / circulating) * 100;
    return percent > 0 && percent < 0.01 ? "<" + Numbers.format(0.01, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%" : Numbers.format(percent, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
  }

  /** @param {number} left - runs of new assets left today. */
  function showRunsLeft(left) {
    part("holders-runs-left").textContent =
      typeof left === "number" ? interpolate(ngettext("%s new asset left today", "%s new assets left today", left), [left]) : "";
  }

  /**
   * One holder row from `#holders-row`.
   * @param {Object} holder - {address, amount, wallet, liquidity, other}.
   * @param {number} rank - 1-based.
   * @param {Object} result - the run.
   * @returns {Node} the row.
   */
  function holderRow(holder, rank, result) {
    var node = document.getElementById("holders-row").content.cloneNode(true);
    var link = node.querySelector("[data-holder-address]");
    link.textContent = holder.address;
    link.setAttribute("href", "/" + holder.address);
    node.querySelector("[data-holder-rank]").textContent = String(rank);
    node.querySelector("[data-holder-amount]").textContent = tokens(holder.amount, result.decimals);
    node.querySelector("[data-holder-share]").textContent = share(holder.amount, result.circulating);
    ["wallet", "liquidity", "other"].forEach(function (key) {
      node.querySelector("[data-holder-" + key + "]").textContent = holder[key]
        ? tokens(holder[key], result.decimals)
        : "";
    });
    return node;
  }

  /**
   * @param {Object} contract - {address, kind, app, provider, lp_tokens, cut}.
   * @returns {string} what the account is.
   */
  function contractKind(contract) {
    if (contract.kind === "reserve") return gettext("the asset's reserve, not in circulation");
    if (contract.kind === "app") {
      return (contract.provider || "app") + " app " + contract.app + (contract.cut ? " " + gettext("(only part of its accounts read)") : "");
    }
    var lp = (contract.lp_tokens || []).join(", ");
    return gettext("pool") + (lp ? ", LP " + lp : "") + (contract.cut ? " " + gettext("(only part of its holders read)") : "");
  }

  /**
   * Whether a contract links to its stakers: the engine decides (`stakers`).
   * @param {Object} contract - {kind, app, provider, stakers}.
   * @returns {boolean}
   */
  function hasStakersLink(contract) {
    if (contract.kind !== "app" || !contract.app) return false;
    if (typeof contract.stakers === "boolean") return contract.stakers;
    return NO_STAKERS_LINK.indexOf(contract.provider) === -1;
  }

  /**
   * One contract line from `#holders-contract`.
   * @param {Object} contract - as `contractKind` takes, with `amount`.
   * @param {Object} result - the run.
   * @returns {Node} the line.
   */
  function contractRow(contract, result) {
    var node = document.getElementById("holders-contract").content.cloneNode(true);
    var link = node.querySelector("[data-contract-address]");
    link.textContent = contract.address;
    link.setAttribute("href", "/" + contract.address);
    node.querySelector("[data-contract-kind]").textContent = contractKind(contract);
    node.querySelector("[data-contract-amount]").textContent = contract.amount
      ? tokens(contract.amount, result.decimals)
      : "";
    if (hasStakersLink(contract)) {
      var stakers = node.querySelector("[data-contract-stakers]");
      stakers.setAttribute("href", "/holders/" + contract.app + "/");
      stakers.hidden = false;
    }
    return node;
  }

  /**
   * The heading and labels of an asset's run, or of an app's stakers.
   * @param {Object} result - a "ready" answer; `app` is set for an app's stakers.
   */
  function heading(result) {
    var label = result.unit || result.name || "";
    var app = result.app;
    if (!app) {
      part("holders-asset").textContent = (label ? label + " " : "") + "#" + result.asset_id;
      return;
    }
    part("holders-title").textContent = gettext("Top stakers");
    part("holders-asset").textContent =
      (app.provider ? app.provider + " " : "") + "app " + app.id + (label ? " · " + label : "");
    part("holders-intro").textContent = MESSAGES.stakersIntro;
    part("holders-circulating-label").textContent = gettext("Staked");
  }

  /** @param {Object} result - a "ready" answer. */
  function render(result) {
    heading(result);
    part("holders-circulating").textContent = tokens(result.circulating, result.decimals);
    part("holders-resolved").textContent = share(result.resolved, result.circulating);
    part("holders-candidates").textContent =
      NUMBER.format(result.candidates) + (result.unread ? " (" + interpolate(gettext("%s could not be read"), [result.unread]) + ")" : "");
    part("holders-updated").textContent = new Date(result.run_at * 1000).toISOString().slice(0, 10);
    part("holders-summary").hidden = false;

    var rows = part("holders-rows");
    rows.textContent = "";
    (result.holders || []).forEach(function (holder, index) {
      rows.appendChild(holderRow(holder, index + 1, result));
    });
    part("holders-table").hidden = false;

    var contracts = (result.contracts || []).slice();
    if (result.reserve) contracts.unshift({ address: result.reserve.address, kind: "reserve", amount: result.reserve.amount });
    var list = part("holders-contract-rows");
    list.textContent = "";
    contracts.forEach(function (contract) {
      list.appendChild(contractRow(contract, result));
    });
    part("holders-contracts-count").textContent = contracts.length ? "(" + contracts.length + ")" : "";
    part("holders-contracts").hidden = contracts.length === 0;

    note((result.holders || []).length ? "" : result.app ? gettext("No stakers found.") : gettext("No holders found."));
    part("holders-bundle-button").hidden = !(result.holders || []).length;
    part("holders-run-button").hidden = true;
  }

  /** @param {*} error - a rejection of `call`. */
  function fail(error) {
    var key = { tier: "tier", quota: "quota", slots: "slots", "not-ready": "notReady", unknown: "unknown", throttled: "throttled" }[error];
    note(MESSAGES[key || "error"]);
  }

  /** Ask again in `POLL_SECONDS`. */
  function poll() {
    clearTimeout(timer);
    timer = setTimeout(load, POLL_SECONDS * 1000);
  }

  /**
   * @param {Object} answer - the data endpoint's JSON.
   */
  function show(answer) {
    if (answer.signed_in === false) {
      note(MESSAGES.signedOut);
      return;
    }
    state.csrf = answer.csrf || state.csrf;
    showRunsLeft(answer.runs_left);
    if (answer.state === "ready") {
      render(answer);
    } else if (answer.state === "running" || answer.state === "queued") {
      note(MESSAGES.running);
      part("holders-run-button").hidden = true;
      poll();
    } else {
      note(answer.runs_left > 0 ? MESSAGES.none : MESSAGES.none + " " + MESSAGES.quota);
      var button = part("holders-run-button");
      button.hidden = false;
      button.disabled = !(answer.runs_left > 0);
    }
  }

  /** @returns {Promise} the data endpoint, shown. */
  function load() {
    return call(state.section.getAttribute("data-holders")).then(show, fail);
  }

  /** @returns {Promise} a run queued, then shown. */
  function run() {
    part("holders-run-button").disabled = true;
    return call(state.section.getAttribute("data-holders-run"), true).then(function (answer) {
      showRunsLeft(answer.runs_left);
      return answer.state === "ready" ? load() : show(answer);
    }, fail);
  }

  /** @returns {Promise} the reader taken to the new bundle. */
  function bundle() {
    return call(state.section.getAttribute("data-holders-bundle"), true).then(function (answer) {
      window.location.assign(answer.url);
    }, fail);
  }

  /** @param {Event} event - any click on the page. */
  function onClick(event) {
    if (!state) return;
    var target = event.target.closest ? event.target : event.target.parentElement;
    if (target && target.closest("[data-holders-run-button]")) run();
    else if (target && target.closest("[data-holders-bundle-button]")) bundle();
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    var section = document.getElementById("holders");
    if (!section) return;
    root.setAttribute(BOUND_ATTR, "");
    state = { section: section, csrf: null };
    document.addEventListener("click", onClick);
    load();
  }

  init();

  // The jest suite reads window.Holders.
  window.Holders = {
    tokens: tokens,
    share: share,
    contractKind: contractKind,
    render: render,
    show: show,
    load: load,
    run: run,
    bundle: bundle,
    onClick: onClick,
    fail: fail,
    state: function () {
      return state;
    },
    reset: function () {
      state = null;
      clearTimeout(timer);
      document.documentElement.removeAttribute(BOUND_ATTR);
    },
    init: init,
  };
})();
