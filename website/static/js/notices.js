/**
 * @file Staff notices in a bar under the header on every page (#33, #34).
 * Fetched after load, never rendered into the shared page cache.
 * See docs/logbook.md, static/js/notices.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against a second fetch. */
  var BOUND_ATTR = "data-notices-bound";

  /** localStorage key holding the ids of the notices this reader dismissed. */
  var DISMISSED_KEY = "notices:dismissed";

  /**
   * Return the dismissed notice ids.
   * @returns {number[]}
   */
  function dismissed() {
    try {
      var ids = JSON.parse(window.localStorage.getItem(DISMISSED_KEY) || "[]");
      return Array.isArray(ids) ? ids : [];
    } catch (error) {
      return [];
    }
  }

  /**
   * Store the dismissed notice ids.
   * @param {number[]} ids - the ids to keep.
   */
  function remember(ids) {
    try {
      window.localStorage.setItem(DISMISSED_KEY, JSON.stringify(ids));
    } catch (error) {
      // Private windows may refuse; the notice comes back on the next page.
    }
  }

  /**
   * Return true for a path on this site; anything else is never linked.
   * @param {string} link - the notice's link.
   * @returns {boolean}
   */
  function sitePath(link) {
    return typeof link === "string" && /^\/(?![\/\\])\S*$/.test(link);
  }

  /**
   * Build one notice's bar.
   * @param {Object} notice - `{id, text, link}` from the server.
   * @param {Element} box - `#id-notices`, hidden when the last bar goes.
   * @returns {Element}
   */
  function bar(notice, box) {
    var element = document.createElement("div");
    element.className = "alert alert-info mt-2 text-sm";
    element.setAttribute("role", "status");
    element.setAttribute("data-notice-id", String(notice.id));
    var text = document.createElement("span");
    text.className = "flex-1";
    text.textContent = notice.text;
    element.appendChild(text);
    if (sitePath(notice.link)) {
      var link = document.createElement("a");
      link.className = "link";
      link.href = notice.link;
      link.textContent = gettext("More");
      element.appendChild(link);
    }
    var close = document.createElement("button");
    close.type = "button";
    close.className = "btn btn-ghost btn-xs";
    close.setAttribute("aria-label", gettext("Dismiss notice"));
    close.textContent = "✕";
    close.addEventListener("click", function () {
      remember(dismissed().concat([notice.id]));
      element.remove();
      if (!box.children.length) box.hidden = true;
    });
    element.appendChild(close);
    return element;
  }

  /**
   * Show the notices the reader has not dismissed, and forget dismissals of
   * notices that ended.
   * @param {Object[]} notices - from the server.
   * @param {Element} box - `#id-notices`.
   */
  function show(notices, box) {
    var ids = notices.map(function (notice) {
      return notice.id;
    });
    var gone = dismissed();
    remember(
      gone.filter(function (id) {
        return ids.indexOf(id) !== -1;
      })
    );
    box.textContent = "";
    notices.forEach(function (notice) {
      if (gone.indexOf(notice.id) === -1) box.appendChild(bar(notice, box));
    });
    box.hidden = !box.children.length;
  }

  /**
   * Fetch the reader's notices and show them. Silent on any failure.
   * @returns {Promise|undefined} resolved when done; undefined with nothing to fetch.
   */
  function load() {
    var box = document.getElementById("id-notices");
    if (!box || !box.getAttribute("data-notices-url")) return undefined;
    return window
      .fetch(box.getAttribute("data-notices-url"), {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (body) {
        if (body && Array.isArray(body.notices)) show(body.notices, box);
      })
      .catch(function () {});
  }

  /** Load the notices once per page. */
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

  window.asastatsNotices = {
    dismissed: dismissed,
    remember: remember,
    sitePath: sitePath,
    bar: bar,
    show: show,
    load: load,
    init: init,
  };
})();
