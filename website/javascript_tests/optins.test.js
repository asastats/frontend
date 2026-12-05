/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/optins.js");

const Optins = window.Optins;

const A = "EP2YRTCL3SAA7HYG7KKWUC6ZH36SLYIKOX4FORKXZLUUQASP5JDJP4UU5A";
const B = "B".repeat(58);
const YIELDLY = {
  id: 233725850,
  provider: "yieldly",
  name: "Yieldly stake",
  minimum: 728000,
  deleted: false,
  action: "close",
  why: "nothing staked and no rewards left",
};
const DELETED = { id: 5, name: null, minimum: 100000, deleted: true, action: "clear", why: "gone" };
const UNKNOWN = { id: 6, name: null, minimum: 150000, deleted: false, action: null, why: "" };

function page(url = "/optins/" + A + "/0/") {
  document.body.innerHTML =
    '<details id="optins" data-optins="' +
    url +
    '"><summary>Applications <span data-optins-total></span></summary>' +
    "<div><p data-optins-note>Apps</p><div data-optins-rows></div></div>" +
    '<template id="optins-address"><h3 data-optin-address></h3></template>' +
    '<template id="optins-row"><div><span data-optin-name></span><span data-optin-id></span>' +
    '<span data-optin-why></span><span hidden data-optin-leavable>can be left</span>' +
    "<span data-optin-minimum></span></div></template></details>" +
    '<details id="other"><summary>x</summary></details>';
  return document.getElementById("optins");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function single(apps, extra = {}) {
  return {
    signed_in: true,
    index: 0,
    count: 1,
    total_addresses: 1,
    address: A,
    apps,
    minimum: apps.reduce((sum, one) => sum + one.minimum, 0),
    recoverable: apps.filter((one) => one.action).reduce((sum, one) => sum + one.minimum, 0),
    ...extra,
  };
}

function open(section) {
  section.open = true;
  Optins.onToggle({ target: section });
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("optins.js", () => {
  afterEach(() => {
    document.body.innerHTML = "";
    delete global.fetch;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    Optins.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-optins-bound")).toBe(true);
    spy.mockRestore();
  });

  test("formats ALGO, addresses and names", () => {
    expect(Optins.algo(728000)).toBe("0.728 ALGO");
    expect(Optins.algo(12345678901)).toBe("12,345.679 ALGO");
    expect(Optins.short(A)).toBe("EP2YRT…P4UU5A");
    expect(Optins.label(YIELDLY)).toBe("Yieldly stake");
    expect(Optins.label(DELETED)).toBe("Deleted app");
    expect(Optins.label(UNKNOWN)).toBe("Unknown app");
  });

  test("shows the engine's why sentence translated, an unknown one as sent", () => {
    const original = global.gettext;
    const shared = window.Optins;
    global.gettext = (text) => "hr: " + text;
    jest.isolateModules(() => require("../static/js/optins.js"));
    const translated = window.Optins;
    global.gettext = original;
    window.Optins = shared;
    const section = page();
    translated.fill(section, single([YIELDLY, DELETED]), { apps: 0, minimum: 0, recoverable: 0 });
    const whys = section.querySelectorAll("[data-optin-why]");
    expect(whys[0].textContent).toBe("hr: nothing staked and no rewards left");
    expect(whys[1].textContent).toBe("gone");
  });

  test("lists one address's opt-ins with the totals", async () => {
    global.fetch = jest.fn(() => answer(single([YIELDLY, DELETED, UNKNOWN])));
    const section = page();
    open(section);
    await flush();
    expect(global.fetch).toHaveBeenCalledWith("/optins/" + A + "/0/", expect.any(Object));
    const rows = section.querySelectorAll("[data-optins-rows] > div");
    expect(rows).toHaveLength(3);
    expect(rows[0].querySelector("[data-optin-name]").textContent).toBe("Yieldly stake");
    expect(rows[0].querySelector("[data-optin-id]").textContent).toBe("#233725850");
    expect(rows[0].querySelector("[data-optin-leavable]").hidden).toBe(false);
    expect(rows[0].querySelector("[data-optin-minimum]").textContent).toBe("0.728 ALGO");
    expect(rows[2].querySelector("[data-optin-leavable]").hidden).toBe(true);
    expect(rows[2].querySelector("[data-optin-why]").textContent).toBe("");
    expect(section.querySelector("[data-optins-total]").textContent).toBe(
      "(3 apps, 0.978 ALGO locked, 0.828 ALGO can be recovered)"
    );
    expect(section.querySelector("h3")).toBeNull();
    expect(section.getAttribute("data-optins-state")).toBe("done");
  });

  test("loads once, and only for the section's open", async () => {
    global.fetch = jest.fn(() => answer(single([UNKNOWN])));
    const section = page();
    Optins.onToggle({ target: section });
    open(document.getElementById("other"));
    expect(global.fetch).not.toHaveBeenCalled();
    open(section);
    await flush();
    open(section);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(section.querySelector("[data-optins-total]").textContent).toBe(
      "(1 app, 0.15 ALGO locked)"
    );
  });

  test("walks a bundle one address at a time", async () => {
    const bodies = [
      single([YIELDLY], { count: 2, total_addresses: 60 }),
      single([], { index: 1, count: 2, total_addresses: 60, address: B, minimum: 0 }),
    ];
    global.fetch = jest.fn(() => answer(bodies.shift()));
    const hash = "H".repeat(40);
    const section = page("/optins/" + hash + "/0/");
    open(section);
    await flush();
    await flush();
    expect(global.fetch.mock.calls.map((call) => call[0])).toEqual([
      "/optins/" + hash + "/0/",
      "/optins/" + hash + "/1/",
    ]);
    const headings = section.querySelectorAll("h3");
    expect(headings).toHaveLength(2);
    expect(headings[1].textContent).toBe(Optins.short(B));
    expect(section.querySelector("[data-optins-rows] p").textContent).toBe("No app opt-ins.");
    expect(section.querySelector("[data-optins-note]").textContent).toBe(
      "The first 2 addresses of 60."
    );
  });

  test("asks an anonymous reader to sign in", async () => {
    global.fetch = jest.fn(() => answer({ signed_in: false }));
    const section = page();
    open(section);
    await flush();
    expect(section.querySelector("[data-optins-note]").textContent).toMatch(/^Sign in/);
    expect(section.getAttribute("data-optins-state")).toBe("done");
  });

  test.each([
    [429, "Too many requests, try again in a minute."],
    [404, "Unavailable for this page."],
    [503, "Unavailable right now, try again later."],
  ])("a %s is said and asked again on the next open", async (status, text) => {
    const bodies = [single([YIELDLY], { count: 2 })];
    global.fetch = jest.fn(() => (bodies.length ? answer(bodies.shift()) : answer({}, status)));
    const section = page();
    open(section);
    await flush();
    await flush();
    expect(section.querySelector("[data-optins-note]").textContent).toBe(text);
    expect(section.querySelector("[data-optins-rows]").textContent).toBe("");
    expect(section.querySelector("[data-optins-total]").textContent).toBe("");
    expect(section.hasAttribute("data-optins-state")).toBe(false);
  });

  test("a network failure reads as unavailable", async () => {
    global.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
    const section = page();
    open(section);
    await flush();
    expect(section.querySelector("[data-optins-note]").textContent).toBe(
      "Unavailable right now, try again later."
    );
  });
});
