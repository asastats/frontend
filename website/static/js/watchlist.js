/**
 * @file The reader's watchlist (#21, #22): the profile page and the address
 * pages. The section is served hidden to everyone; it shows only when the
 * endpoint answers, which it does for signed-in readers. See docs/logbook.md,
 * static/js/watchlist.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-watchlist-bound";

  var MESSAGES = {
    empty: gettext("Nothing watched yet. Add an asset by its name, unit or asset ID."),
    limit: gettext("Your watchlist is full; remove an asset to add another."),
    unknown: gettext("No such asset."),
    429: gettext("Too many requests; try again in a minute."),
    error: gettext("The watchlist is unavailable right now."),
    noprice: gettext("no price"),
  };

  var NUMBER = Numbers.formatter({ maximumSignificantDigits: 6 });
  var PERCENT = Numbers.formatter({
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
    signDisplay: "exceptZero",
  });

  /** Search delay after the last key, milliseconds. */
  var SEARCH_DELAY = 300;

  /** {section, csrf, size, assets, unit}; null until the endpoint answers. */
  var state = null;
  var timer = null;
  /** The last search's number; an older one's answer is dropped. */
  var searches = 0;

  /** @returns {{quote: string, unit: string, factor: number}} the reader's currency. */
  function quoted() {
    var chart = window.PriceChart;
    return chart ? chart.quoteFor(chart.currency(), "1") : { quote: "algo", unit: "ALGO", factor: 1 };
  }

  /**
   * @param {string} url - endpoint.
   * @param {Object} [body] - JSON to POST; GET without it.
   * @returns {Promise<Object>} the answer's JSON; rejects with the status.
   */
  function call(url, body) {
    var options = { credentials: "same-origin", headers: { Accept: "application/json" } };
    if (body) {
      options.method = "POST";
      options.headers["Content-Type"] = "application/json";
      options.headers["X-CSRFToken"] = state.csrf;
      options.body = JSON.stringify(body);
    }
    return fetch(url, options).then(function (response) {
      return response.json().then(
        function (json) {
          if (!response.ok) throw json.error === "limit" || json.error === "unknown" ? json.error : response.status;
          return json;
        },
        function () {
          throw response.status;
        }
      );
    });
  }

  /** @param {string} text - shown under the heading; empty clears it. */
  function note(text) {
    state.section.querySelector("[data-watchlist-note]").textContent = text;
  }

  /** @returns {HTMLElement|null} the page's alerts button, when this page has alerts. */
  function alertsButton() {
    return document.querySelector("#id-alerts .id-alerts-open[hx-get]");
  }

  /**
   * One row from `#watchlist-row`.
   * @param {Object} asset - {id, unit, name, price, change}.
   * @param {Object} currency - from `quoted()`.
   * @returns {Node} the row.
   */
  function row(asset, currency) {
    var node = document.getElementById("watchlist-row").content.cloneNode(true);
    var details = node.querySelector("details");
    details.setAttribute("data-watch-id", String(asset.id));
    node.querySelector("[data-watch-unit]").textContent = asset.unit || "#" + asset.id;
    node.querySelector("[data-watch-name]").textContent = (asset.name ? asset.name + " " : "") + "#" + asset.id;
    node.querySelector("[data-watch-price]").textContent =
      asset.price == null ? MESSAGES.noprice : NUMBER.format(asset.price * currency.factor) + " " + currency.unit;
    var change = node.querySelector("[data-watch-change]");
    if (asset.change != null) {
      change.textContent = PERCENT.format(asset.change) + "%";
      if (asset.change) change.classList.add(asset.change > 0 ? "text-success" : "text-error");
      change.title = gettext("Change over 24 hours");
    }
    var chart = node.querySelector("[data-watch-chart]");
    if (asset.price == null) chart.remove();
    else chart.setAttribute("data-asset", String(asset.id));
    if (alertsButton()) node.querySelector("[data-watch-alert]").hidden = false;
    return node;
  }

  /** Draw `state.assets` and the count. */
  function render() {
    var rows = state.section.querySelector("[data-watchlist-rows]");
    var currency = quoted();
    rows.textContent = "";
    state.assets.forEach(function (asset) {
      rows.appendChild(row(asset, currency));
    });
    state.section.querySelector("[data-watchlist-count]").textContent =
      interpolate(gettext("(%(count)s of %(size)s)"), { count: state.assets.length, size: state.size }, true);
    note(state.assets.length ? "" : MESSAGES.empty);
  }

  /**
   * Fetch the priced list in the reader's currency and draw it.
   * @param {HTMLElement} section - `#watchlist`.
   * @returns {Promise}
   */
  function load(section) {
    var currency = quoted();
    return call(section.getAttribute("data-watchlist") + "?quote=" + currency.quote)
      .then(function (body) {
        if (!body.signed_in) return;
        state = { section: section, csrf: body.csrf, size: body.size, assets: body.assets, unit: currency.unit };
        section.hidden = false;
        render();
      })
      .catch(function (status) {
        // on an address page a failure leaves the section hidden
        if (!section.hasAttribute("data-watchlist-page")) return;
        section.hidden = false;
        section.querySelector("[data-watchlist-note]").textContent = MESSAGES[status] || MESSAGES.error;
      });
  }

  /**
   * Add or remove, then reload the prices.
   * @param {string} url - add or remove endpoint.
   * @param {string} assetId - the asset.
   * @returns {Promise}
   */
  function change(url, assetId) {
    return call(url, { asset_id: Number(assetId) })
      .then(function () {
        return load(state.section);
      })
      .catch(function (status) {
        note(MESSAGES[status] || MESSAGES.error);
      });
  }

  /**
   * Fill the matches list for the query box's text.
   * @returns {Promise|undefined}
   */
  function search() {
    var input = state.section.querySelector("[data-watchlist-query]");
    var list = state.section.querySelector("[data-watchlist-matches]");
    var query = input.value.trim();
    var asked = ++searches;
    list.textContent = "";
    list.hidden = true;
    if (!query) return;
    return call(state.section.getAttribute("data-watchlist-search") + "?q=" + encodeURIComponent(query))
      .then(function (body) {
        if (asked !== searches) return;
        var template = document.getElementById("watchlist-match");
        body.assets.forEach(function (asset) {
          var node = template.content.cloneNode(true);
          node.querySelector("[data-watch-add]").setAttribute("data-watch-id", String(asset.id));
          node.querySelector("[data-watch-unit]").textContent = asset.unit || "#" + asset.id;
          node.querySelector("[data-watch-name]").textContent = (asset.name ? asset.name + " " : "") + "#" + asset.id;
          list.appendChild(node);
        });
        list.hidden = !body.assets.length;
        if (!body.assets.length) note(MESSAGES.unknown);
      })
      .catch(function (status) {
        if (asked === searches) note(MESSAGES[status] || MESSAGES.error);
      });
  }

  /**
   * Open the page's alerts modal with a price rule for `assetId`.
   * @param {string} assetId - the asset.
   * @param {string} unit - its unit, kept with the rule.
   */
  function openAlert(assetId, unit) {
    var button = alertsButton();
    if (!button || !window.htmx) return;
    var url = button.getAttribute("hx-get") + "?asset_id=" + encodeURIComponent(assetId) + "&asset_unit=" + encodeURIComponent(unit);
    window.htmx.ajax("GET", url, { target: "#id-alerts-modal-slot", swap: "innerHTML" });
  }

  /** @param {Event} event - a click anywhere in the document. */
  function onClick(event) {
    if (!state) return;
    var target = event.target.closest ? event.target : event.target.parentElement;
    var add = target && target.closest("[data-watch-add]");
    if (add) {
      clearTimeout(timer);
      searches += 1;
      state.section.querySelector("[data-watchlist-query]").value = "";
      state.section.querySelector("[data-watchlist-matches]").hidden = true;
      change(state.section.getAttribute("data-watchlist"), add.getAttribute("data-watch-id"));
      return;
    }
    var item = target && target.closest("details.witem");
    if (item && target.closest("[data-watch-remove]")) {
      change(state.section.getAttribute("data-watchlist-remove"), item.getAttribute("data-watch-id"));
      return;
    }
    if (item && target.closest("[data-watch-alert]")) {
      openAlert(item.getAttribute("data-watch-id"), item.querySelector("[data-watch-unit]").textContent);
      return;
    }
    // the page's currency switch has no event of its own; reprice after it
    setTimeout(function () {
      if (quoted().unit !== state.unit) load(state.section);
    }, 0);
  }

  /** @param {Event} event - typing in the query box. */
  function onInput(event) {
    if (!state || !event.target.matches || !event.target.matches("[data-watchlist-query]")) return;
    clearTimeout(timer);
    timer = setTimeout(search, SEARCH_DELAY);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("click", onClick);
    document.addEventListener("input", onInput);
    var section = document.getElementById("watchlist");
    if (section) load(section);
  }

  init();

  // The jest suite reads window.Watchlist.
  window.Watchlist = {
    quoted: quoted,
    load: load,
    search: search,
    change: change,
    openAlert: openAlert,
    onClick: onClick,
    onInput: onInput,
    state: function () {
      return state;
    },
    reset: function () {
      state = null;
    },
    init: init,
  };
})();
