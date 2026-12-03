/**
 * @file Primary NFD names beside a page's addresses, click to copy (#14).
 * Fetched after load, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/nfdnames.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against a second fetch. */
  var BOUND_ATTR = "data-nfdnames-bound";

  /** How long a pressed name says it was copied, in milliseconds. */
  var COPIED_MS = 1200;

  /**
   * Copy `name` to the clipboard and say so on `button` for a moment.
   * @param {Element} button - the pressed name.
   * @param {string} name - the NFD name.
   */
  function copy(button, name) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(name);
    button.textContent = gettext("Copied");
    setTimeout(function () {
      button.textContent = name;
    }, COPIED_MS);
  }

  /**
   * Put a name button after every address element that has a name.
   * @param {Object} names - address to NFD name.
   * @param {string} classes - the button's classes for this design.
   */
  function show(names, classes) {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-nfd-address]"),
      function (element) {
        var name = names[element.getAttribute("data-nfd-address")];
        if (!name) return;
        var next = element.nextElementSibling;
        if (next && next.classList.contains("nfd-name")) return;
        var button = document.createElement("button");
        button.type = "button";
        button.className = "nfd-name " + classes;
        button.textContent = name;
        button.title = interpolate(gettext("Copy %s"), [name]);
        button.addEventListener("click", function () {
          copy(button, name);
        });
        element.parentNode.insertBefore(button, element.nextSibling);
      }
    );
  }

  /**
   * Fetch the names for the page's `[data-nfd-url]` and show them.
   * Silent on any failure, below the tier included: no names is the page as it was.
   * @returns {Promise|undefined} resolved when done; undefined with nothing to fetch.
   */
  function load() {
    var box = document.querySelector("[data-nfd-url]");
    if (!box) return undefined;
    return window
      .fetch(box.getAttribute("data-nfd-url"), {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (body) {
        var names = (body && body.names) || {};
        window.asastatsNfdNames = names;
        show(names, box.getAttribute("data-nfd-class") || "");
      })
      .catch(function () {});
  }

  /** Load the names once per page. */
  function init() {
    if (document.documentElement.hasAttribute(BOUND_ATTR)) return;
    document.documentElement.setAttribute(BOUND_ATTR, "true");
    load();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.asastatsNfd = { copy: copy, show: show, load: load, init: init };
})();
