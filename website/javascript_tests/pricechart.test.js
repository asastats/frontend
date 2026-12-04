/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/pricechart.js");

const PriceChart = window.PriceChart;

/** A page with one row of each design's shape, closed. */
function page(withChart = true) {
  document.body.innerHTML =
    '<details id="f31566704" class="fitem"><summary>USDC</summary>' +
    (withChart ? '<div class="pricechart" data-asset="31566704"></div>' : "") +
    "</details>" +
    '<details id="x" class="other"><summary>x</summary><div class="pricechart" data-asset="5"></div></details>';
  return document.querySelector(".pricechart");
}

/** Candles at a step of `step` from `t0`, closes as given. */
function candles(closes, step = 3600, t0 = 1_800_000_000, gaps = {}) {
  let t = t0;
  return closes.map((c, index) => {
    t += index ? step * (gaps[index] || 1) : 0;
    return { t, o: c, h: c, l: c, c, n: 1 };
  });
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function setFiat(code, rate) {
  document.body.insertAdjacentHTML(
    "beforeend",
    '<div data-fiat="' + code + '" data-fiat-rate="' + rate + '"></div>'
  );
}

function open(row) {
  row.open = true;
  PriceChart.onToggle({ target: row });
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("pricechart.js", () => {
  beforeEach(() => {
    localStorage.clear();
    global.fetch = jest.fn(() => answer({ candles: candles(Array(100).fill(1).map((v, i) => v + i)) }));
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    PriceChart.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-pricechart-bound")).toBe(true);
    spy.mockRestore();
  });

  describe("currency and quote", () => {
    test("is ALGO without a stored choice, and when ALGO is stored", () => {
      expect(PriceChart.currency()).toBe("ALGO");
      localStorage.setItem("cur", "ALGO");
      expect(PriceChart.currency()).toBe("ALGO");
    });

    test("is the reader's fiat on the fiat side", () => {
      page();
      setFiat("EUR", "0.9");
      localStorage.setItem("cur", "EUR");
      expect(PriceChart.currency()).toBe("EUR");
    });

    test("reads ALGO when storage throws", () => {
      localStorage.setItem("cur", "USD");
      localStorage.getItem.mockImplementationOnce(() => {
        throw new Error("blocked");
      });
      expect(PriceChart.currency()).toBe("ALGO");
      expect(PriceChart.currency()).toBe("USD");
    });

    test("maps currencies to the engine's quotes", () => {
      expect(PriceChart.quoteFor("ALGO", "5")).toEqual({ quote: "algo", unit: "ALGO", factor: 1 });
      expect(PriceChart.quoteFor("ALGO", "0")).toEqual({ quote: "usd", unit: "USD", factor: 1 });
      expect(PriceChart.quoteFor("USD", "5")).toEqual({ quote: "usd", unit: "USD", factor: 1 });
      expect(PriceChart.quoteFor("EUR", "5")).toEqual({ quote: "eur", unit: "EUR", factor: 1 });
      page();
      setFiat("GBP", "0.8");
      expect(PriceChart.quoteFor("GBP", "5")).toEqual({ quote: "usd", unit: "GBP", factor: 0.8 });
    });
  });

  describe("points and paths", () => {
    test("hold the previous close across an empty bucket, never inventing", () => {
      const series = PriceChart.points(candles([1, 2, 4], 10, 100, { 2: 3 }), 10, 2);
      expect(series).toEqual([
        [100, 2],
        [110, 4],
        [140, 4],
        [140, 8],
      ]);
    });

    test("scale into the view box, flat in the middle", () => {
      expect(PriceChart.paths([[0, 1], [10, 3]]).line).toBe("M0.0,76.0L300.0,4.0");
      expect(PriceChart.paths([[0, 2], [10, 2]]).line).toBe("M0.0,40.0L300.0,40.0");
      expect(PriceChart.paths([[5, 1], [5, 2]]).line).toBe("M0.0,76.0L0.0,4.0");
      expect(PriceChart.paths([[0, 1], [10, 3]]).area).toBe("M0.0,76.0L300.0,4.0L300,80L0,80Z");
    });
  });

  describe("loading", () => {
    test("asks for the range and quote, and draws with a summary", async () => {
      const box = page();
      await PriceChart.load(box, "7d");
      expect(fetch).toHaveBeenCalledWith(
        "/api/v2/prices/31566704/chart/?range=7d&quote=algo",
        { credentials: "same-origin", headers: { Accept: "application/json" } }
      );
      expect(box.getAttribute("data-range")).toBe("7d");
      expect(box.getAttribute("data-ccy")).toBe("ALGO");
      expect(box.querySelector("svg").getAttribute("aria-label")).toBe("7D price: 1 to 100 ALGO");
      expect(box.querySelector("svg title").textContent).toBe("7D price: 1 to 100 ALGO");
      expect(box.querySelectorAll("path").length).toBe(2);
      expect(box.querySelector(".text-success").textContent).toBe("+9,900%");
      expect(box.querySelector("p")).toBeNull();
      const pressed = box.querySelector('[aria-pressed="true"]');
      expect(pressed.getAttribute("data-pricechart-range")).toBe("7d");
      expect(pressed.className).toContain("btn-active");
      expect(box.querySelector('[data-pricechart-range="1y"]').className).not.toContain("btn-active");
    });

    test("colours a fall red and no change grey", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({ candles: candles(Array(100).fill(2).map((v, i) => 200 - i)) }));
      await PriceChart.load(box, "7d");
      expect(box.querySelector(".text-error").textContent).toBe("-49.5%");
      fetch.mockImplementationOnce(() => answer({ candles: candles(Array(100).fill(2)) }));
      await PriceChart.load(box, "7d");
      expect(box.querySelector("span.text-base-content\\/60").textContent).toBe("0%");
    });

    test("a zero first price shows no change rather than infinity", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({ candles: candles([0].concat(Array(99).fill(3))) }));
      await PriceChart.load(box, "7d");
      expect(box.textContent).toContain("0%");
    });

    test("calls a thin market thin", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({ candles: candles([1, 2, 3], 86400) }));
      await PriceChart.load(box, "1y");
      expect(box.querySelector("p").textContent).toBe(
        "Thin market: the price changed in 3 of the last 365 days."
      );
    });

    test("calls a thin hourly market thin in hours", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({ candles: candles([1, 2, 3]) }));
      await PriceChart.load(box, "7d");
      expect(box.querySelector("p").textContent).toBe(
        "Thin market: the price changed in 3 of the last 168 hours."
      );
    });

    test("too few changes is a message", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({ candles: candles([1]) }));
      await PriceChart.load(box, "7d");
      expect(box.querySelector("svg")).toBeNull();
      expect(box.textContent).toContain("Not enough price changes");
    });

    test.each([
      [404, "No price history for this asset yet."],
      [429, "Too many chart requests; try again in a minute."],
      [503, "Price history is unavailable right now."],
    ])("status %s is a message", async (status, message) => {
      const box = page();
      fetch.mockImplementationOnce(() => answer({}, status));
      await PriceChart.load(box, "7d");
      expect(box.textContent).toContain(message);
      expect(box.querySelectorAll("[data-pricechart-range]").length).toBe(2);
    });

    test("a network failure is a message", async () => {
      const box = page();
      fetch.mockImplementationOnce(() => Promise.reject(new TypeError("offline")));
      await PriceChart.load(box, "7d");
      expect(box.textContent).toContain("Price history is unavailable right now.");
    });

    test("another fiat is USD at today's rate", async () => {
      const box = page();
      setFiat("GBP", "0.5");
      localStorage.setItem("cur", "GBP");
      await PriceChart.load(box, "7d");
      expect(fetch.mock.calls[0][0]).toContain("quote=usd");
      expect(box.querySelector("svg").getAttribute("aria-label")).toBe("7D price: 0.5 to 50 GBP");
    });
  });

  describe("events", () => {
    test("first open draws; reopening in the same currency does not fetch", async () => {
      const box = page();
      const row = box.closest("details");
      open(row);
      await flush();
      expect(fetch).toHaveBeenCalledTimes(1);
      open(row);
      expect(fetch).toHaveBeenCalledTimes(1);
      localStorage.setItem("cur", "USD");
      open(row);
      await flush();
      expect(fetch).toHaveBeenCalledTimes(2);
      expect(fetch.mock.calls[1][0]).toBe("/api/v2/prices/31566704/chart/?range=7d&quote=usd");
    });

    test("reopening keeps the range chosen", async () => {
      const box = page();
      await PriceChart.load(box, "1y");
      localStorage.setItem("cur", "USD");
      open(box.closest("details"));
      expect(fetch.mock.calls[1][0]).toContain("range=1y");
    });

    test("closing, other rows and rows without a chart are ignored", () => {
      page(false);
      const row = document.querySelector("#f31566704");
      row.open = false;
      PriceChart.onToggle({ target: row });
      open(row);
      open(document.querySelector("#x"));
      PriceChart.onToggle({ target: document });
      expect(fetch).not.toHaveBeenCalled();
    });

    test("a watchlist row draws its chart too", () => {
      document.body.innerHTML =
        '<details class="witem"><summary>X</summary><div class="pricechart" data-asset="7"></div></details>';
      global.fetch = jest.fn(() => answer({ candles: [] }));
      open(document.querySelector("details.witem"));
      expect(fetch.mock.calls[0][0]).toContain("/api/v2/prices/7/chart/");
    });

    test("the real toggle event reaches the handler", async () => {
      const box = page();
      const row = box.closest("details");
      row.open = true;
      row.dispatchEvent(new Event("toggle"));
      await flush();
      expect(fetch).toHaveBeenCalledTimes(1);
    });

    test("a range button loads its range; other clicks do nothing", async () => {
      const box = page();
      await PriceChart.load(box, "7d");
      box.querySelector('[data-pricechart-range="1y"]').click();
      await flush();
      expect(fetch.mock.calls[1][0]).toContain("range=1y");
      document.querySelector("summary").click();
      PriceChart.onClick({ target: document });
      expect(fetch).toHaveBeenCalledTimes(2);
    });

    test("a stray range button outside a chart does nothing", () => {
      document.body.innerHTML = '<button data-pricechart-range="1y"></button>';
      document.querySelector("button").click();
      expect(fetch).not.toHaveBeenCalled();
    });
  });
});
