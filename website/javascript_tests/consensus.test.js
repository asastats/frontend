/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/consensus.js");

const Consensus = window.Consensus;

const A = "EP2YRTCL3SAA7HYG7KKWUC6ZH36SLYIKOX4FORKXZLUUQASP5JDJP4UU5A";
const ONLINE = {
  address: A,
  online: true,
  eligible: true,
  first_valid: 67101215,
  last_valid: 68101215,
  last_proposed: 67450569,
  round: 67450737,
  stake_share: 0.840775,
  proposals: { count: 8284, capped: false, days: 30 },
};
const OFFLINE = { address: "B".repeat(58), online: false };

function page(withCell = true) {
  document.body.innerHTML =
    '<details id="f0" class="fitem"><summary>ALGO</summary>' +
    (withCell ? '<dd data-consensus-url="/consensus/' + A + '/">-</dd>' : "") +
    "</details>" +
    '<details id="x" class="other"><summary>x</summary><dd data-consensus-url="/c/"></dd></details>';
  return document.querySelector("[data-consensus-url]");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function open(row) {
  row.open = true;
  Consensus.onToggle({ target: row });
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("consensus.js", () => {
  beforeEach(() => {
    global.fetch = jest.fn(() => answer({ accounts: [ONLINE], signed_in: true }));
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    Consensus.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-consensus-bound")).toBe(true);
    spy.mockRestore();
  });

  describe("describe", () => {
    test("an eligible signed-in account says everything", () => {
      expect(Consensus.describe(ONLINE, true)).toBe(
        "online, earns rewards, key valid ~21 days (to round 68,101,215), 0.84% of online stake, " +
          "last proposed round 67,450,569, 8,284 blocks proposed in 30 days"
      );
    });

    test("anonymous readers are asked to sign in for the blocks", () => {
      expect(Consensus.describe(ONLINE, false)).toMatch(/, sign in to see blocks proposed$/);
    });

    test("capped, missing and unavailable counts", () => {
      const capped = { ...ONLINE, proposals: { count: 10000, capped: true, days: 30 } };
      expect(Consensus.describe(capped, true)).toMatch(/10,000\+ blocks proposed in 30 days$/);
      expect(Consensus.describe({ ...ONLINE, proposals: null }, true)).toMatch(/blocks proposed unavailable$/);
    });

    test("not eligible, tiny share, no proposals yet, one day left", () => {
      const account = {
        online: true,
        eligible: false,
        last_valid: 1000 + Math.ceil(86400 / 2.8) + 1,
        round: 1000,
        stake_share: 0.000123,
        proposals: { count: 0, capped: false, days: 30 },
      };
      expect(Consensus.describe(account, true)).toBe(
        "online, not eligible for rewards, key valid ~1 day (to round 31,859), <0.01% of online stake, " +
          "0 blocks proposed in 30 days"
      );
    });

    test("an expired, a missing key and a key without a round", () => {
      expect(Consensus.describe({ ...ONLINE, last_valid: 5, round: 6 }, true)).toMatch(/, key expired,/);
      expect(Consensus.describe({ ...ONLINE, last_valid: null }, true)).toMatch(/, no participation key,/);
      expect(Consensus.describe({ ...ONLINE, round: undefined, last_valid: 30858 }, true)).toMatch(
        /key valid ~1 day/
      );
      expect(Consensus.describe({ ...ONLINE, stake_share: null }, true)).not.toMatch(/online stake/);
    });
  });

  describe("fill", () => {
    test("one address: one line, no prefix", () => {
      const cell = page();
      Consensus.fill(cell, { accounts: [ONLINE], signed_in: true });
      expect(cell.querySelectorAll("div")).toHaveLength(1);
      expect(cell.textContent.startsWith("online, earns rewards")).toBe(true);
    });

    test("a bundle: online addresses only, each prefixed", () => {
      const cell = page();
      Consensus.fill(cell, { accounts: [OFFLINE, ONLINE, { ...ONLINE, address: undefined }], signed_in: false });
      const lines = cell.querySelectorAll("div");
      expect(lines).toHaveLength(2);
      expect(lines[0].textContent).toMatch(/^EP2YR…4UU5A: online, earns rewards/);
      expect(lines[1].textContent.startsWith("…: online")).toBe(true);
    });

    test("nobody online, or no accounts at all", () => {
      const cell = page();
      Consensus.fill(cell, { accounts: [OFFLINE] });
      expect(cell.textContent).toBe("not participating");
      Consensus.fill(cell, {});
      expect(cell.textContent).toBe("not participating");
    });
  });

  describe("loading", () => {
    test("fills the cell from its url", async () => {
      const cell = page();
      await Consensus.load(cell);
      expect(global.fetch).toHaveBeenCalledWith("/consensus/" + A + "/", {
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      expect(cell.getAttribute("data-consensus-state")).toBe("done");
      expect(cell.textContent).toMatch(/8,284 blocks/);
    });

    test.each([
      [404, "unavailable for this page"],
      [429, "too many requests, try again in a minute"],
      [503, "unavailable right now"],
    ])("a %i says so and lets the next open ask again", async (status, message) => {
      const cell = page();
      global.fetch = jest.fn(() => answer({}, status));
      await Consensus.load(cell);
      expect(cell.textContent).toBe(message);
      expect(cell.hasAttribute("data-consensus-state")).toBe(false);
    });

    test("a network failure is unavailable", async () => {
      const cell = page();
      global.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
      await Consensus.load(cell);
      expect(cell.textContent).toBe("unavailable right now");
    });
  });

  describe("events", () => {
    test("opening the ALGO row loads once", async () => {
      page();
      const row = document.getElementById("f0");
      open(row);
      await flush();
      open(row);
      await flush();
      expect(global.fetch).toHaveBeenCalledTimes(1);
    });

    test("a closing row, another element or a row without a cell load nothing", () => {
      page();
      const row = document.getElementById("f0");
      row.open = false;
      Consensus.onToggle({ target: row });
      open(document.getElementById("x"));
      Consensus.onToggle({ target: document });
      Consensus.onToggle({ target: { open: true } });
      page(false);
      open(document.getElementById("f0"));
      expect(global.fetch).not.toHaveBeenCalled();
    });

    test("the real toggle event reaches the handler", async () => {
      page();
      const row = document.getElementById("f0");
      row.open = true;
      row.dispatchEvent(new Event("toggle"));
      await flush();
      expect(global.fetch).toHaveBeenCalledTimes(1);
    });
  });
});
