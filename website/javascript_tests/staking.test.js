/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/staking.js");

const Staking = window.Staking;

const PACT = {
  provider: "Pact",
  name: "Pact farm",
  kind: "farm",
  app_id: 11,
  url: "https://app.pact.fi/farm/11",
};
const REKT = { provider: "X", name: "Odd", kind: "new", app_id: 12, url: "javascript:alert(1)" };

/** A page with one asset row holding a staking cell, closed. */
function page(withCell = true) {
  document.body.innerHTML =
    '<details id="f5" class="fitem"><summary>X</summary>' +
    (withCell ? '<dd data-staking-asset="0">-</dd>' : "") +
    "</details>" +
    '<details id="x" class="other"><summary>x</summary><dd data-staking-asset="6"></dd></details>';
  return document.querySelector("[data-staking-asset]");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function open(row) {
  row.open = true;
  Staking.onToggle({ target: row });
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("staking.js", () => {
  beforeEach(() => {
    global.fetch = jest.fn(() => answer({ asset_id: 0, options: [PACT] }));
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    Staking.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-staking-bound")).toBe(true);
    spy.mockRestore();
  });

  describe("links", () => {
    test("an https option is a new-tab link with its provider and kind", () => {
      const element = Staking.link(PACT);
      expect(element.tagName).toBe("A");
      expect(element.href).toBe("https://app.pact.fi/farm/11");
      expect(element.target).toBe("_blank");
      expect(element.rel).toBe("noopener");
      expect(element.textContent).toBe("Pact farm");
      expect(element.title).toBe("Pact, liquidity token farm, app 11");
    });

    test("any other url is plain text, an unknown kind named as it is", () => {
      const element = Staking.link(REKT);
      expect(element.tagName).toBe("SPAN");
      expect(element.hasAttribute("href")).toBe(false);
      expect(element.title).toBe("X, new, app 12");
      expect(Staking.link({ ...REKT, url: undefined }).tagName).toBe("SPAN");
    });

    test("options are comma separated, none says so", () => {
      const cell = page();
      Staking.fill(cell, [PACT, { ...PACT, name: "Pact farm 2" }]);
      expect(cell.textContent).toBe("Pact farm, Pact farm 2");
      expect(cell.querySelectorAll("a")).toHaveLength(2);
      Staking.fill(cell, []);
      expect(cell.textContent).toBe("none known");
    });
  });

  describe("loading", () => {
    test("fills the cell from the endpoint", async () => {
      const cell = page();
      await Staking.load(cell);
      expect(global.fetch).toHaveBeenCalledWith("/api/v2/asas/0/staking/", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      expect(cell.textContent).toBe("Pact farm");
      expect(cell.getAttribute("data-staking-state")).toBe("done");
    });

    test("an answer without options is none known", async () => {
      const cell = page();
      global.fetch = jest.fn(() => answer({ asset_id: 0 }));
      await Staking.load(cell);
      expect(cell.textContent).toBe("none known");
    });

    test.each([
      [429, "too many requests, try again in a minute"],
      [503, "unavailable right now"],
    ])("a %i says so and lets the next open ask again", async (status, message) => {
      const cell = page();
      global.fetch = jest.fn(() => answer({}, status));
      await Staking.load(cell);
      expect(cell.textContent).toBe(message);
      expect(cell.hasAttribute("data-staking-state")).toBe(false);
    });

    test("a network failure is unavailable", async () => {
      const cell = page();
      global.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
      await Staking.load(cell);
      expect(cell.textContent).toBe("unavailable right now");
    });
  });

  describe("events", () => {
    test("opening an asset row loads its options once", async () => {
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
      Staking.onToggle({ target: row });
      open(document.getElementById("x"));
      Staking.onToggle({ target: document });
      Staking.onToggle({ target: { open: true } });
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

  describe("LP farms", () => {
    /** An asset row with an LP position; `idle` marks LP held in the wallet. */
    function lpPage(idle = true, lp = "9") {
      document.body.innerHTML =
        '<details id="f5" class="fitem"><summary>X</summary>' +
        '<span data-farms-lp="' + lp + '"' + (idle ? " data-farms-idle" : "") +
        '>Open farms: <span data-farms-list>-</span></span>' +
        "</details>" +
        '<details id="f6" class="fitem"><summary>Y</summary>' +
        '<span data-farms-lp="' + lp + '" data-farms-idle>Open farms: <span data-farms-list>-</span></span>' +
        "</details>";
      return document.querySelector("[data-farms-lp]");
    }

    /** Staking answers with `options`, the idle endpoint with `idle`. */
    function routes(options, idle = { body: { farmable: [9] }, status: 200 }) {
      global.fetch = jest.fn((url) =>
        url.indexOf("/staking/idle/") === 0
          ? answer(idle.body, idle.status)
          : answer({ asset_id: 9, options })
      );
    }

    const idleCalls = () => global.fetch.mock.calls.filter(([url]) => url.indexOf("/staking/idle/") === 0);

    beforeEach(() => Staking.reset());

    test("an idle LP with an open farm gets the list and the badge", async () => {
      const cell = lpPage();
      routes([PACT]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(global.fetch).toHaveBeenCalledWith("/api/v2/asas/9/staking/", expect.any(Object));
      expect(global.fetch).toHaveBeenCalledWith("/staking/idle/?lp=9", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      expect(cell.querySelector("[data-farms-list]").textContent).toBe("Pact farm");
      const badge = cell.querySelector(".farms-idle");
      expect(badge.textContent).toBe("idle");
      expect(badge.className).toBe("farms-idle badge badge-xs badge-warning");
      expect(cell.textContent).toBe("idle Open farms: Pact farm");
      expect(cell.getAttribute("data-farms-state")).toBe("done");
    });

    test("the second row of the same LP reuses the options", async () => {
      lpPage();
      routes([PACT]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      await Staking.onToggle({ target: Object.assign(document.getElementById("f6"), { open: true }) });
      const stakingCalls = global.fetch.mock.calls.filter(([url]) => url.indexOf("/api/") === 0);
      expect(stakingCalls).toHaveLength(1);
      expect(document.querySelectorAll(".farms-idle")).toHaveLength(2);
    });

    test("reopening asks nothing again, and a badge is never doubled", async () => {
      const cell = lpPage();
      routes([PACT]);
      const row = Object.assign(document.getElementById("f5"), { open: true });
      await Staking.onToggle({ target: row });
      expect(Staking.onToggle({ target: row })).toBeUndefined();
      await Staking.markIdle([cell]);
      expect(cell.querySelectorAll(".farms-idle")).toHaveLength(1);
    });

    test("no farm: none, no idle request", async () => {
      const cell = lpPage();
      routes([]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(cell.textContent).toBe("Open farms: none");
      expect(idleCalls()).toHaveLength(0);
    });

    test("all staked: the list without a badge or idle request", async () => {
      const cell = lpPage(false);
      routes([PACT]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(cell.textContent).toBe("Open farms: Pact farm");
      expect(idleCalls()).toHaveLength(0);
    });

    test("an anonymous reader is refused once, then never asked again", async () => {
      const cell = lpPage();
      routes([PACT], { body: { error: "account" }, status: 403 });
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      await Staking.onToggle({ target: Object.assign(document.getElementById("f6"), { open: true }) });
      expect(idleCalls()).toHaveLength(1);
      expect(cell.querySelector(".farms-idle")).toBeNull();
      expect(cell.textContent).toBe("Open farms: Pact farm");
    });

    test("an id the endpoint does not confirm gets no badge", async () => {
      const cell = lpPage();
      routes([PACT], { body: {}, status: 200 });
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(cell.querySelector(".farms-idle")).toBeNull();
    });

    test("a 503 from the idle endpoint keeps asking later; offline is quiet", async () => {
      const cell = lpPage();
      routes([PACT], { body: {}, status: 503 });
      await Staking.markIdle([cell]);
      await Staking.markIdle([cell]);
      expect(idleCalls()).toHaveLength(2);
      global.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
      await Staking.markIdle([cell]);
      expect(cell.querySelector(".farms-idle")).toBeNull();
    });

    /** A position with staked farm lines beside its farms line. */
    function endedPage(lines) {
      document.body.innerHTML =
        '<details id="f5" class="fitem"><summary>X</summary><div>' +
        lines.map((name) => '<span data-farm-line="' + name + '">' + name + " 100.00%</span>").join("") +
        '<span data-farms-lp="9">Open farms: <span data-farms-list>-</span></span>' +
        "</div></details>";
      return document.querySelector("[data-farms-lp]");
    }

    const ended = () => Array.from(document.querySelectorAll(".farms-ended")).map((b) => b.parentNode.getAttribute("data-farm-line"));

    test("a staked Pact farm with no open Pact farm is ended", async () => {
      endedPage(["Pact farm"]);
      routes([]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      const badge = document.querySelector(".farms-ended");
      expect(badge.className).toBe("farms-ended badge badge-xs badge-warning");
      expect(badge.textContent).toBe("ended");
      expect(badge.parentNode.textContent).toBe("Pact farm 100.00% ended");
    });

    test("an open farm of the same name keeps the line plain", async () => {
      endedPage(["Pact farm"]);
      routes([PACT]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(ended()).toEqual([]);
    });

    test("only names the index covers in full are judged", async () => {
      endedPage(["Humble farm", "CompX LP staking", "Alpha Arcade stake", "CyberSkulls LP staking"]);
      routes([]);
      await Staking.onToggle({ target: Object.assign(document.getElementById("f5"), { open: true }) });
      expect(ended()).toEqual(["Alpha Arcade stake", "CyberSkulls LP staking"]);
    });

    test("an ended badge is never doubled, and a detached cell is quiet", () => {
      const cell = endedPage(["Pact farm"]);
      Staking.markEnded(cell, []);
      Staking.markEnded(cell, []);
      expect(ended()).toEqual(["Pact farm"]);
      Staking.markEnded(document.createElement("span"), []);
    });

    test("one request names each LP once", async () => {
      routes([PACT]);
      lpPage();
      const cells = Array.from(document.querySelectorAll("[data-farms-lp]"));
      await Staking.markIdle(cells);
      expect(idleCalls()[0][0]).toBe("/staking/idle/?lp=9");
      await Staking.markIdle([]);
      expect(idleCalls()).toHaveLength(1);
    });

    test.each([
      [429, "too many requests, try again in a minute"],
      [503, "unavailable right now"],
    ])("a %i on the options says so and the next open asks again", async (status, message) => {
      const cell = lpPage();
      global.fetch = jest.fn(() => answer({}, status));
      const row = Object.assign(document.getElementById("f5"), { open: true });
      await Staking.onToggle({ target: row });
      expect(cell.querySelector("[data-farms-list]").textContent).toBe(message);
      expect(cell.hasAttribute("data-farms-state")).toBe(false);
      await Staking.onToggle({ target: row });
      expect(global.fetch).toHaveBeenCalledTimes(2);
    });

    test("a cell without a list is filled itself", async () => {
      document.body.innerHTML = '<span data-farms-lp="9"></span>';
      routes([PACT]);
      const cell = document.querySelector("[data-farms-lp]");
      expect(await Staking.loadFarms(cell)).toBe(true);
      expect(cell.textContent).toBe("Pact farm");
    });
  });
});

