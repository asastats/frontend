/**
 * The reader's display choices on the address page, in both designs:
 * hidden assets, hide below a value, masked figures, short headline figures,
 * the total in the tab title, the total without borrows and the live refresh flash. Reader-level localStorage keys, like `cur`;
 * never rendered into the cached page. See docs/logbook.md (static/js/display.js).
 */
(function () {
  "use strict";

  /** localStorage keys. `hiddenassets` holds asset ids, global to every page. */
  var KEYS = {
    hidden: "hiddenassets",
    below: "hidebelow",
    mask: "masked",
    short: "shortfig",
    title: "titletotal",
    noborrow: "noborrow",
    flash: "flashmove",
  };
  /** Live refresh flashes a row moving more than this %; 0 is off (#45). */
  var DEFAULT_FLASH = 2;
  var MAX_FLASH = 100;
  var MASK = "••••";
  /** A number standing on its own: not inside a word, an id like #12 or a path. */
  /** The page language's separators, from /jsi18n/; English without it. */
  var SEP = separators();
  var NUMBER = numberPattern(SEP);
  /** Figures `short` abbreviates: the headline and the band, never the rows. */
  var SHORT_SCOPE =
    ".pricetip, #id-band-usd, .total-sub .num, .dynamic-page .fig-val, .cons-value";
  var MASKED_ATTRS = ["data-tip", "title", "aria-label"];
  /** The asset rows of either design; the inner `.fitem` of design 1 has no `f`. */
  var ROWS = '.asasec details.fitem[id^="f"]';
  /** Borrowed positions' figures: design 1 marks the panel, design 2 the row. */
  var BORROWED =
    "[data-borrowed] .program-value[data-val], .position[data-borrowed] .val[data-val]";

  var state = null;
  /** Text node -> {original, shown}; element -> {attr: {original, shown}}. */
  var texts = new WeakMap();
  var attrs = new WeakMap();
  var observer = null;
  var titleObserver = null;
  var baseTitle = "";
  /** This page view only: hidden rows shown again, dimmed, to unhide them. */
  var reveal = false;
  /** Rows were hidden at the last paint, so the fold has to be redone. */
  var folded = false;

  // -- storage --------------------------------------------------------------

  function get(key) {
    try {
      return window.localStorage.getItem(key) || "";
    } catch (e) {
      return "";
    }
  }

  function put(key, value) {
    try {
      if (value) window.localStorage.setItem(key, value);
      else window.localStorage.removeItem(key);
    } catch (e) {
      // Private browsing: the choice applies to this page view only.
    }
  }

  function cleanIds(ids) {
    return Array.isArray(ids)
      ? ids.filter(function (id) { return /^\d+$/.test(String(id)); }).map(String)
      : [];
  }

  function readHidden() {
    try {
      return cleanIds(JSON.parse(get(KEYS.hidden) || "[]"));
    } catch (e) {
      return [];
    }
  }

  function cleanBelow(value) {
    var below = parseFloat(value);
    return isFinite(below) && below > 0 ? below : 0;
  }

  /** A stored or typed threshold; empty or unreadable is the default. */
  function cleanFlash(value) {
    if (value === "" || value === null || value === undefined) return DEFAULT_FLASH;
    var flash = parseFloat(value);
    if (!isFinite(flash) || flash < 0) return DEFAULT_FLASH;
    return Math.min(flash, MAX_FLASH);
  }

  /** @returns {object} the reader's choices as stored. */
  function read() {
    return {
      hidden: readHidden(),
      below: cleanBelow(get(KEYS.below)),
      mask: get(KEYS.mask) === "y",
      short: get(KEYS.short) === "y",
      title: get(KEYS.title) === "y",
      noborrow: get(KEYS.noborrow) === "y",
      flash: cleanFlash(get(KEYS.flash)),
    };
  }

  /** Store `next` and apply it; `fromAccount` when it came from the sync. */
  function write(next, fromAccount) {
    state = next;
    put(KEYS.hidden, next.hidden.length ? JSON.stringify(next.hidden) : "");
    put(KEYS.below, next.below > 0 ? String(next.below) : "");
    put(KEYS.mask, next.mask ? "y" : "");
    put(KEYS.short, next.short ? "y" : "");
    put(KEYS.title, next.title ? "y" : "");
    put(KEYS.noborrow, next.noborrow ? "y" : "");
    put(KEYS.flash, next.flash === DEFAULT_FLASH ? "" : String(next.flash));
    apply();
    if (!fromAccount) push();
    document.dispatchEvent(new CustomEvent("asastats:display", { detail: next }));
  }

  // -- account sync (Intro) -------------------------------------------------

  /** {url, csrf} once the endpoint has said this reader syncs. */
  var sync = null;
  /** The choices as the page loaded, before the account's arrive. */
  var loaded = null;

  function fromAccount(saved) {
    return {
      hidden: cleanIds(saved.hidden),
      below: cleanBelow(saved.below),
      mask: saved.mask === true,
      short: saved.short === true,
      title: saved.title === true,
      noborrow: saved.noborrow === true,
      flash: typeof saved.flash === "number" ? cleanFlash(saved.flash) : DEFAULT_FLASH,
    };
  }

  function same(a, b) {
    return JSON.stringify(a) === JSON.stringify(b);
  }

  /** The account's choices with those made here since the page loaded. */
  function withEarlyChoices(saved) {
    Object.keys(loaded).forEach(function (key) {
      if (key !== "hidden" && state[key] !== loaded[key]) saved[key] = state[key];
    });
    saved.hidden = saved.hidden.filter(function (id) {
      return loaded.hidden.indexOf(id) === -1 || state.hidden.indexOf(id) !== -1;
    });
    state.hidden.forEach(function (id) {
      if (loaded.hidden.indexOf(id) === -1 && saved.hidden.indexOf(id) === -1) {
        saved.hidden.push(id);
      }
    });
    return saved;
  }

  function push() {
    if (!sync) return;
    window
      .fetch(sync.url, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": sync.csrf },
        body: JSON.stringify(state),
      })
      .catch(function () {
        // Offline or signed out since: the browser keeps the choice.
      });
  }

  /** The account's choices win on load, except over a choice made before they
   *  arrive; a first sync uploads this browser's. */
  function startSync() {
    var marker = document.querySelector("[data-display-sync]");
    if (!marker || !window.fetch) return;
    var url = marker.getAttribute("data-display-sync");
    window
      .fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (body) {
        if (!body || !body.sync) return;
        sync = { url: url, csrf: body.csrf };
        if (body.choices) {
          var saved = fromAccount(body.choices);
          var merged = withEarlyChoices(fromAccount(body.choices));
          if (!same(merged, state)) write(merged, true);
          if (!same(merged, saved)) push();
        } else if (!same(state, fromAccount({}))) {
          push();
        }
      })
      .catch(function () {
        // No account answer: this browser's choices stand.
      });
  }

  // -- figures: short, then masked ------------------------------------------

  var COMPACT = Numbers.formatter({
    notation: "compact",
    maximumSignificantDigits: 3,
  });

  function separators() {
    var get = window.django && window.django.get_format;
    return {
      thousands: (get && get("THOUSAND_SEPARATOR")) || ",",
      decimal: (get && get("DECIMAL_SEPARATOR")) || ".",
    };
  }

  /** A figure such as "1,234.5", "-25K" or, in German, "1.234,5". */
  function numberPattern(sep) {
    var t = sep.thousands.replace(/[\\^$.*+?()[\]{}|\/-]/g, "\\$&");
    var d = sep.decimal.replace(/[\\^$.*+?()[\]{}|\/-]/g, "\\$&");
    return new RegExp(
      "(^|[^\\w#\\/" + d + "])([+-]?\\d(?:[\\d" + t + "]*\\d)?(?:" + d +
        "\\d+)?[KMBT]?)(?![\\w\\/]|" + d + "\\d)",
      "g"
    );
  }

  /** "1,234,567.89 ALGO" -> "1.23M ALGO"; under 10,000 stays exact. */
  function shorten(text) {
    return text.replace(NUMBER, function (match, before, figure) {
      var value = parseFloat(figure.split(SEP.thousands).join("").replace(SEP.decimal, "."));
      if (!isFinite(value) || Math.abs(value) < 10000) return match;
      return before + COMPACT.format(value);
    });
  }

  function mask(text) {
    return text.replace(NUMBER, function (match, before) {
      return before + MASK;
    });
  }

  function inShortScope(node) {
    var parent = node.parentElement;
    return !!(parent && parent.closest(SHORT_SCOPE));
  }

  function renderText(node, original) {
    var text = original;
    if (state.short && inShortScope(node)) text = shorten(text);
    if (state.mask) text = mask(text);
    return text;
  }

  function skipped(element) {
    return !element || element.closest("script, style, textarea, input, select");
  }

  /** Bring one text node in line with the choices; `reread` after a change. */
  function paintText(node) {
    if (skipped(node.parentElement)) return;
    var memo = texts.get(node);
    var current = node.nodeValue;
    var original = memo && current === memo.shown ? memo.original : current;
    var shown = renderText(node, original);
    if (shown === original) {
      if (memo) texts.delete(node);
    } else {
      texts.set(node, { original: original, shown: shown });
    }
    if (shown !== current) node.nodeValue = shown;
  }

  function paintAttr(element, name) {
    if (!element.hasAttribute(name)) return;
    var memo = attrs.get(element) || {};
    var current = element.getAttribute(name);
    var seen = memo[name];
    var original = seen && current === seen.shown ? seen.original : current;
    var shown = state.mask ? mask(original) : original;
    if (shown === original) delete memo[name];
    else memo[name] = { original: original, shown: shown };
    if (Object.keys(memo).length) attrs.set(element, memo);
    else attrs.delete(element);
    if (shown !== current) element.setAttribute(name, shown);
  }

  function paintTree(root) {
    if (root.nodeType === 3) {
      paintText(root);
      return;
    }
    if (root.nodeType !== 1 || skipped(root)) return;
    MASKED_ATTRS.forEach(function (name) { paintAttr(root, name); });
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    var node = walker.nextNode();
    while (node) {
      if (node.nodeType === 3) paintText(node);
      else MASKED_ATTRS.forEach(function (name) { paintAttr(node, name); });
      node = walker.nextNode();
    }
  }

  function scope() {
    return document.querySelector("main") || document.body;
  }

  function onMutations(records) {
    records.forEach(function (record) {
      if (record.type === "characterData") paintText(record.target);
      else if (record.type === "attributes") paintAttr(record.target, record.attributeName);
      else Array.prototype.forEach.call(record.addedNodes, paintTree);
    });
    paintTitle();
  }

  /** Repaint every figure, and watch for new ones only while a choice needs it. */
  function paintFigures() {
    var root = scope();
    if (observer) observer.takeRecords();
    paintTree(root);
    var watching = state.mask || state.short;
    if (watching && !observer && window.MutationObserver) {
      observer = new MutationObserver(onMutations);
      observer.observe(root, {
        subtree: true,
        childList: true,
        characterData: true,
        attributes: true,
        attributeFilter: MASKED_ATTRS,
      });
    } else if (!watching && observer) {
      observer.disconnect();
      observer = null;
    }
    document.documentElement.toggleAttribute("data-masked", state.mask);
    maskCharts();
  }

  /** Design 1's canvases: no tooltip and no axis figures while masked. */
  function maskChart(chart) {
    var options = chart.options || {};
    if (options.plugins && options.plugins.tooltip) {
      options.plugins.tooltip.enabled = !state.mask;
    }
    Object.keys(options.scales || {}).forEach(function (axis) {
      var scale = options.scales[axis];
      if (scale.type === "linear" && scale.ticks) scale.ticks.display = !state.mask;
    });
  }

  var chartsHooked = false;

  function maskCharts() {
    var Chart = window.Chart;
    if (!Chart || !Chart.instances) return;
    if (!chartsHooked && Chart.register) {
      chartsHooked = true;
      Chart.register({
        id: "asastatsDisplay",
        beforeUpdate: maskChart,
      });
    }
    Object.keys(Chart.instances).forEach(function (key) {
      Chart.instances[key].update();
    });
  }

  // -- title ----------------------------------------------------------------

  function headline() {
    var head = document.querySelector(".pricetip");
    if (!head) return "";
    var text = head.textContent.replace(/\s+/g, " ").trim();
    return state.mask ? mask(text) : text;
  }

  function paintTitle() {
    if (!baseTitle) baseTitle = document.title;
    var figure = state.title ? headline() : "";
    var next = figure ? figure + " · " + baseTitle : baseTitle;
    if (document.title !== next) document.title = next;
  }

  function watchTitle() {
    var head = document.querySelector(".pricetip");
    var holder = head ? head.closest("h1") || head.parentNode : null;
    if (state.title && holder && !titleObserver && window.MutationObserver) {
      titleObserver = new MutationObserver(paintTitle);
      titleObserver.observe(holder, { subtree: true, childList: true, characterData: true });
    } else if (!state.title && titleObserver) {
      titleObserver.disconnect();
      titleObserver = null;
    }
    paintTitle();
  }

  // -- hidden rows ----------------------------------------------------------

  function rows() {
    return Array.prototype.slice.call(document.querySelectorAll(ROWS));
  }

  function assetId(row) {
    return row.id.slice(1);
  }

  /** @returns {number} the row's value in ALGO, from the money column. */
  function rowValue(row) {
    var cell = row.querySelector("summary .val[data-val]") || row.querySelector(".val[data-val]");
    var value = cell ? parseFloat(cell.getAttribute("data-val")) : NaN;
    return isFinite(value) ? value : 0;
  }

  /** @returns {boolean} the reader's choices hide this row. */
  function isHidden(row) {
    if (state.hidden.indexOf(assetId(row)) !== -1) return true;
    return state.below > 0 && Math.abs(rowValue(row)) < state.below;
  }

  /** @returns {boolean} the row is hidden and not revealed: off the list. */
  function concealed(row) {
    return row.hasAttribute("data-user-hidden") && !reveal;
  }

  function fmt(algo) {
    return Numbers.format(algo, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  /** ", all under 1 ALGO": why rows the reader never hid by hand are gone. */
  function belowNote(under, count) {
    if (!under) return "";
    if (under !== count) {
      return interpolate(gettext(", %(under)s of them under %(below)s ALGO"), { under: under, below: state.below }, true);
    }
    return count === 1
      ? interpolate(gettext(", under %s ALGO"), [state.below])
      : interpolate(gettext(", all under %s ALGO"), [state.below]);
  }

  function paintRows() {
    var count = 0;
    var value = 0;
    var byHandHere = 0;
    var underLimit = 0;
    var all = rows();
    // With nothing hidden the note (and its toggle) goes, so "Show" can't stick.
    if (!all.some(isHidden)) reveal = false;
    all.forEach(function (row) {
      var hidden = isHidden(row);
      row.toggleAttribute("data-user-hidden", hidden);
      row.hidden = hidden && !reveal;
      var byHand = state.hidden.indexOf(assetId(row)) !== -1;
      if (hidden) {
        count += 1;
        value += rowValue(row);
        if (!byHand) underLimit += 1;
      }
      if (byHand) byHandHere += 1;
      var button = row.querySelector("[data-hide-asset]");
      if (button) {
        button.textContent = byHand ? gettext("Unhide asset") : gettext("Hide asset");
        button.setAttribute("aria-pressed", byHand ? "true" : "false");
      }
    });

    Array.prototype.forEach.call(document.querySelectorAll(".hidden-note"), function (note) {
      note.hidden = count === 0;
      var text = note.querySelector(".hidden-count");
      if (text) {
        text.textContent =
          interpolate(
            ngettext("%(count)s asset hidden (%(value)s ALGO)", "%(count)s assets hidden (%(value)s ALGO)", count),
            { count: count, value: fmt(value) },
            true
          ) + belowNote(underLimit, count);
      }
      var clear = note.querySelector(".hidden-below-clear");
      if (clear) clear.hidden = underLimit === 0;
      var unhide = note.querySelector(".hidden-unhide");
      if (unhide) unhide.hidden = byHandHere === 0;
      var toggle = note.querySelector(".hidden-reveal");
      if (toggle) {
        toggle.textContent = reveal ? gettext("Hide them again") : gettext("Show");
        toggle.setAttribute("aria-expanded", reveal ? "true" : "false");
      }
    });
    if (count || folded) refold();
    folded = count > 0;
  }

  /** Let the fold count only the rows left on the list. */
  function refold() {
    if (window.asastatsToolbar && document.querySelector(".dynamic-page")) {
      if (window.asastatsToolbar.state()) window.asastatsToolbar.render();
      return;
    }
    var more = window.asastatsShowMore;
    if (!more) return;
    Array.prototype.forEach.call(document.querySelectorAll("[data-show-more]"), function (button) {
      var container = more.containerFor(button);
      if (container) more.paint(container, button);
    });
  }

  // -- borrows --------------------------------------------------------------

  /** The total without borrowed positions, beside the real one (request #6). */
  function paintBorrows() {
    var sum = 0;
    var count = 0;
    Array.prototype.forEach.call(document.querySelectorAll(BORROWED), function (cell) {
      var value = parseFloat(cell.getAttribute("data-val"));
      if (!isFinite(value)) return;
      sum += value;
      count += 1;
    });
    var head = document.querySelector(".pricetip");
    var total = head ? parseFloat(head.getAttribute("data-totalwnft")) : NaN;
    Array.prototype.forEach.call(document.querySelectorAll(".borrow-note"), function (note) {
      note.hidden = !state.noborrow;
      if (!state.noborrow) return;
      var text = !count
        ? gettext("Nothing borrowed here")
        : isFinite(total)
          ? interpolate(
              gettext("Without borrows: %(rest)s ALGO (%(borrowed)s ALGO borrowed)"),
              { rest: fmt(total - sum), borrowed: fmt(Math.abs(sum)) },
              true
            )
          : interpolate(gettext("%s ALGO borrowed"), [fmt(Math.abs(sum))]);
      if (note.textContent !== text) note.textContent = text;
    });
  }

  /** Live refresh swaps figures in; the note follows them. */
  function onSwap() {
    if (window.asastatsDisplay !== api || !state.noborrow) return;
    paintBorrows();
  }

  // -- controls -------------------------------------------------------------

  function setControl(id, on) {
    var control = document.getElementById(id);
    if (!control) return;
    if (control.type === "checkbox") control.checked = on;
    else control.setAttribute("aria-pressed", on ? "true" : "false");
  }

  function paintControls() {
    setControl("dc-mask", state.mask);
    setControl("dc-short", state.short);
    setControl("dc-title", state.title);
    setControl("dc-noborrow", state.noborrow);
    var below = document.getElementById("dc-below");
    if (below && document.activeElement !== below) below.value = state.below > 0 ? String(state.below) : "";
    var flash = document.getElementById("dc-flash");
    if (flash && document.activeElement !== flash) flash.value = String(state.flash);
    // Read by liverefresh.js (widgets) after each swap.
    document.documentElement.setAttribute("data-flash-move", String(state.flash));
  }

  function apply() {
    paintRows();
    paintBorrows();
    paintFigures();
    watchTitle();
    paintControls();
  }

  function copy() {
    return {
      hidden: state.hidden.slice(),
      below: state.below,
      mask: state.mask,
      short: state.short,
      title: state.title,
      noborrow: state.noborrow,
      flash: state.flash,
    };
  }

  function toggleHidden(id) {
    var next = copy();
    var at = next.hidden.indexOf(id);
    if (at === -1) next.hidden.push(id);
    else next.hidden.splice(at, 1);
    write(next);
  }

  /** Unhide every asset hidden by hand on this page; other pages keep theirs. */
  function unhideHere() {
    var here = rows().map(assetId);
    var next = copy();
    next.hidden = next.hidden.filter(function (id) { return here.indexOf(id) === -1; });
    reveal = false;
    write(next);
  }

  function onClick(event) {
    // A second run of this script binds again; only the latest instance acts.
    if (window.asastatsDisplay !== api) return;
    var target = event.target.closest ? event.target : event.target.parentElement;
    if (!target) return;
    var hide = target.closest("[data-hide-asset]");
    if (hide) {
      event.preventDefault();
      toggleHidden(hide.getAttribute("data-hide-asset"));
      return;
    }
    if (target.closest(".hidden-unhide")) {
      event.preventDefault();
      unhideHere();
      return;
    }
    if (target.closest(".hidden-below-clear")) {
      event.preventDefault();
      var cleared = copy();
      cleared.below = 0;
      write(cleared);
      return;
    }
    if (target.closest(".hidden-reveal")) {
      event.preventDefault();
      reveal = !reveal;
      paintRows();
      return;
    }
    var control = target.closest("#dc-mask, #dc-short, #dc-title, #dc-noborrow");
    if (!control || control.type === "checkbox") return;
    var key = control.id.slice(3);
    var next = copy();
    next[key] = !next[key];
    write(next);
  }

  function onChange(event) {
    if (window.asastatsDisplay !== api) return;
    var control = event.target;
    if (!control || !control.id) return;
    var next = copy();
    if (control.id === "dc-below") {
      var value = parseFloat(control.value);
      next.below = isFinite(value) && value > 0 ? value : 0;
    } else if (control.id === "dc-flash") {
      next.flash = cleanFlash(control.value);
    } else if (/^dc-(mask|short|title|noborrow)$/.test(control.id) && control.type === "checkbox") {
      next[control.id.slice(3)] = control.checked;
    } else {
      return;
    }
    write(next);
  }

  function init() {
    state = read();
    loaded = state;
    apply();
    startSync();
  }

  var api = {
    init: init,
    read: read,
    write: write,
    state: function () { return copy(); },
    concealed: concealed,
    isHidden: isHidden,
    shorten: shorten,
    mask: mask,
    KEYS: KEYS,
  };
  window.asastatsDisplay = api;
  document.addEventListener("click", onClick);
  document.addEventListener("change", onChange);
  document.addEventListener("htmx:afterSettle", onSwap);
  document.addEventListener("htmx:oobAfterSwap", onSwap);
  // Synchronous on purpose: masked figures must be in place before
  // preferences.js reveals the page at DOMContentLoaded.
  init();
})();
