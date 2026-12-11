/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/fiat.js");
require("../static/js/pricechart.js");
require("../static/js/watchlist.js");

const Watchlist = window.Watchlist;

const ROW =
  '<template id="watchlist-row"><details class="witem"><summary>' +
  "<span data-watch-unit></span><span data-watch-name></span>" +
  "<span data-watch-price></span><span data-watch-change></span></summary>" +
  '<div class="pricechart" data-watch-chart></div>' +
  "<button hidden data-watch-alert>Alert me</button><button data-watch-remove>Remove</button>" +
  "</details></template>";
const MATCH =
  '<template id="watchlist-match"><li><button data-watch-add>' +
  "<span data-watch-unit></span><span data-watch-name></span></button></li></template>";

/** The section as `snippets/watchlist.html` serves it. */
function page({ always = false, alerts = false } = {}) {
  document.body.innerHTML =
    (alerts
      ? '<div id="id-alerts"><button class="id-alerts-open" hx-get="/widgets/alerts/BUNDLE">Alerts</button></div>' +
        '<div id="id-alerts-modal-slot"></div>'
      : "") +
    '<section id="watchlist" hidden data-watchlist="/watchlist/assets/"' +
    ' data-watchlist-remove="/watchlist/remove/" data-watchlist-search="/watchlist/search/"' +
    (always ? " data-watchlist-page" : "") +
    "><h2>Watchlist <span data-watchlist-count></span></h2>" +
    '<input data-watchlist-query><ul hidden data-watchlist-matches></ul>' +
    "<p data-watchlist-note></p><div data-watchlist-rows></div>" +
    ROW +
    MATCH +
    "</section>";
  return document.getElementById("watchlist");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

const USDC = { id: 31566704, unit: "USDC", name: "USDC", price: 4.25, change: 1.5 };
const LISTED = { signed_in: true, assets: [USDC], size: 10, quote: "algo", csrf: "tok" };

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("watchlist.js", () => {
  beforeEach(() => {
    localStorage.clear();
    Watchlist.reset();
    global.fetch = jest.fn(() => answer(LISTED));
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
    delete window.htmx;
    jest.useRealTimers();
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    Watchlist.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-watchlist-bound")).toBe(true);
    spy.mockRestore();
  });

  test("the reader's currency: ALGO, a quoted fiat, another fiat at today's rate", () => {
    expect(Watchlist.quoted()).toEqual({ quote: "algo", unit: "ALGO", factor: 1 });
    document.body.innerHTML = '<span data-fiat="GBP" data-fiat-rate="0.8"></span>';
    localStorage.setItem("cur", "GBP");
    expect(Watchlist.quoted()).toEqual({ quote: "usd", unit: "GBP", factor: 0.8 });
    const chart = window.PriceChart;
    delete window.PriceChart;
    expect(Watchlist.quoted()).toEqual({ quote: "algo", unit: "ALGO", factor: 1 });
    window.PriceChart = chart;
  });

  describe("load", () => {
    test("a signed-in reader sees the priced rows and the count", async () => {
      const section = page();
      await Watchlist.load(section);
      expect(fetch).toHaveBeenCalledWith("/watchlist/assets/?quote=algo", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      expect(section.hidden).toBe(false);
      const row = section.querySelector("details.witem");
      expect(row.getAttribute("data-watch-id")).toBe("31566704");
      expect(row.querySelector("[data-watch-unit]").textContent).toBe("USDC");
      expect(row.querySelector("[data-watch-name]").textContent).toBe("USDC #31566704");
      expect(row.querySelector("[data-watch-price]").textContent).toBe("4.25 ALGO");
      const change = row.querySelector("[data-watch-change]");
      expect(change.textContent).toBe("+1.50%");
      expect(change.className).toBe("text-success");
      expect(row.querySelector(".pricechart").getAttribute("data-asset")).toBe("31566704");
      expect(row.querySelector("[data-watch-alert]").hidden).toBe(true);
      expect(section.querySelector("[data-watchlist-count]").textContent).toBe("(1 of 10)");
      expect(section.querySelector("[data-watchlist-note]").textContent).toBe("");
    });

    test("the count is translated", async () => {
      const section = page();
      const english = global.gettext;
      global.gettext = (msgid) => msgid.replace(" of ", " od ");
      await Watchlist.load(section);
      global.gettext = english;
      expect(section.querySelector("[data-watchlist-count]").textContent).toBe("(1 od 10)");
    });

    test("a fall, no move, no price and no unit or name", async () => {
      const section = page();
      fetch.mockImplementation(() =>
        answer({
          ...LISTED,
          assets: [
            { id: 1, unit: "A", name: "", price: 2, change: -3 },
            { id: 2, unit: "B", name: "B", price: 2, change: 0 },
            { id: 3, unit: "", name: "", price: null, change: null },
          ],
        })
      );
      await Watchlist.load(section);
      const rows = section.querySelectorAll("details.witem");
      expect(rows[0].querySelector("[data-watch-change]").className).toBe("text-error");
      expect(rows[0].querySelector("[data-watch-name]").textContent).toBe("#1");
      expect(rows[1].querySelector("[data-watch-change]").textContent).toBe("0.00%");
      expect(rows[1].querySelector("[data-watch-change]").className).toBe("");
      expect(rows[2].querySelector("[data-watch-unit]").textContent).toBe("#3");
      expect(rows[2].querySelector("[data-watch-price]").textContent).toBe("no price");
      expect(rows[2].querySelector("[data-watch-change]").textContent).toBe("");
      expect(rows[2].querySelector(".pricechart")).toBeNull();
    });

    test("an empty list says how to add", async () => {
      const section = page();
      fetch.mockImplementation(() => answer({ ...LISTED, assets: [] }));
      await Watchlist.load(section);
      expect(section.querySelector("[data-watchlist-note]").textContent).toMatch(/^Nothing watched yet/);
    });

    test("an anonymous reader leaves the section hidden", async () => {
      const section = page();
      fetch.mockImplementation(() => answer({ signed_in: false }));
      await Watchlist.load(section);
      expect(section.hidden).toBe(true);
      expect(Watchlist.state()).toBeNull();
    });

    test("a failure hides it on an address page and says so on the profile page", async () => {
      let section = page();
      fetch.mockImplementation(() => answer({ error: "unavailable" }, 503));
      await Watchlist.load(section);
      expect(section.hidden).toBe(true);
      section = page({ always: true });
      await Watchlist.load(section);
      expect(section.hidden).toBe(false);
      expect(section.querySelector("[data-watchlist-note]").textContent).toBe(
        "The watchlist is unavailable right now."
      );
      fetch.mockImplementation(() => answer({ error: "throttled" }, 429));
      await Watchlist.load(section);
      expect(section.querySelector("[data-watchlist-note]").textContent).toMatch(/^Too many/);
    });

    test("an answer that is not JSON is a failure", async () => {
      const section = page({ always: true });
      fetch.mockImplementation(() =>
        Promise.resolve({ ok: false, status: 502, json: () => Promise.reject(new SyntaxError("html")) })
      );
      await Watchlist.load(section);
      expect(section.querySelector("[data-watchlist-note]").textContent).toBe(
        "The watchlist is unavailable right now."
      );
    });

    test("the page's alerts button shows Alert me", async () => {
      const section = page({ alerts: true });
      await Watchlist.load(section);
      expect(section.querySelector("[data-watch-alert]").hidden).toBe(false);
    });
  });

  describe("changes", () => {
    test("Remove posts the id with the token, then reloads", async () => {
      const section = page();
      await Watchlist.load(section);
      fetch.mockClear();
      section.querySelector("[data-watch-remove]").click();
      await flush();
      await flush();
      expect(fetch.mock.calls[0]).toEqual([
        "/watchlist/remove/",
        {
          method: "POST",
          credentials: "same-origin",
          headers: { Accept: "application/json", "Content-Type": "application/json", "X-CSRFToken": "tok" },
          body: JSON.stringify({ asset_id: 31566704 }),
        },
      ]);
      expect(fetch.mock.calls[1][0]).toBe("/watchlist/assets/?quote=algo");
    });

    test("a full list and an unknown asset are named; other failures are generic", async () => {
      const section = page();
      await Watchlist.load(section);
      fetch.mockImplementation(() => answer({ error: "limit", size: 10 }, 409));
      await Watchlist.change("/watchlist/assets/", "5");
      const text = () => section.querySelector("[data-watchlist-note]").textContent;
      expect(text()).toMatch(/full/);
      fetch.mockImplementation(() => answer({ error: "unknown" }, 404));
      await Watchlist.change("/watchlist/assets/", "5");
      expect(text()).toBe("No such asset.");
      fetch.mockImplementation(() => answer({ error: "asset" }, 400));
      await Watchlist.change("/watchlist/assets/", "5");
      expect(text()).toBe("The watchlist is unavailable right now.");
    });
  });

  describe("search", () => {
    test("typing waits, then lists matches; choosing one adds it", async () => {
      jest.useFakeTimers();
      const section = page();
      await Watchlist.load(section);
      const input = section.querySelector("[data-watchlist-query]");
      input.value = " usd ";
      fetch.mockImplementation(() =>
        answer({ assets: [{ id: 31566704, unit: "USDC", name: "USDC", verified: true }, { id: 7, unit: "", name: "" }] })
      );
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("input", { bubbles: true }));
      jest.advanceTimersByTime(300);
      jest.useRealTimers();
      await flush();
      expect(fetch).toHaveBeenLastCalledWith("/watchlist/search/?q=usd", expect.any(Object));
      const list = section.querySelector("[data-watchlist-matches]");
      expect(list.hidden).toBe(false);
      const buttons = list.querySelectorAll("[data-watch-add]");
      expect(buttons[0].textContent).toBe("USDCUSDC #31566704");
      expect(buttons[1].textContent).toBe("#7#7");
      fetch.mockImplementation(() => answer(LISTED));
      buttons[1].querySelector("[data-watch-name]").click();
      await flush();
      expect(fetch.mock.calls.at(-2)[0]).toBe("/watchlist/assets/");
      expect(JSON.parse(fetch.mock.calls.at(-2)[1].body)).toEqual({ asset_id: 7 });
      expect(input.value).toBe("");
      expect(list.hidden).toBe(true);
    });

    /** Holds each search's answer until `release[query]()`. */
    function heldSearches() {
      const release = {};
      fetch.mockImplementation((url) => {
        const query = new URL(url, "http://x").searchParams.get("q");
        if (query === null) return answer(LISTED);
        return new Promise((resolve) => {
          release[query] = (status = 200) => {
            resolve(answer({ assets: [{ id: query.length, unit: query, name: "" }] }, status));
            return flush();
          };
        });
      });
      return release;
    }

    test("only the last search's answer is listed, whatever order they come in", async () => {
      const section = page();
      await Watchlist.load(section);
      const release = heldSearches();
      const input = section.querySelector("[data-watchlist-query]");
      ["u", "us", "usd"].forEach((query) => {
        input.value = query;
        Watchlist.search();
      });
      await release.usd();
      await release.us();
      await release.u(503);
      const units = [...section.querySelectorAll("[data-watchlist-matches] [data-watch-unit]")];
      expect(units.map((unit) => unit.textContent)).toEqual(["usd"]);
      expect(section.querySelector("[data-watchlist-note]").textContent).toBe("");
    });

    test("an answer after the box is emptied or a match is chosen does not reopen the list", async () => {
      const section = page();
      await Watchlist.load(section);
      const release = heldSearches();
      const input = section.querySelector("[data-watchlist-query]");
      const list = section.querySelector("[data-watchlist-matches]");
      input.value = "u";
      Watchlist.search();
      input.value = "";
      Watchlist.search();
      await release.u();
      expect(list.hidden).toBe(true);
      input.value = "us";
      Watchlist.search();
      await release.us();
      input.value = "usd";
      const button = list.querySelector("[data-watch-add]");
      Watchlist.search();
      list.appendChild(button.closest("li"));
      button.click();
      await release.usd();
      expect(list.hidden).toBe(true);
    });

    test("an empty query asks nothing; no match and failures are said", async () => {
      const section = page();
      await Watchlist.load(section);
      fetch.mockClear();
      expect(Watchlist.search()).toBeUndefined();
      expect(fetch).not.toHaveBeenCalled();
      section.querySelector("[data-watchlist-query]").value = "zz";
      fetch.mockImplementation(() => answer({ assets: [] }));
      await Watchlist.search();
      const text = () => section.querySelector("[data-watchlist-note]").textContent;
      expect(text()).toBe("No such asset.");
      expect(section.querySelector("[data-watchlist-matches]").hidden).toBe(true);
      fetch.mockImplementation(() => answer({ error: "throttled" }, 429));
      await Watchlist.search();
      expect(text()).toMatch(/^Too many/);
      fetch.mockImplementation(() => answer({ error: "unavailable" }, 503));
      await Watchlist.search();
      expect(text()).toBe("The watchlist is unavailable right now.");
    });

    test("input elsewhere, or before the list loads, is ignored", () => {
      jest.useFakeTimers();
      page();
      Watchlist.onInput({ target: document.body });
      Watchlist.onInput({ target: {} });
      jest.advanceTimersByTime(300);
      expect(fetch).not.toHaveBeenCalled();
    });
  });

  describe("alerts", () => {
    test("Alert me opens the page's alerts modal with a price rule for the asset", async () => {
      const section = page({ alerts: true });
      window.htmx = { ajax: jest.fn() };
      await Watchlist.load(section);
      section.querySelector("[data-watch-alert]").click();
      expect(window.htmx.ajax).toHaveBeenCalledWith(
        "GET",
        "/widgets/alerts/BUNDLE?asset_id=31566704&asset_unit=USDC",
        { target: "#id-alerts-modal-slot", swap: "innerHTML" }
      );
    });

    test("without alerts or htmx nothing happens", () => {
      page();
      Watchlist.openAlert("1", "A");
      page({ alerts: true });
      Watchlist.openAlert("1", "A");
      expect(window.htmx).toBeUndefined();
    });
  });

  describe("clicks", () => {
    test("before the list loads, clicks are ignored", () => {
      page();
      Watchlist.onClick({ target: document.body });
      expect(fetch).not.toHaveBeenCalled();
    });

    test("a currency switch elsewhere reprices; the same currency does not", async () => {
      const section = page();
      await Watchlist.load(section);
      fetch.mockClear();
      document.body.click();
      await flush();
      expect(fetch).not.toHaveBeenCalled();
      document.body.insertAdjacentHTML("beforeend", '<span data-fiat="USD" data-fiat-rate="1"></span>');
      localStorage.setItem("cur", "USD");
      Watchlist.onClick({ target: document.createTextNode("x") });
      await flush();
      expect(fetch).toHaveBeenCalledWith("/watchlist/assets/?quote=usd", expect.any(Object));
    });

    test("opening a row draws its price chart and asks the watchlist nothing", async () => {
      const section = page();
      await Watchlist.load(section);
      fetch.mockClear();
      section.querySelector("[data-watch-price]").click();
      await flush();
      expect(fetch.mock.calls.map(([url]) => url)).toEqual([
        "/api/v2/prices/31566704/chart/?range=7d&quote=algo",
      ]);
    });
  });

  test("init loads a section on the page", async () => {
    document.documentElement.removeAttribute("data-watchlist-bound");
    page();
    Watchlist.init();
    await flush();
    expect(fetch).toHaveBeenCalledWith("/watchlist/assets/?quote=algo", expect.any(Object));
  });
});
