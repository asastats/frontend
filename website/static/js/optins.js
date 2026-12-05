/**
 * @file The "Applications" section of both address designs (requests #27, #15).
 * Loaded on first open, one address at a time; signed-in readers only (the
 * endpoint checks). See docs/logbook.md, static/js/optins.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second set of handlers. */
  var BOUND_ATTR = "data-optins-bound";

  var MESSAGES = {
    signin: gettext("Sign in to see the apps and the ALGO their opt-ins lock."),
    none: gettext("No app opt-ins."),
    404: gettext("Unavailable for this page."),
    429: gettext("Too many requests, try again in a minute."),
    error: gettext("Unavailable right now, try again later."),
  };

  /** The engine's `why` sentences (core/optins.py WHY_*), translated where shown. */
  var WHY = {
    "the app no longer exists, so nothing can be held in it": gettext(
      "the app no longer exists, so nothing can be held in it"
    ),
    "nothing staked and no rewards left": gettext("nothing staked and no rewards left"),
    "still holds a stake or unclaimed rewards": gettext("still holds a stake or unclaimed rewards"),
    "ASA Stats cannot yet tell whether something is held in it": gettext(
      "ASA Stats cannot yet tell whether something is held in it"
    ),
    "not an app ASA Stats knows": gettext("not an app ASA Stats knows"),
    "the node did not say whether the app still exists": gettext(
      "the node did not say whether the app still exists"
    ),
  };

  /**
   * @param {number} micro - microALGO.
   * @returns {string} ALGO with up to three decimals.
   */
  function algo(micro) {
    return (
      Numbers.format(Number(micro) / 1e6, { maximumFractionDigits: 3 }) + " ALGO"
    );
  }

  /**
   * @param {string} address - a public Algorand address.
   * @returns {string} its first and last characters.
   */
  function short(address) {
    return address.slice(0, 6) + "…" + address.slice(-6);
  }

  /**
   * @param {Object} app - one row of the endpoint's `apps`.
   * @returns {string} what to call it.
   */
  function label(app) {
    if (app.name) return app.name;
    return app.deleted ? gettext("Deleted app") : gettext("Unknown app");
  }

  /**
   * @param {HTMLElement} section - `#optins`.
   * @param {Object} app - one row of the endpoint's `apps`.
   * @returns {HTMLElement} the filled row.
   */
  function row(section, app) {
    var node = section.querySelector("#optins-row").content.firstElementChild.cloneNode(true);
    node.querySelector("[data-optin-name]").textContent = label(app);
    node.querySelector("[data-optin-id]").textContent = "#" + app.id;
    node.querySelector("[data-optin-why]").textContent = WHY[app.why] || app.why || "";
    node.querySelector("[data-optin-leavable]").hidden = !app.action;
    node.querySelector("[data-optin-minimum]").textContent = algo(app.minimum);
    return node;
  }

  /**
   * @param {HTMLElement} section - `#optins`.
   * @param {Object} totals - running `{apps, minimum, recoverable}`.
   */
  function total(section, totals) {
    var text = interpolate(
      ngettext("%(apps)s app, %(minimum)s locked", "%(apps)s apps, %(minimum)s locked", totals.apps),
      { apps: totals.apps, minimum: algo(totals.minimum) },
      true
    );
    if (totals.recoverable) text += ", " + interpolate(gettext("%s can be recovered"), [algo(totals.recoverable)]);
    section.querySelector("[data-optins-total]").textContent = "(" + text + ")";
  }

  /**
   * Add one address's answer to the section.
   * @param {HTMLElement} section - `#optins`.
   * @param {Object} body - the endpoint's answer.
   * @param {Object} totals - running totals, updated in place.
   */
  function fill(section, body, totals) {
    var rows = section.querySelector("[data-optins-rows]");
    if (body.count > 1) {
      var heading = section.querySelector("#optins-address").content.firstElementChild.cloneNode(true);
      heading.textContent = short(body.address);
      rows.appendChild(heading);
    }
    if (!body.apps.length) {
      var empty = document.createElement("p");
      empty.className = "text-sm text-base-content/60";
      empty.textContent = MESSAGES.none;
      rows.appendChild(empty);
    }
    body.apps.forEach(function (app) {
      rows.appendChild(row(section, app));
    });
    totals.apps += body.apps.length;
    totals.minimum += body.minimum;
    totals.recoverable += body.recoverable;
    total(section, totals);
  }

  /**
   * @param {HTMLElement} section - `#optins`.
   * @param {number} index - the address's position on the page.
   * @returns {string} its endpoint.
   */
  function url(section, index) {
    return section.getAttribute("data-optins").replace(/0\/$/, index + "/");
  }

  /**
   * @param {HTMLElement} section - `#optins`.
   * @param {string} text - the note.
   */
  function note(section, text) {
    section.querySelector("[data-optins-note]").textContent = text;
  }

  /**
   * Load every address of the page, one after another.
   * @param {HTMLElement} section - `#optins`.
   * @returns {Promise}
   */
  function load(section) {
    section.setAttribute("data-optins-state", "loading");
    var totals = { apps: 0, minimum: 0, recoverable: 0 };

    function next(index) {
      return fetch(url(section, index), {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      })
        .then(function (response) {
          if (!response.ok) throw response.status;
          return response.json();
        })
        .then(function (body) {
          if (!body.signed_in) {
            note(section, MESSAGES.signin);
            // signing in reloads the page, so this answer stands
            section.setAttribute("data-optins-state", "done");
            return null;
          }
          fill(section, body, totals);
          if (index + 1 < body.count) return next(index + 1);
          if (body.total_addresses > body.count) {
            note(section, interpolate(gettext("The first %(count)s addresses of %(total)s."), { count: body.count, total: body.total_addresses }, true));
          }
          section.setAttribute("data-optins-state", "done");
          return null;
        });
    }

    return next(0).catch(function (status) {
      note(section, MESSAGES[status] || MESSAGES.error);
      // a refusal may pass; the next open asks again from the start
      section.querySelector("[data-optins-rows]").textContent = "";
      section.querySelector("[data-optins-total]").textContent = "";
      section.removeAttribute("data-optins-state");
    });
  }

  /**
   * On the section's open: load it once.
   * @param {Event} event - `toggle`, captured; it does not bubble.
   */
  function onToggle(event) {
    var section = event.target;
    if (!section.open || section.id !== "optins") return;
    if (section.hasAttribute("data-optins-state")) return;
    load(section);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("toggle", onToggle, true);
  }

  init();

  // The jest suite reads window.Optins.
  window.Optins = {
    algo: algo,
    short: short,
    label: label,
    fill: fill,
    load: load,
    onToggle: onToggle,
    init: init,
  };
})();
