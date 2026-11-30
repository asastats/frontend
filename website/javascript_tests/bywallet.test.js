/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/bywallet.js");

const ByWallet = window.asastatsByWallet;

const A1 = "A".repeat(54) + "WXYZ";
const A2 = "B".repeat(58);

function page(layout = "dynamic") {
  document.body.innerHTML =
    '<div data-bywallet-url="/' + "C".repeat(40) + '/wallets/0/" data-bywallet-layout="' +
    layout + '" data-subscriptions-url="/subscriptions/">' +
    '<button type="button" class="bywallet-load">By wallet</button>' +
    '<div class="bywallet-chart"></div><p class="bywallet-note"></p></div>' +
    '<div id="charts-grid"></div>';
  return document.querySelector("[data-bywallet-url]");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function wallet(index, address, total, count = 2, totalAddresses = count) {
  return { index, count, total_addresses: totalAddresses, address, total };
}

/** A Chart.js stand-in: records its config and tracks per-item visibility. */
function fakeChart() {
  const charts = [];
  const Chart = jest.fn(function (ctx, config) {
    this.config = config;
    this.data = config.data;
    this.options = config.options;
    this.hidden = {};
    this.getDataVisibility = (index) => !this.hidden[index];
    this.toggleDataVisibility = (index) => {
      this.hidden[index] = !this.hidden[index];
    };
    this.update = jest.fn();
    this.destroy = jest.fn();
    charts.push(this);
  });
  Chart.getChart = jest.fn(() => charts[charts.length - 1]);
  Chart.charts = charts;
  return Chart;
}

describe("bywallet.js", () => {
  beforeEach(() => {
    HTMLCanvasElement.prototype.getContext = jest.fn(() => ({}));
    window.asastatsDynamic = {
      chart: jest.fn((title, parts) => {
        if (!parts.length) return null;
        const element = document.createElement("div");
        element.className = "chart";
        element.textContent = title + ":" + parts.map((p) => p.label + "=" + p.value).join(",");
        return element;
      }),
    };
    window.Chart = fakeChart();
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete window.fetch;
    delete window.asastatsDynamic;
    delete window.Chart;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    ByWallet.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-bywallet-bound")).toBe(true);
    spy.mockRestore();
  });

  test("colours differ per wallet and labels are short", () => {
    expect(ByWallet.color(0)).toBe("hsl(0, 55%, 55%)");
    expect(ByWallet.color(1)).toBe("hsl(138, 55%, 55%)");
    expect(ByWallet.shortAddress(A1)).toBe("AAAAAA…WXYZ");
  });

  test("parts use the NFD name when the page has one", () => {
    window.asastatsNfdNames = { [A1]: "one.algo" };
    expect(ByWallet.parts([{ address: A1, total: "1" }])[0].label).toBe("one.algo");
    delete window.asastatsNfdNames;
  });

  test("parts skip holes and read totals as numbers", () => {
    const wallets = [];
    wallets[1] = { address: A1, total: "1.5" };
    wallets[2] = { address: A2, total: "x" };
    expect(ByWallet.parts(wallets)).toEqual([
      { label: "AAAAAA…WXYZ", value: 1.5, color: ByWallet.color(1), id: A1 },
      { label: "BBBBBB…BBBB", value: 0, color: ByWallet.color(2), id: A2 },
    ]);
  });

  describe("dynamic drawing", () => {
    function grid() {
      document.body.insertAdjacentHTML("beforeend", '<div id="charts-grid"><div data-chart="ratiochart"></div></div>');
      return document.getElementById("charts-grid");
    }

    test("adds the dynamic chart to the grid, then replaces it", () => {
      const target = grid();
      ByWallet.drawDynamic(target, [{ label: "a", value: 2, color: "red" }]);
      expect(window.asastatsDynamic.chart).toHaveBeenCalledWith("By wallet", expect.any(Array), 1);
      ByWallet.drawDynamic(target, [{ label: "a", value: 3, color: "red" }]);
      const drawn = target.querySelectorAll('[data-chart="bywallet"]');
      expect(drawn.length).toBe(1);
      expect(drawn[0].textContent).toBe("By wallet:a=3");
      expect(target.querySelector('[data-chart="ratiochart"]')).not.toBeNull();
    });

    test("takes its chart out when there is nothing to draw", () => {
      const target = grid();
      ByWallet.drawDynamic(target, []);
      ByWallet.drawDynamic(target, [{ label: "a", value: 2, color: "red" }]);
      ByWallet.drawDynamic(target, []);
      expect(target.querySelector('[data-chart="bywallet"]')).toBeNull();
      expect(target.children.length).toBe(1);
    });
  });

  describe("classic drawing", () => {
    test("draws a doughnut titled with the sum, negative values drawn as none", () => {
      const target = page("classic").querySelector(".bywallet-chart");
      ByWallet.drawClassic(target, [
        { label: "a", value: 1234.5, color: "red" },
        { label: "b", value: -1, color: "blue" },
      ]);
      const chart = window.Chart.charts[0];
      expect(chart.config.type).toBe("doughnut");
      expect(chart.data.labels).toEqual(["a", "b"]);
      expect(chart.data.datasets[0].data).toEqual([1234.5, 0]);
      expect(chart.data.datasets[0].backgroundColor).toEqual(["red", "blue"]);
      expect(chart.options.plugins.title.text).toBe("1,234.50 ALGO");
      expect(target.querySelector("canvas").getAttribute("aria-label")).toBe("By wallet");
      // in `.canvas`, as the other classic charts, so it keeps their size
      expect(target.querySelector(".canvas > canvas")).not.toBeNull();
    });

    test("crossing a wallet out of the legend takes it off the total", () => {
      const target = page("classic").querySelector(".bywallet-chart");
      ByWallet.drawClassic(target, [
        { label: "a", value: 1, color: "red" },
        { label: "b", value: 2, color: "blue" },
      ]);
      const chart = window.Chart.charts[0];
      chart.options.plugins.legend.onClick({}, { index: 1 }, { chart });
      expect(chart.options.plugins.title.text).toBe("1.00 ALGO");
      expect(chart.update).toHaveBeenCalledTimes(2);
      expect(ByWallet.classicTitle(chart)).toBe("1.00 ALGO");
    });

    test("a redraw destroys the chart it replaces", () => {
      const target = page("classic").querySelector(".bywallet-chart");
      ByWallet.drawClassic(target, [{ label: "a", value: 1, color: "red" }]);
      const first = window.Chart.charts[0];
      ByWallet.drawClassic(target, []);
      expect(first.destroy).toHaveBeenCalled();
      expect(target.querySelector("canvas")).toBeNull();
    });

    test("a canvas with no chart on it is simply replaced", () => {
      const target = page("classic").querySelector(".bywallet-chart");
      target.innerHTML = "<canvas></canvas>";
      window.Chart.getChart.mockReturnValueOnce(undefined);
      ByWallet.drawClassic(target, [{ label: "a", value: 1, color: "red" }]);
      expect(target.querySelectorAll("canvas").length).toBe(1);
    });
  });

  describe("fetching", () => {
    test("asks for one index, same origin, as JSON", async () => {
      window.fetch = jest.fn(() => answer({ total: "1" }));
      expect(await ByWallet.fetchWallet("/x/wallets/", 3)).toEqual({ status: 200, body: { total: "1" } });
      expect(window.fetch).toHaveBeenCalledWith("/x/wallets/3/", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
    });

    test("an error status has no body", async () => {
      window.fetch = jest.fn(() => answer(null, 503));
      expect(await ByWallet.fetchWallet("/x/", 0)).toEqual({ status: 503, body: null });
    });

    test("a network failure is status 0", async () => {
      window.fetch = jest.fn(() => Promise.reject(new Error("offline")));
      expect(await ByWallet.fetchWallet("/x/", 0)).toEqual({ status: 0, body: null });
    });
  });

  describe("loading", () => {
    test("loads every wallet in turn and draws them", async () => {
      const box = page();
      window.fetch = jest
        .fn()
        .mockImplementationOnce(() => answer(wallet(0, A1, "3")))
        .mockImplementationOnce(() => answer(wallet(1, A2, "1")));
      await ByWallet.load(box);
      expect(window.fetch.mock.calls.map((call) => call[0])).toEqual([
        "/" + "C".repeat(40) + "/wallets/0/",
        "/" + "C".repeat(40) + "/wallets/1/",
      ]);
      expect(document.getElementById("charts-grid").textContent).toBe(
        "By wallet:AAAAAA…WXYZ=3,BBBBBB…BBBB=1"
      );
      expect(box.querySelector(".bywallet-note").textContent).toMatch(/^Each wallet is valued on its own/);
      expect(box.querySelector(".bywallet-load").hidden).toBe(true);
    });

    test("draws the classic chart on the classic design", async () => {
      const box = page("classic");
      window.fetch = jest.fn(() => answer(wallet(0, A1, "3", 1)));
      await ByWallet.load(box);
      expect(window.Chart.charts.length).toBe(1);
    });

    test("counts the wallets that failed and says when the bundle is capped", async () => {
      const box = page();
      window.fetch = jest
        .fn()
        .mockImplementationOnce(() => answer(wallet(0, A1, "3", 2, 60)))
        .mockImplementationOnce(() => answer(null, 503));
      await ByWallet.load(box);
      const note = box.querySelector(".bywallet-note").textContent;
      expect(note).toContain("1 could not be valued.");
      expect(note).toContain("The first 2 of 60 addresses.");
    });

    test("below the tier, says so and links the subscriptions", async () => {
      const box = page();
      window.fetch = jest.fn(() => answer(null, 403));
      await ByWallet.load(box);
      const note = box.querySelector(".bywallet-note");
      expect(note.textContent).toContain("Asastatser");
      expect(note.querySelector("a").getAttribute("href")).toBe("/subscriptions/");
      expect(box.querySelector(".bywallet-load").disabled).toBe(true);
    });

    test("throttled, says so and lets the reader try again", async () => {
      const box = page();
      window.fetch = jest.fn(() => answer(null, 429));
      await ByWallet.load(box);
      expect(box.querySelector(".bywallet-note").textContent).toContain("try again");
      expect(box.querySelector(".bywallet-note a")).toBeNull();
      expect(box.querySelector(".bywallet-load").disabled).toBe(false);
    });

    test("a failed first wallet stops with an error and re-enables the button", async () => {
      const box = page();
      window.fetch = jest.fn(() => answer(null, 503));
      await ByWallet.load(box);
      expect(box.querySelector(".bywallet-note").textContent).toBe("Wallet values are unavailable right now.");
      expect(box.querySelector(".bywallet-load").disabled).toBe(false);
      expect(window.fetch).toHaveBeenCalledTimes(1);
    });
  });

  describe("the button", () => {
    const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

    test("a press loads the wallets", async () => {
      const box = page();
      window.fetch = jest.fn(() => answer(wallet(0, A1, "3", 1)));
      box.querySelector(".bywallet-load").click();
      await flush();
      await flush();
      expect(window.fetch).toHaveBeenCalledTimes(1);
    });

    test("a disabled button, a stray button and other clicks do nothing", () => {
      const box = page();
      window.fetch = jest.fn(() => answer(null, 403));
      const button = box.querySelector(".bywallet-load");
      button.disabled = true;
      button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
      document.body.insertAdjacentHTML("beforeend", '<button class="bywallet-load" id="stray"></button>');
      document.getElementById("stray").click();
      box.querySelector(".bywallet-note").click();
      document.dispatchEvent(new MouseEvent("click"));
      expect(window.fetch).not.toHaveBeenCalled();
    });
  });
});
