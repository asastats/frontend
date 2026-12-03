/**
 * @file "By address" table on a bundle page, both address designs (#19): one
 * row per asset, one column per address, and a CSV of it. Loaded on press, one
 * address per request (the "By wallet" endpoint with `?assets=1`). See
 * docs/logbook.md, static/js/byaddress.js.
 */
(function () {
  "use strict";

  /** Guards a second execution against binding a second handler. */
  var BOUND_ATTR = "data-byaddress-bound";

  var MESSAGES = {
    403: gettext("The By address table is part of the Asastatser, Professional and Cluster subscriptions."),
    429: gettext("Too many requests; try again in a minute."),
    error: gettext("Some addresses could not be valued; their columns are empty."),
  };

  /**
   * @param {string} address - a 58-character Algorand address.
   * @returns {string} its NFD name, else its first six and last four characters.
   */
  function label(address) {
    var names = window.asastatsNfdNames || {};
    return names[address] || address.slice(0, 6) + "…" + address.slice(-4);
  }

  /**
   * @param {bigint} amount - base units.
   * @param {number} decimals - the asset's decimals.
   * @returns {string} whole units, no grouping, trailing zeros dropped.
   */
  function units(amount, decimals) {
    var negative = amount < 0n;
    var digits = (negative ? -amount : amount).toString();
    if (decimals > 0) {
      digits = digits.padStart(decimals + 1, "0");
      var whole = digits.slice(0, -decimals);
      var fraction = digits.slice(-decimals).replace(/0+$/, "");
      digits = fraction ? whole + "." + fraction : whole;
    }
    return (negative ? "-" : "") + digits;
  }

  /**
   * @param {string} plain - whole units from `units`.
   * @returns {string} the same with thousands separators.
   */
  function grouped(plain) {
    var parts = plain.split(".");
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return parts.join(".");
  }

  /**
   * Merge the wallets into one row per asset, richest first.
   * @param {Array} wallets - `{address, assets}` per index, holes for failures.
   * @returns {Array} `[{id, unit, name, decimals, amounts: {address: bigint}, value}]`.
   */
  function rows(wallets) {
    var byId = {};
    wallets.forEach(function (wallet) {
      if (!wallet) return;
      wallet.assets.forEach(function (asset) {
        var row = byId[asset.id];
        if (!row) {
          row = byId[asset.id] = {
            id: asset.id,
            unit: asset.unit,
            name: asset.name,
            decimals: asset.decimals,
            amounts: {},
            value: 0,
          };
        }
        var amount = BigInt(asset.amount);
        row.amounts[wallet.address] = (row.amounts[wallet.address] || 0n) + amount;
        row.value += parseFloat(asset.value) || 0;
      });
    });
    return Object.keys(byId)
      .map(function (id) {
        return byId[id];
      })
      .sort(function (left, right) {
        return right.value - left.value || left.id - right.id;
      });
  }

  /**
   * @param {Object} row - one of `rows`.
   * @returns {bigint} the amount over every address.
   */
  function rowTotal(row) {
    return Object.keys(row.amounts).reduce(function (sum, address) {
      return sum + row.amounts[address];
    }, 0n);
  }

  /**
   * @param {string} text - one CSV field.
   * @returns {string} quoted when it must be.
   */
  function field(text) {
    text = String(text);
    return /[",\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  /**
   * @param {Array} wallets - as for `rows`.
   * @returns {string} the table as CSV, amounts in whole units.
   */
  function csv(wallets) {
    var present = wallets.filter(Boolean);
    var lines = [
      ["asset_id", "unit", "name"]
        .concat(present.map(function (wallet) {
          return wallet.address;
        }))
        .concat(["total", "value_algo"]),
    ];
    rows(present).forEach(function (row) {
      lines.push(
        [row.id, row.unit, row.name]
          .concat(present.map(function (wallet) {
            var amount = row.amounts[wallet.address];
            return amount === undefined ? "" : units(amount, row.decimals);
          }))
          .concat([units(rowTotal(row), row.decimals), row.value.toFixed(6)])
      );
    });
    return (
      lines
        .map(function (line) {
          return line.map(field).join(",");
        })
        .join("\n") + "\n"
    );
  }

  /**
   * @param {string} tag - element name.
   * @param {string} text - its text.
   * @param {string} [className] - its classes.
   * @returns {Element}
   */
  function cell(tag, text, className) {
    var node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  /**
   * Draw the table into `target`.
   * @param {Element} target - `.byaddress-table`.
   * @param {Array} wallets - as for `rows`.
   */
  function draw(target, wallets) {
    var present = wallets.filter(Boolean);
    var table = document.createElement("table");
    table.className = "table";
    var head = document.createElement("tr");
    head.appendChild(cell("th", gettext("Asset")));
    present.forEach(function (wallet) {
      var th = cell("th", label(wallet.address), "text-right");
      th.title = wallet.address;
      head.appendChild(th);
    });
    head.appendChild(cell("th", gettext("Total"), "text-right"));
    var thead = document.createElement("thead");
    thead.appendChild(head);
    table.appendChild(thead);

    var body = document.createElement("tbody");
    rows(present).forEach(function (row) {
      var line = document.createElement("tr");
      var name = cell("td", row.unit || row.name || "#" + row.id, "font-medium whitespace-nowrap");
      name.title = "#" + row.id + (row.name ? " " + row.name : "");
      line.appendChild(name);
      present.forEach(function (wallet) {
        var amount = row.amounts[wallet.address];
        line.appendChild(
          cell("td", amount === undefined ? "" : grouped(units(amount, row.decimals)), "num text-right")
        );
      });
      var total = cell("td", grouped(units(rowTotal(row), row.decimals)), "num text-right");
      total.title = Numbers.format(row.value, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ALGO";
      line.appendChild(total);
      body.appendChild(line);
    });
    table.appendChild(body);
    target.textContent = "";
    // a bundle's columns outgrow the panel; scroll them, not the page
    target.style.overflowX = "auto";
    target.appendChild(table);
  }

  /**
   * @param {string} url - the endpoint, ending in the address index's slash.
   * @param {number} index - the address's position in the bundle.
   * @returns {Promise<Object>} `{status, body}`.
   */
  function fetchAddress(url, index) {
    return window
      .fetch(url + index + "/?assets=1", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      })
      .then(function (response) {
        if (!response.ok) return { status: response.status, body: null };
        return response.json().then(function (body) {
          return { status: response.status, body: body };
        });
      })
      .catch(function () {
        return { status: 0, body: null };
      });
  }

  /**
   * Fetch every address, one after another, redrawing as each arrives.
   * @param {Element} box - the `[data-byaddress-url]` element.
   * @returns {Promise}
   */
  function load(box) {
    var url = box.getAttribute("data-byaddress-url").replace(/0\/$/, "");
    var target = box.querySelector(".byaddress-table");
    var note = box.querySelector(".byaddress-note");
    var button = box.querySelector(".byaddress-load");
    var download = box.querySelector(".byaddress-csv");
    var wallets = [];
    var failed = false;
    button.disabled = true;
    note.textContent = gettext("Loading…");

    var step = function (index) {
      return fetchAddress(url, index).then(function (result) {
        if (result.status === 403 || result.status === 429) {
          note.textContent = MESSAGES[result.status];
          button.disabled = result.status === 403;
          return null;
        }
        var body = result.body;
        if (!body) {
          failed = true;
          // without the first answer the count is unknown
          if (index === 0) {
            note.textContent = MESSAGES.error;
            button.disabled = false;
            return null;
          }
        } else {
          wallets[index] = { address: body.address, assets: body.assets || [] };
          draw(target, wallets);
          box.setAttribute("data-byaddress-count", String(body.count));
        }
        var count = Number(box.getAttribute("data-byaddress-count"));
        if (index + 1 < count) return step(index + 1);
        var notes = [];
        if (failed) notes.push(MESSAGES.error);
        if (body && body.total_addresses > body.count) {
          notes.push(
            interpolate(gettext("The first %(count)s addresses of %(total)s."), { count: body.count, total: body.total_addresses }, true)
          );
        }
        note.textContent = notes.join(" ");
        download.hidden = false;
        box.byaddress = wallets;
        return null;
      });
    };
    return step(0);
  }

  /**
   * Save the table as a CSV file.
   * @param {Element} box - the `[data-byaddress-url]` element, after `load`.
   */
  function save(box) {
    var blob = new Blob([csv(box.byaddress || [])], { type: "text/csv" });
    var link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "asastats-by-address.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(link.href);
  }

  function init() {
    var root = document.documentElement;
    if (root.hasAttribute(BOUND_ATTR)) return;
    root.setAttribute(BOUND_ATTR, "");
    document.addEventListener("click", function (event) {
      var button = event.target.closest && event.target.closest(".byaddress-load, .byaddress-csv");
      if (!button) return;
      var box = button.closest("[data-byaddress-url]");
      if (!box) return;
      if (button.classList.contains("byaddress-csv")) save(box);
      else load(box);
    });
  }

  init();

  // The jest suite reads window.ByAddress.
  window.ByAddress = {
    label: label,
    units: units,
    grouped: grouped,
    rows: rows,
    rowTotal: rowTotal,
    csv: csv,
    draw: draw,
    fetchAddress: fetchAddress,
    load: load,
    save: save,
    init: init,
  };
})();
