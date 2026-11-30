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
});
