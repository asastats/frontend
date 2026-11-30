/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/supply.js");

const Supply = window.Supply;

const RESERVE = {
  asset_id: 5,
  decimals: 2,
  total: "1000000.00",
  circulating: "412345.67",
  circulating_share: 41.23,
  method: "reserve",
  reserve: "587000.00",
  burned: "654.33",
};

/** A page with one asset row holding a supply cell, closed. */
function page(withCell = true) {
  document.body.innerHTML =
    '<details id="f5" class="fitem"><summary>X</summary>' +
    (withCell ? '<dd data-supply-asset="5">-</dd>' : "") +
    "</details>" +
    '<details id="x" class="other"><summary>x</summary><dd data-supply-asset="6"></dd></details>';
  return document.querySelector("[data-supply-asset]");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function open(row) {
  row.open = true;
  Supply.onToggle({ target: row });
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("supply.js", () => {
  beforeEach(() => {
    global.fetch = jest.fn(() => answer(RESERVE));
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    Supply.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-supply-bound")).toBe(true);
    spy.mockRestore();
  });

  describe("text and explanation", () => {
    test("shows the figure and its share", () => {
      expect(Supply.text(RESERVE)).toBe("412,345.67 (41.2%)");
    });

    test("explains the reserve method with both balances", () => {
      expect(Supply.explain(RESERVE)).toBe(
        "Total supply minus the reserve address' balance (587,000) and burned " +
          "tokens (654.33), as ARC-62 defines it."
      );
    });

    test("names the ARC-62 app for the arc62 method", () => {
      expect(Supply.explain({ method: "arc62" })).toBe(
        "From the asset's ARC-62 circulating supply app."
      );
    });
  });

  describe("loading", () => {
    test("fills the cell and its tooltip", async () => {
      const cell = page();
      await Supply.load(cell);
      expect(global.fetch).toHaveBeenCalledWith("/api/v2/asas/5/supply/", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      expect(cell.textContent).toBe("412,345.67 (41.2%)");
      expect(cell.title).toContain("reserve address");
      expect(cell.getAttribute("data-supply-state")).toBe("done");
    });

    test.each([
      [404, "unknown"],
      [429, "too many requests, try again in a minute"],
      [503, "unavailable right now"],
    ])("a %i says so and lets the next open ask again", async (status, message) => {
      const cell = page();
      cell.title = "old";
      global.fetch = jest.fn(() => answer({}, status));
      await Supply.load(cell);
      expect(cell.textContent).toBe(message);
      expect(cell.hasAttribute("title")).toBe(false);
      expect(cell.hasAttribute("data-supply-state")).toBe(false);
    });

    test("a network failure is unavailable", async () => {
      const cell = page();
      global.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
      await Supply.load(cell);
      expect(cell.textContent).toBe("unavailable right now");
    });
  });

  describe("events", () => {
    test("opening an asset row loads its supply once", async () => {
      page();
      const row = document.getElementById("f5");
      open(row);
      await flush();
      open(row);
      await flush();
      expect(global.fetch).toHaveBeenCalledTimes(1);
    });

    test("a closing row, another element or a row without a cell load nothing", () => {
      page();
      const row = document.getElementById("f5");
      row.open = false;
      Supply.onToggle({ target: row });
      open(document.getElementById("x"));
      Supply.onToggle({ target: document });
      Supply.onToggle({ target: { open: true } });
      page(false);
      open(document.getElementById("f5"));
      expect(global.fetch).not.toHaveBeenCalled();
    });

    test("the real toggle event reaches the handler", async () => {
      page();
      const row = document.getElementById("f5");
      row.open = true;
      row.dispatchEvent(new Event("toggle"));
      await flush();
      expect(global.fetch).toHaveBeenCalledTimes(1);
    });
  });
});
