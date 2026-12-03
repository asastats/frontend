/**
 * @jest-environment jsdom
 */

"use strict";

const fs = require("fs");
const path = require("path");

require("../static/js/holders.js");

const Holders = window.Holders;

const A = "EP2YRTCL3SAA7HYG7KKWUC6ZH36SLYIKOX4FORKXZLUUQASP5JDJP4UU5A";
const B = "B".repeat(58);
const ASSET = 2582590415;

// The page's own section, with the `{% url %}` tags replaced by their paths.
const SECTION = (() => {
  const html = fs.readFileSync(path.join(__dirname, "../templates/holders.html"), "utf8");
  const start = html.indexOf("<section");
  const end = html.indexOf("</section>") + "</section>".length;
  return html
    .slice(start, end)
    .replace("{% url 'holders_data' asset_id %}", "/holders/1/data/")
    .replace("{% url 'holders_run' asset_id %}", "/holders/1/run/")
    .replace("{% url 'holders_bundle' asset_id %}", "/holders/1/bundle/")
    .replace("{{ asset_id }}", "1")
    // Simple translate tags become their English text, as Django renders them.
    .replace(/{% translate "([^"]*)" %}/g, "$1");
})();

const READY = {
  state: "ready",
  asset_id: ASSET,
  unit: "ASASTATS",
  name: "ASA Stats Token",
  decimals: 0,
  circulating: 1000000,
  resolved: 900000,
  candidates: 2765,
  unread: 0,
  run_at: 1764547200,
  reserve: { address: B, amount: 5000 },
  holders: [
    { address: A, amount: 600000, wallet: 100000, liquidity: 500000, other: 0 },
    { address: B, amount: 50, wallet: 0, liquidity: 0, other: 50 },
  ],
  contracts: [{ address: B, kind: "pool", app: null, provider: null, lp_tokens: [7], amount: 300, cut: false }],
  runs_left: 3,
  csrf: "token",
};

