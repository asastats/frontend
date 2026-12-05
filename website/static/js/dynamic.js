/**
 * @file Charts for the dynamic address designs, drawn as inline SVG.
 * Design 1 keeps Chart.js; designs 2/3 use SVG (theming, interaction,
 * size, accessibility). Payload unchanged; only renderer differs.
 * Drawn on first open; nothing drawn until charts panel opens.
 */
(function () {
  "use strict";

  /** Marks the panel bound, so a second execution cannot double-bind. */
  var BOUND_ATTR = "data-dynamic-bound";

  /** The same guard for the delegated breakdown handler, on the root element. */
  var BREAKDOWN_ATTR = "data-dynamic-breakdowns-bound";

  //: Guards the swap listener, for the same reason `BREAKDOWN_ATTR` guards its
  //  handlers: this file can run twice, and a second listener would recompute
  //  every epoch on the page a second time per swap.
  var EPOCH_SWAP_ATTR = "data-dynamic-epochs-bound";

  /** Radii of the ring, in the 120x120 user space the viewBox sets up. */
  var INNER = 34;
  var OUTER = 56;
  var CENTRE = 60;

  var SVG_NS = "http://www.w3.org/2000/svg";

  /** Labels the reader has crossed out, per chart element. */
  var CROSSED_PROP = "_asastatsCrossed";

  /**
   * The five payload blocks, in the order they are drawn.
   *
   * `nftfloorchart` is deliberately last: it is the least-asked question on the
   * page, and a reader scanning left to right should meet the allocation and
   * the top assets first.
   *
   * `total` names what the payload's percentages are a percentage *of*, read
   * off the header's own data attributes in ALGO. Four of the five blocks carry
   * shares rather than amounts -- `"46.30882653"` means 46.3% of the assets, not
   * 46.3 ALGO -- and the legend was printing those bare, so a reader saw a
   * column of figures in the same shape as every other figure on the page and
   * none of them were money. `distchart` is the exception and says so.
   */
  var CHARTS = [
    { id: "ratiochart", title: gettext("Allocation"), total: "everything" },
    { id: "distchart", title: gettext("Top assets"), absolute: true },
    { id: "asachart", title: gettext("Assets by value"), total: "assets" },
    { id: "nftchart", title: gettext("NFT collections"), total: "nft" },
    { id: "nftfloorchart", title: gettext("NFT floor value"), total: "nftfloor" },
  ];

  /**
   * Read and parse one `json_script` block.
   * Malformed block costs its own chart, not whole panel.
   * @param {string} id - the element id.
   * @returns {Object|null} the parsed payload, or null if absent or malformed.
   */
  function payload(id) {
    var node = document.getElementById(id);
    if (!node) return null;
    try {
      return JSON.parse(node.textContent);
    } catch (error) {
      // A malformed block costs its own chart, not the whole panel.
      return null;
    }
  }

  /**
   * Return the colour for one slice of a payload.
   * Chart.js: backgroundColor as array or string (indexing string = chars).
   * Stacked payload: one colour per category; palette from assets chart.
   * By name, not index: payloads agree on order today, but index lookup breaks silently.
   * @param {Array} sets - the payload's datasets.
   * @param {number} index - the label's position.
   * @param {string} label - the label itself.
   * @param {Object} palette - label to colour, for stacked payloads.
   * @returns {string} a CSS colour.
   */
  function colorFor(sets, index, label, palette) {
    if (sets.length === 1) {
      var only = (sets[0] || {}).backgroundColor;
      if (Array.isArray(only)) return only[index] || "currentColor";
      if (typeof only === "string" && only) return only;
    }
    return (palette && palette[label]) || "currentColor";
  }

  /**
   * Flatten a Chart.js-shaped payload into slices.
   * Stacked payloads summed, not truncated (distchart was top wallet balances).
   * @param {Object} data - `{labels, datasets: [{data, backgroundColor}], ids?}`.
   * @param {Object} [palette] - label to colour, for stacked payloads.
   * @returns {Array} `[{label, value, color, id}]`, empty if there is nothing.
   */
  function slices(data, palette) {
    if (!data || !data.labels || !data.datasets || !data.datasets.length) {
      return [];
    }
    var sets = data.datasets;
    var ids = Array.isArray(data.ids) ? data.ids : [];
    return data.labels
      .map(function (label, index) {
        var value = 0;
        sets.forEach(function (set) {
          value += parseFloat(((set || {}).data || [])[index]) || 0;
        });
        return {
          label: String(label),
          value: value,
          color: colorFor(sets, index, String(label), palette),
          // units are not unique (two TINYs on one bundle); ids are
          id: ids[index] === undefined ? null : ids[index],
        };
      })
      .filter(function (slice) {
        // Magnitude: a borrowed position is negative and cannot be drawn a
        // negative arc, but a zero slice is genuinely nothing to draw.
        return Math.abs(slice.value) > 0;
      });
  }

  /**
   * Return a label-to-colour map from a payload with per-label colours.
   * Assets chart names every asset and carries colour.
   * @param {Object} data - a payload, or null.
   * @returns {Object} label to colour; empty when the payload has no array.
   */
  function palette(data) {
    var found = {};
    if (!data || !data.labels || !data.datasets || !data.datasets.length) {
      return found;
    }
    var colors = (data.datasets[0] || {}).backgroundColor;
    if (!Array.isArray(colors)) return found;
    data.labels.forEach(function (label, index) {
      if (colors[index]) found[String(label)] = colors[index];
    });
    return found;
  }

  /* ---------------------------------------------------------------- money */

  /**
   * Read one figure off the page header, in ALGO.
   *
   * The same element and the same attributes `toolbar.js` reads, so the charts
   * and the rows cannot come to different conclusions about what the address is
   * worth.
   *
   * @param {string} name - the attribute, without its `data-` prefix.
   * @returns {number} the figure, or 0.
   */
  function headline(name) {
    var head = document.querySelector(".dynamic-page .pricetip");
    var value = head ? parseFloat(head.getAttribute("data-" + name)) : NaN;
    return isFinite(value) ? value : 0;
  }

  /**
   * Return what a chart's percentages are a percentage of, in ALGO.
   *
   * @param {string} of - the `total` key from `CHARTS`.
   * @returns {number} the whole, in ALGO.
   */
  function whole(of) {
    if (of === "everything") return headline("totalwnft");
    if (of === "assets") return headline("totalwnft") - headline("totalnft");
    if (of === "nft") return headline("totalnft");
    if (of === "nftfloor") {
      // on the h1, not `.pricetip`: the live refresh replaces that span whole
      var floor = document.querySelector(".dynamic-page [data-totalnftfloor]");
      var value = floor ? parseFloat(floor.getAttribute("data-totalnftfloor")) : NaN;
      return isFinite(value) ? value : 0;
    }
    return 0;
  }

  /**
   * Return the multiplier that turns a payload value into ALGO.
   * @param {Object} spec - one entry from `CHARTS`.
   * @returns {number} 1 for an amount, `whole / 100` for a share.
   */
  function scaleFor(spec) {
    return spec.absolute ? 1 : whole(spec.total) / 100;
  }

  /**
   * @returns {string} the currency the page is showing, "ALGO" or the reader's fiat.
   */
  function currency() {
    try {
      return Fiat.isFiatSide(window.localStorage.getItem("cur")) ? Fiat.code() : "ALGO";
    } catch (error) {
      // A browser refusing storage is not a reason to draw no charts.
      return "ALGO";
    }
  }

  /**
   * Format one ALGO figure in the page's currency, with no unit.
   * Rule is toolbar.js's (exactly two decimals, no widening for small values).
   * @param {number} algo - the figure, in ALGO.
   * @returns {string} the formatted number.
   */
  function money(algo) {
    var value = currency() !== "ALGO" ? algo * headline("pricealgo") * Fiat.rate() : algo;
    if (!isFinite(value)) value = 0;
    return Numbers.format(value, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  }

  /**
   * Build one donut slice's path data, from `from` to `to` in turns.
   * Full ring = two circles (SVG collapses 360° arc).
   * @param {number} from - start, in turns from twelve o'clock.
   * @param {number} to - end, in turns.
   * @returns {string} an SVG path `d` attribute.
   */
  function arc(from, to) {
    var a0 = from * 2 * Math.PI - Math.PI / 2;
    var a1 = to * 2 * Math.PI - Math.PI / 2;
    var big = to - from > 0.5 ? 1 : 0;
    var point = function (angle, radius) {
      return [
        CENTRE + radius * Math.cos(angle),
        CENTRE + radius * Math.sin(angle),
      ];
    };

    // Full ring = two circles (SVG collapses 360° arc).
    if (to - from >= 0.9999) {
      return (
        "M" + (CENTRE - OUTER) + " " + CENTRE +
        "A" + OUTER + " " + OUTER + " 0 1 1 " + (CENTRE + OUTER) + " " + CENTRE +
        "A" + OUTER + " " + OUTER + " 0 1 1 " + (CENTRE - OUTER) + " " + CENTRE +
        "M" + (CENTRE - INNER) + " " + CENTRE +
        "A" + INNER + " " + INNER + " 0 1 0 " + (CENTRE + INNER) + " " + CENTRE +
        "A" + INNER + " " + INNER + " 0 1 0 " + (CENTRE - INNER) + " " + CENTRE
      );
    }

    var outerStart = point(a0, OUTER);
    var outerEnd = point(a1, OUTER);
    var innerEnd = point(a1, INNER);
    var innerStart = point(a0, INNER);
    return (
      "M" + outerStart[0] + " " + outerStart[1] +
      "A" + OUTER + " " + OUTER + " 0 " + big + " 1 " + outerEnd[0] + " " + outerEnd[1] +
      "L" + innerEnd[0] + " " + innerEnd[1] +
      "A" + INNER + " " + INNER + " 0 " + big + " 0 " + innerStart[0] + " " + innerStart[1] +
      "Z"
    );
  }

  /**
   * Create an SVG element with attributes set.
   * @param {string} name - the tag name.
   * @param {Object} attrs - attribute name/value pairs.
   * @returns {Element} the new element.
   */
  function svg(name, attrs) {
    var node = document.createElementNS(SVG_NS, name);
    Object.keys(attrs).forEach(function (key) {
      node.setAttribute(key, attrs[key]);
    });
    return node;
  }

  /**
   * Return the parts a chart is currently drawing.
   * @param {Array} parts - every slice.
   * @param {Object} crossed - label to true, for the ones crossed out.
   * @returns {Array} the ones still counted.
   */
  function live(parts, crossed) {
    return parts.filter(function (part) {
      return !crossed[part.label];
    });
  }

  /**
   * Return the shown name of a slice label. Labels stay English keys (data-key,
   * crossed, BAND_LABELS, the API); same table in address.js.
   * @param {string} label
   * @returns {string}
   */
  function shownLabel(label) {
    var shown = {
      Balance: gettext("Balance"),
      Staked: gettext("Staked"),
      Liquidity: gettext("Liquidity"),
      DeFi: gettext("DeFi"),
      "Stable & wrapped": gettext("Stable & wrapped"),
      others: gettext("Others"),
    };
    return Object.prototype.hasOwnProperty.call(shown, label) ? shown[label] : label;
  }

  /**
   * Draw a chart's donut, centre readout and legend into `wrap`.
   * Separate from chart(): runs again on every legend press.
   * Arcs re-normalise on what is left (crossing out = "what does rest look like").
   * Built with createElement/textContent (labels from chain).
   * @param {Element} wrap - the chart element.
   * @param {string} title - the chart's heading.
   * @param {Array} parts - every slice, crossed or not.
   * @param {number} scale - multiplier turning a slice value into ALGO.
   */
  function paint(wrap, title, parts, scale) {
    var crossed = wrap[CROSSED_PROP];
    var showing = live(parts, crossed);
    var span = showing.reduce(function (sum, part) {
      return sum + Math.abs(part.value);
    }, 0);
    var sum = showing.reduce(function (running, part) {
      return running + part.value;
    }, 0);

    wrap.textContent = "";

    var heading = document.createElement("h4");
    heading.textContent = title;
    wrap.appendChild(heading);

    var row = document.createElement("div");
    row.className = "chart-row";

    var ring = svg("svg", {
      class: "donut",
      viewBox: "0 0 120 120",
      role: "img",
      "aria-label": title + ": " + money(sum * scale) + " " + currency(),
    });

    var at = 0;
    showing.forEach(function (part) {
      var fraction = span ? Math.abs(part.value) / span : 0;
      if (!fraction) return;
      var path = svg("path", {
        d: arc(at, at + fraction),
        fill: part.color,
        "fill-rule": "evenodd",
      });
      var label = svg("title", {});
      label.textContent =
        shownLabel(part.label) + " — " + Numbers.format(fraction * 100, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";
      path.appendChild(label);
      ring.appendChild(path);
      at += fraction;
    });

    // The hole is where the figure goes. Design 1 puts this total in the
    // chart's title block; here the middle of the ring is both empty and
    // exactly where a reader looks, and it is what makes crossing a slice out
    // worth doing -- the number moves.
    var figure = svg("text", {
      class: "donut-total",
      x: CENTRE,
      y: CENTRE - 1,
      "text-anchor": "middle",
    });
    figure.textContent = money(sum * scale);
    ring.appendChild(figure);

    var unit = svg("text", {
      class: "donut-unit",
      x: CENTRE,
      y: CENTRE + 11,
      "text-anchor": "middle",
    });
    unit.textContent = currency();
    ring.appendChild(unit);

    row.appendChild(ring);

    var keys = document.createElement("div");
    keys.className = "keys";
    parts.forEach(function (part) {
      var off = Boolean(crossed[part.label]);

      // A real button, because it does something. It was a `<div>` carrying no
      // affordance at all, which is half of why these charts read as pictures
      // of design 1's rather than as the same control.
      var key = document.createElement("button");
      key.type = "button";
      key.className = "key" + (off ? " off" : "");
      key.style.color = part.color;
      key.setAttribute("aria-pressed", off ? "false" : "true");
      key.setAttribute(
        "aria-label",
        interpolate(off ? gettext("Include %s") : gettext("Exclude %s"), [shownLabel(part.label)])
      );
      key.setAttribute("data-key", part.label);

      var swatch = document.createElement("i");
      var name = document.createElement("span");
      name.className = "kn";
      name.textContent = shownLabel(part.label);
      var value = document.createElement("span");
      value.className = "kv num" + (part.value < 0 ? " neg" : "");
      value.textContent = money(part.value * scale);

      key.appendChild(swatch);
      key.appendChild(name);
      key.appendChild(value);
      keys.appendChild(key);
    });

    row.appendChild(keys);
    wrap.appendChild(row);
  }

  /**
   * Build one chart: a donut, its total and a legend that filters it.
   * Separate from paint() because it runs again on every legend press.
   * @param {string} title - the chart's heading.
   * @param {Array} parts - `[{label, value, color}]`.
   * @param {number} [scale] - multiplier turning a slice value into ALGO; 1 when values are amounts.
   * @returns {Element|null} the chart element, or null if there is nothing.
   */
  function chart(title, parts, scale) {
    if (!parts.length) return null;

    var span = parts.reduce(function (sum, part) {
      return sum + Math.abs(part.value);
    }, 0);
    if (!span) return null;

    var wrap = document.createElement("div");
    wrap.className = "chart";
    // On the element rather than in a module-level map: five charts are on the
    // page and each crosses out its own labels, and a map keyed on a title
    // would have the assets chart and the collections chart sharing an entry
    // the moment two of them named the same thing.
    wrap[CROSSED_PROP] = {};
    wrap._asastatsParts = parts;
    wrap._asastatsScale = isFinite(scale) ? scale : 1;
    wrap._asastatsTitle = title;

    paint(wrap, title, parts, wrap._asastatsScale);
    return wrap;
  }

  /**
   * Cross one label out of its chart, or bring it back.
   *
   * @param {Element} key - the pressed legend button.
   */
  function toggleKey(key) {
    var wrap = key.closest(".chart");
    if (!wrap || !wrap[CROSSED_PROP] || !wrap._asastatsParts) return;

    var label = key.getAttribute("data-key");
    if (wrap[CROSSED_PROP][label]) {
      delete wrap[CROSSED_PROP][label];
    } else {
      wrap[CROSSED_PROP][label] = true;
    }
    paint(wrap, wrap._asastatsTitle, wrap._asastatsParts, wrap._asastatsScale);

    // The redraw replaced the button that was pressed, so focus has to be put
    // back on its replacement or a keyboard reader is returned to the top of
    // the document after every press. Matched by reading the attribute rather
    // than by building a selector from it: a label is an asset name off the
    // chain and may hold a quote.
    Array.prototype.forEach.call(
      wrap.querySelectorAll("[data-key]"),
      function (candidate) {
        if (candidate.getAttribute("data-key") === label) candidate.focus();
      }
    );
  }

  /**
   * Draw every chart into the grid, once.
   *
   * @param {Element} grid - the container.
   */
  function draw(grid) {
    if (grid.hasAttribute(BOUND_ATTR)) return;
    grid.setAttribute(BOUND_ATTR, "true");

    // The assets chart is the only payload naming every asset *and* carrying a
    // colour for each, so it is where a stacked payload borrows its colours.
    var assetColours = palette(payload("asachart"));

    var drawn = 0;
    CHARTS.forEach(function (spec) {
      var element = chart(
        spec.title,
        slices(payload(spec.id), assetColours),
        scaleFor(spec)
      );
      if (element) {
        // Which payload a chart was drawn from, so `redrawAllocation` can find
        // the one it is allowed to replace. Its heading is not the handle: that
        // is copy, and copy changes.
        element.setAttribute("data-chart", spec.id);
        grid.appendChild(element);
        drawn += 1;
      }
    });

    var note = document.getElementById("charts-note");
    if (note && !drawn) {
      note.textContent = gettext("Nothing to chart for this address yet.");
    }
  }

  /** Legend names a capitalised key would get wrong. */
  var BAND_LABELS = { stable: "Stable & wrapped" };

  /**
   * Redraw the allocation donut from the toolbar's filtered totals.
   * Bar, five figures, this chart = three drawings of one set.
   * Other charts = whole address; left alone (headline rule).
   * Colours from CSS custom properties (donut/bar/figures same colour).
   * @param {object} totals - category key mapped to its filtered value.
   * @param {number} summed - the magnitudes' sum; nothing drawn at zero.
   * @param {string} unit - the currency the values are in, for the legend.
   */
  function redrawAllocation(totals, summed, unit) {
    var grid = document.getElementById("charts-grid");
    if (!grid) return;
    var existing = grid.querySelector('[data-chart="ratiochart"]');
    if (!existing) return;

    var parts = Object.keys(totals)
      .filter(function (key) {
        return totals[key];
      })
      .map(function (key) {
        return {
          label: BAND_LABELS[key] || key.charAt(0).toUpperCase() + key.slice(1),
          value: totals[key],
          color: "var(--c-" + key + ")",
        };
      });

    // Scale 1: the toolbar hands over amounts, not shares.
    var replacement = summed ? chart(gettext("Allocation"), parts, 1) : null;
    if (!replacement) {
      // Everything filtered out. The chart is emptied rather than removed, so
      // the panel keeps its shape and the chart comes back when the filter
      // does.
      existing.textContent = "";
      var note = document.createElement("h4");
      note.textContent = gettext("Allocation");
      existing.appendChild(note);
      return;
    }
    replacement.setAttribute("data-chart", "ratiochart");
    if (unit) replacement.setAttribute("data-unit", unit);
    existing.parentNode.replaceChild(replacement, existing);
  }

  /**
   * Refresh the ASA charts from live asset totals without applying filters.
   * @param {Object} assetValues - lower-cased unit to ALGO, for slices with no id.
   * @param {string} unit - the page's currency.
   * @param {Object} [byId] - asset id to ALGO; used for every slice that has an id.
   */
  function redrawLive(assetValues, unit, byId) {
    ["asachart", "distchart"].forEach(function (name) {
      var existing = document.querySelector('[data-chart="' + name + '"]');
      if (!existing || !existing._asastatsParts) return;

      var source = byId || assetValues;
      var total = Object.keys(source).reduce(function (sum, key) {
        return sum + Math.max(source[key], 0);
      }, 0);
      var listed = 0;
      var parts = existing._asastatsParts.map(function (part) {
        var label = part.label.toLowerCase();
        if (label === "others") {
          return { label: part.label, value: 0, color: part.color, id: part.id };
        }
        var value =
          byId && part.id !== null
            ? Math.max(byId[part.id] || 0, 0)
            : Math.max(assetValues[label] || 0, 0);
        listed += value;
        return { label: part.label, value: value, color: part.color, id: part.id };
      });
      parts = parts.map(function (part) {
        if (part.label.toLowerCase() === "others") {
          part.value = Math.max(total - listed, 0);
        }
        if (name === "asachart") {
          part.value = total ? (100 * part.value) / total : 0;
        }
        return part;
      });

      var replacement = chart(
        existing._asastatsTitle,
        parts,
        name === "asachart" ? total / 100 : 1
      );
      if (!replacement) return;
      replacement.setAttribute("data-chart", name);
      if (unit) replacement.setAttribute("data-unit", unit);
      existing.parentNode.replaceChild(replacement, existing);
    });
  }

  /**
   * Open or close one position's breakdown.
   * Third level: what the money column figure is made of.
   * address.js handler doesn't work here: toggles hidden class, this uses hidden attr.
   * Control is real button with aria-expanded.
   * @param {Element} control - the pressed `.tdist` button.
   */
  function toggleBreakdown(control) {
    var panel = document.getElementById(control.getAttribute("data-distid"));
    if (!panel) return;

    panel.hidden = !panel.hidden;
    control.setAttribute("aria-expanded", panel.hidden ? "false" : "true");
  }

  /**
   * Fill every "N ago" span in the NFT section.
   * .epoch is design 1's contract; dynamic section keeps it but filling lost.
   * Filled once on load rather than when collection opens.
   * timeEntry is address.js's; used so both designs word the same way.
   * Fallback is plain date rather than nothing: reader owed when.
   * @param {Document|Element} root - the subtree to fill. Required: every
   *   caller has one in hand, and a default would be a branch no test could reach.
   */
  function epochs(root) {
    var now = Date.now() / 1000;
    Array.prototype.forEach.call(
      root.querySelectorAll(".dynamic-page .epoch[data-epoch]"),
      function (element) {
        var at = parseInt(element.getAttribute("data-epoch"), 10);
        if (!isFinite(at)) return;
        element.textContent =
          typeof window.timeEntry === "function"
            ? interpolate(gettext("%s ago"), [window.timeEntry(now - at)])
            : new Date(at * 1000).toLocaleDateString();
      }
    );
  }

  /**
   * Bind the breakdown controls.
   * Delegated from document (rows pins.js moves need no rebinding).
   * Guarded on root element (file runs twice, second opens/closes immediately).
   */
  function breakdowns() {
    if (document.documentElement.hasAttribute(BREAKDOWN_ATTR)) return;
    document.documentElement.setAttribute(BREAKDOWN_ATTR, "true");

    document.addEventListener("click", function (event) {
      var control = event.target.closest
        ? event.target.closest(".tdist[data-distid]")
        : null;
      if (!control) return;
      toggleBreakdown(control);
    });

    // Legend keys, delegated for the same reason: a chart is built on first
    // open and rebuilt on every press, so there is no moment at which binding
    // to the buttons themselves would hold.
    document.addEventListener("click", function (event) {
      var key = event.target.closest
        ? event.target.closest(".chart .key[data-key]")
        : null;
      if (!key) return;
      toggleKey(key);
    });
  }

  /**
   * Bind the charts panel and the breakdown controls.
   *
   * The charts are drawn on first open rather than on load. Live refresh asks
   * the toolbar to repaint the allocation chart after that first draw.
   */
  /**
   * Refill the epoch spans after an htmx swap brings new ones in.
   * Opening a collection fetches items; .epoch spans arrive empty.
   * document, not swapped region (ancestor above swapped region).
   * htmx:after:swap on document.body (address.js, toolbar.js do same).
   * Note colons: htmx 4 renamed events; htmx:afterSwap silently never fires.
   */
  function watchSwaps() {
    if (document.documentElement.hasAttribute(EPOCH_SWAP_ATTR)) return;
    document.documentElement.setAttribute(EPOCH_SWAP_ATTR, "true");
    document.body.addEventListener("htmx:after:swap", function () {
      epochs(document);
    });
  }

  /** Bind the charts panel and the breakdown controls. */
  function init() {
    breakdowns();
    epochs(document);
    watchSwaps();

    var panel = document.getElementById("charts");
    var grid = document.getElementById("charts-grid");
    if (!panel || !grid || panel.hasAttribute(BOUND_ATTR)) return;
    panel.setAttribute(BOUND_ATTR, "true");

    // A `<details>` that arrives open -- restored by the browser, or opened
    // before this ran -- has no toggle coming.
    var openCharts = function () {
      draw(grid);
      var toolbar = window.asastatsToolbar;
      if (toolbar && typeof toolbar.repaintCharts === "function") {
        toolbar.repaintCharts();
      }
    };
    if (panel.open) openCharts();
    panel.addEventListener("toggle", function () {
      if (panel.open) openCharts();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  // Exposed for the jest suite, the way showmore.js and pins.js are. A
  // `typeof module !== "undefined"` guard would work too, but its false arm
  // cannot run under the test runner and would sit there uncovered forever.
  window.asastatsDynamic = {
    arc: arc,
    slices: slices,
    palette: palette,
    colorFor: colorFor,
    live: live,
    money: money,
    whole: whole,
    scaleFor: scaleFor,
    chart: chart,
    paint: paint,
    shownLabel: shownLabel,
    toggleKey: toggleKey,
    draw: draw,
    init: init,
    breakdowns: breakdowns,
    toggleBreakdown: toggleBreakdown,
    epochs: epochs,
    redrawAllocation: redrawAllocation,
    redrawLive: redrawLive,
  };
})();
