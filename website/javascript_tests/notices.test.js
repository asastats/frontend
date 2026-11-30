/**
 * @jest-environment jsdom
 */

"use strict";

const KEY = "notices:dismissed";

function page(url = "/notices/active/") {
  document.body.innerHTML =
    '<div id="id-notices"' + (url ? ' data-notices-url="' + url + '"' : "") + " hidden></div>";
  return document.getElementById("id-notices");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

const ONE = { id: 1, text: "Voting is open <b>now</b>", link: "/dao/" };
const TWO = { id: 2, text: "Maintenance tonight", link: "" };

describe("notices.js", () => {
  let Notices;

  beforeAll(() => {
    require("../static/js/notices.js");
    Notices = window.asastatsNotices;
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete window.fetch;
    localStorage.clear();
    jest.restoreAllMocks();
  });

  test("binds once", () => {
    window.fetch = jest.fn();
    Notices.init();
    expect(window.fetch).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-notices-bound")).toBe(true);
  });

  test("waits for the document when it is still loading", () => {
    jest.isolateModules(() => {
      document.documentElement.removeAttribute("data-notices-bound");
      Object.defineProperty(document, "readyState", { value: "loading", configurable: true });
      const spy = jest.spyOn(document, "addEventListener");
      require("../static/js/notices.js");
      expect(spy).toHaveBeenCalledWith("DOMContentLoaded", expect.any(Function));
      delete document.readyState;
    });
  });

  test("no box or no URL, no request", () => {
    window.fetch = jest.fn();
    expect(Notices.load()).toBeUndefined();
    page("");
    expect(Notices.load()).toBeUndefined();
    expect(window.fetch).not.toHaveBeenCalled();
  });

  test("shows each notice as plain text with its site link", async () => {
    const box = page();
    window.fetch = jest.fn(() => answer({ notices: [ONE, TWO] }));
    await Notices.load();
    expect(window.fetch).toHaveBeenCalledWith("/notices/active/", expect.objectContaining({
      credentials: "same-origin",
    }));
    expect(box.hidden).toBe(false);
    const bars = box.querySelectorAll("[data-notice-id]");
    expect(bars).toHaveLength(2);
    expect(bars[0].getAttribute("role")).toBe("status");
    expect(bars[0].querySelector("span").textContent).toBe("Voting is open <b>now</b>");
    expect(bars[0].querySelector("b")).toBeNull();
    expect(bars[0].querySelector("a").getAttribute("href")).toBe("/dao/");
    expect(bars[1].querySelector("a")).toBeNull();
  });

  test("never links outside the site", () => {
    expect(Notices.sitePath("/dao/")).toBe(true);
    for (const link of ["", "//evil.example/", "/\\evil", "https://x.example/", "javascript:x", "/a b", null]) {
      expect(Notices.sitePath(link)).toBe(false);
    }
  });

  test("dismissing hides the bar, is remembered, and empties the box", async () => {
    const box = page();
    window.fetch = jest.fn(() => answer({ notices: [ONE] }));
    await Notices.load();
    box.querySelector("button").click();
    expect(box.children).toHaveLength(0);
    expect(box.hidden).toBe(true);
    expect(JSON.parse(localStorage.getItem(KEY))).toEqual([1]);

    await Notices.load();
    expect(box.children).toHaveLength(0);
    expect(box.hidden).toBe(true);
  });

  test("dismissing one of two keeps the box open", async () => {
    const box = page();
    window.fetch = jest.fn(() => answer({ notices: [ONE, TWO] }));
    await Notices.load();
    box.querySelector("button").click();
    expect(box.children).toHaveLength(1);
    expect(box.hidden).toBe(false);
  });

  test("forgets dismissals of notices that ended", async () => {
    localStorage.setItem(KEY, JSON.stringify([1, 9]));
    page();
    window.fetch = jest.fn(() => answer({ notices: [ONE] }));
    await Notices.load();
    expect(JSON.parse(localStorage.getItem(KEY))).toEqual([1]);
  });

  test("an error, an odd body or a failed request leaves the box and dismissals alone", async () => {
    localStorage.setItem(KEY, JSON.stringify([5]));
    const box = page();
    for (const fetcher of [
      () => answer({}, 500),
      () => answer({ notices: "x" }),
      () => Promise.reject(new Error("offline")),
    ]) {
      window.fetch = jest.fn(fetcher);
      await Notices.load();
      expect(box.hidden).toBe(true);
      expect(box.children).toHaveLength(0);
    }
    expect(JSON.parse(localStorage.getItem(KEY))).toEqual([5]);
  });

  test("unreadable or refused storage counts as nothing dismissed", () => {
    localStorage.setItem(KEY, "{not json");
    expect(Notices.dismissed()).toEqual([]);
    localStorage.setItem(KEY, '{"a": 1}');
    expect(Notices.dismissed()).toEqual([]);
    jest.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("quota");
    });
    expect(() => Notices.remember([1])).not.toThrow();
  });
});