function page() {
  document.body.innerHTML = SECTION;
  Holders.reset();
  return document.getElementById("holders");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function part(name) {
  return document.querySelector("[data-" + name + "]");
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("holders.js", () => {
  afterEach(() => {
    Holders.reset();
    document.body.innerHTML = "";
    delete global.fetch;
    jest.useRealTimers();
  });

  test("does nothing without the section, binds once with it", async () => {
    Holders.reset();
    Holders.init();
    expect(Holders.state()).toBeNull();
    expect(document.documentElement.hasAttribute("data-holders-bound")).toBe(false);

    page();
    global.fetch = jest.fn(() => answer({ signed_in: false }));
    Holders.init();
    Holders.init();
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch.mock.calls[0][0]).toBe("/holders/1/data/");
    expect(global.fetch.mock.calls[0][1].method).toBeUndefined();
    await flush();
    expect(part("holders-note").textContent).toMatch(/^Sign in/);
  });

  test("formats amounts and shares", () => {
    expect(Holders.tokens(123456, 2)).toBe("1,234.56");
    expect(Holders.tokens(5, undefined)).toBe("5");
    expect(Holders.share(1, 0)).toBe("");
    expect(Holders.share(1, 1000000)).toBe("<0.01%");
    expect(Holders.share(0, 100)).toBe("0.00%");
    expect(Holders.share(25, 100)).toBe("25.00%");
  });

  test("names what a contract is", () => {
    expect(Holders.contractKind({ kind: "reserve" })).toMatch(/reserve/);
    expect(Holders.contractKind({ kind: "app", provider: "folks", app: 9, cut: false })).toBe("folks app 9");
    expect(Holders.contractKind({ kind: "app", provider: null, app: 9, cut: true })).toBe(
      "app app 9 (only part of its accounts read)"
    );
    expect(Holders.contractKind({ kind: "pool", lp_tokens: [7, 8], cut: false })).toBe("pool, LP 7, 8");
    expect(Holders.contractKind({ kind: "pool", cut: true })).toBe("pool (only part of its holders read)");
  });

  test("renders a ready run", () => {
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    Holders.show(READY);
    expect(part("holders-asset").textContent).toBe("ASASTATS #" + ASSET);
    expect(part("holders-circulating").textContent).toBe("1,000,000");
    expect(part("holders-resolved").textContent).toBe("90.00%");
    expect(part("holders-candidates").textContent).toBe("2,765");
    expect(part("holders-updated").textContent).toBe("2025-12-01");
    expect(part("holders-summary").hidden).toBe(false);
    expect(part("holders-runs-left").textContent).toBe("3 new assets left today");

    const rows = document.querySelectorAll("[data-holders-rows] tr");
    expect(rows).toHaveLength(2);
    expect(rows[0].querySelector("[data-holder-address]").getAttribute("href")).toBe("/" + A);
    expect(rows[0].querySelector("[data-holder-rank]").textContent).toBe("1");
    expect(rows[0].querySelector("[data-holder-share]").textContent).toBe("60.00%");
    expect(rows[0].querySelector("[data-holder-other]").textContent).toBe("");
    expect(rows[1].querySelector("[data-holder-wallet]").textContent).toBe("");
    expect(rows[1].querySelector("[data-holder-other]").textContent).toBe("50");

    const contracts = document.querySelectorAll("[data-holders-contract-rows] li");
    expect(contracts).toHaveLength(2);
    expect(contracts[0].querySelector("[data-contract-kind]").textContent).toMatch(/reserve/);
    expect(contracts[1].querySelector("[data-contract-amount]").textContent).toBe("300");
    expect(part("holders-contracts-count").textContent).toBe("(2)");
    expect(part("holders-contracts").hidden).toBe(false);
    expect(part("holders-note").textContent).toBe("");
    expect(part("holders-bundle-button").hidden).toBe(false);
    expect(part("holders-run-button").hidden).toBe(true);
    expect(Holders.state().csrf).toBe("token");
  });

  test("renders an empty run without a label, reserve or contracts", () => {
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    Holders.show({
      state: "ready",
      asset_id: 5,
      decimals: 0,
      circulating: 0,
      resolved: 0,
      candidates: 3,
      unread: 2,
      run_at: 0,
      reserve: null,
      runs_left: 1,
    });
    expect(part("holders-asset").textContent).toBe("#5");
    expect(part("holders-candidates").textContent).toBe("3 (2 could not be read)");
    expect(part("holders-runs-left").textContent).toBe("1 new asset left today");
    expect(part("holders-contracts").hidden).toBe(true);
    expect(part("holders-contracts-count").textContent).toBe("");
    expect(part("holders-note").textContent).toBe("No holders found.");
    expect(part("holders-bundle-button").hidden).toBe(true);
  });

  test("uses the name when there is no unit, and zero contract amounts stay blank", () => {
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    Holders.render({
      ...READY,
      unit: "",
      reserve: null,
      contracts: [{ address: B, kind: "app", app: 1, provider: "x", amount: 0, cut: false }],
    });
    expect(part("holders-asset").textContent).toBe("ASA Stats Token #" + ASSET);
    expect(document.querySelector("[data-contract-amount]").textContent).toBe("");
  });

  test("shows a running or queued run and polls", async () => {
    jest.useFakeTimers();
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    Holders.state().csrf = "kept";
    Holders.show({ state: "running", runs_left: "x" });
    expect(part("holders-note").textContent).toMatch(/^Finding/);
    expect(part("holders-runs-left").textContent).toBe("");
    expect(Holders.state().csrf).toBe("kept");
    Holders.show({ state: "queued" });
    expect(global.fetch).toHaveBeenCalledTimes(1);
    jest.advanceTimersByTime(15000);
    expect(global.fetch).toHaveBeenCalledTimes(2);
  });

  test("offers a run, disabled when the allowance is used", () => {
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    Holders.show({ state: "none", runs_left: 2 });
    const button = part("holders-run-button");
    expect(button.hidden).toBe(false);
    expect(button.disabled).toBe(false);
    expect(part("holders-note").textContent).toMatch(/this week\.$/);
    Holders.show({ state: "none", runs_left: 0 });
    expect(button.disabled).toBe(true);
    expect(part("holders-note").textContent).toMatch(/allows today\.$/);
  });

  test("explains refusals", async () => {
    page();
    global.fetch = jest.fn(() => answer({ error: "tier" }, 403));
    Holders.init();
    await flush();
    expect(part("holders-note").textContent).toMatch(/^Top holders come with/);

    global.fetch = jest.fn(() => answer({}, 503));
    await Holders.load();
    expect(part("holders-note").textContent).toBe("Top holders are unavailable right now.");

    global.fetch = jest.fn(() =>
      Promise.resolve({ ok: false, status: 502, json: () => Promise.reject(new Error("html")) })
    );
    await Holders.load();
    expect(part("holders-note").textContent).toBe("Top holders are unavailable right now.");

    for (const [error, text] of [
      ["quota", /allows today/],
      ["slots", /bundle slots/],
      ["not-ready", /not ready/],
      ["unknown", /not ALGO/],
      ["throttled", /Too many/],
    ]) {
      Holders.fail(error);
      expect(part("holders-note").textContent).toMatch(text);
    }
  });

  test("a run posts with the token, then loads a ready one or shows the state", async () => {
    page();
    global.fetch = jest.fn(() => answer({ state: "none", runs_left: 3, csrf: "abc" }));
    Holders.init();
    await flush();

    global.fetch = jest.fn(() => answer({ state: "queued", runs_left: 2 }));
    jest.useFakeTimers();
    await Holders.run();
    expect(global.fetch.mock.calls[0][0]).toBe("/holders/1/run/");
    expect(global.fetch.mock.calls[0][1].method).toBe("POST");
    expect(global.fetch.mock.calls[0][1].headers["X-CSRFToken"]).toBe("abc");
    expect(part("holders-note").textContent).toMatch(/^Finding/);
    expect(part("holders-runs-left").textContent).toBe("2 new assets left today");
    jest.useRealTimers();

    global.fetch = jest
      .fn()
      .mockImplementationOnce(() => answer({ state: "ready", runs_left: 3 }))
      .mockImplementationOnce(() => answer(READY));
    await Holders.run();
    expect(global.fetch).toHaveBeenCalledTimes(2);
    expect(global.fetch.mock.calls[1][0]).toBe("/holders/1/data/");
    expect(part("holders-table").hidden).toBe(false);

    global.fetch = jest.fn(() => answer({ error: "quota", runs_left: 0 }, 429));
    await Holders.run();
    expect(part("holders-note").textContent).toMatch(/allows today/);
  });

  test("a bundle posts and goes to the new bundle", async () => {
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    const errors = jest.spyOn(console, "error").mockImplementation(() => {});
    global.fetch = jest.fn(() => answer({ url: "/top-holders-1", name: "top-holders-1", size: 2 }));
    await Holders.bundle();
    expect(global.fetch.mock.calls[0][0]).toBe("/holders/1/bundle/");
    expect(global.fetch.mock.calls[0][1].method).toBe("POST");
    // jsdom does not navigate; it reports the attempt.
    expect(String(errors.mock.calls[0][0])).toMatch(/navigation/i);
    errors.mockRestore();

    global.fetch = jest.fn(() => answer({ error: "slots" }, 409));
    await Holders.bundle();
    expect(part("holders-note").textContent).toMatch(/bundle slots/);
  });

  test("clicks reach the buttons, text nodes included", () => {
    Holders.onClick({ target: document.body });
    page();
    global.fetch = jest.fn(() => new Promise(() => {}));
    Holders.init();
    global.fetch.mockClear();

    const run = part("holders-run-button");
    run.textContent = "Find";
    Holders.onClick({ target: run.firstChild });
    expect(global.fetch.mock.calls[0][0]).toBe("/holders/1/run/");

    Holders.onClick({ target: part("holders-bundle-button") });
    expect(global.fetch.mock.calls[1][0]).toBe("/holders/1/bundle/");

    Holders.onClick({ target: part("holders-note") });
    Holders.onClick({ target: { parentElement: null } });
    expect(global.fetch).toHaveBeenCalledTimes(2);
  });

  test("an app's stakers: heading, labels and no contracts", () => {
    page();
    global.fetch = jest.fn(() => answer({}));
    Holders.init();
    Holders.render({
      ...READY,
      reserve: null,
      contracts: [],
      app: { id: 2559394617, provider: "compx", address: B, cut: false },
      unit: "COMPX",
    });
    expect(part("holders-title").textContent).toBe("Top stakers");
    expect(part("holders-asset").textContent).toBe("compx app 2559394617 · COMPX");
    expect(part("holders-intro").textContent).toContain("staked in this app");
    expect(part("holders-circulating-label").textContent).toBe("Staked");
    expect(part("holders-contracts").hidden).toBe(true);
    expect(part("holders-note").textContent).toBe("");
  });

  test("an app without a provider or a unit, and nobody staked", () => {
    page();
    global.fetch = jest.fn(() => answer({}));
    Holders.init();
    Holders.render({ ...READY, reserve: null, contracts: [], holders: [], unit: "", name: "", app: { id: 9, provider: null } });
    expect(part("holders-asset").textContent).toBe("app 9");
    expect(part("holders-note").textContent).toBe("No stakers found.");
    expect(part("holders-bundle-button").hidden).toBe(true);
  });

  test("apps among the contracts link to their stakers, escrows and pools do not", () => {
    page();
    global.fetch = jest.fn(() => answer({}));
    Holders.init();
    Holders.render({
      ...READY,
      reserve: null,
      contracts: [
        { address: A, kind: "app", app: 1500, provider: "pact farm", lp_tokens: [], amount: 0, cut: false },
        { address: B, kind: "app", app: 1600, provider: "pact escrow", lp_tokens: [], amount: 5, cut: false },
        { address: B, kind: "pool", app: null, provider: null, lp_tokens: [7], amount: 3, cut: false },
      ],
    });
    const links = [...document.querySelectorAll("[data-contract-stakers]")];
    expect(links.map((link) => link.hidden)).toEqual([false, true, true]);
    expect(links[0].getAttribute("href")).toBe("/holders/1500/");
    expect(part("holders-title").textContent).toBe("Top holders");
  });

  test("the engine's stakers flag decides the link when a run carries it", () => {
    page();
    global.fetch = jest.fn(() => answer({}));
    Holders.init();
    Holders.render({
      ...READY,
      reserve: null,
      contracts: [
        { address: A, kind: "app", app: 1500, provider: "cometa", lp_tokens: [], amount: 9, cut: false, stakers: true },
        { address: B, kind: "app", app: 1600, provider: "valar", lp_tokens: [], amount: 5, cut: false, stakers: false },
        { address: B, kind: "app", app: 1700, provider: "pact escrow", lp_tokens: [], amount: 5, cut: false, stakers: true },
        { address: B, kind: "app", app: null, provider: "x", lp_tokens: [], amount: 5, cut: false, stakers: true },
      ],
    });
    const links = [...document.querySelectorAll("[data-contract-stakers]")];
    expect(links.map((link) => link.hidden)).toEqual([false, true, false, true]);
    expect(links[2].getAttribute("href")).toBe("/holders/1700/");
  });
});
