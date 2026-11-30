/**
 * @jest-environment jsdom
 */

"use strict";

const A1 = "A".repeat(58);
const A2 = "B".repeat(58);

function page(withUrl = true) {
  document.body.innerHTML =
    "<div" + (withUrl ? ' data-nfd-url="/x/nfd/" data-nfd-class="ghost"' : "") + ">" +
    '<a data-nfd-address="' + A1 + '">a1</a><a data-nfd-address="' + A2 + '">a2</a></div>';
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

describe("nfdnames.js", () => {
  let Nfd;

  beforeAll(() => {
    // Loaded with nothing on the page: init runs and finds no URL.
    require("../static/js/nfdnames.js");
    Nfd = window.asastatsNfd;
  });

  afterEach(() => {
    document.body.innerHTML = "";
    delete window.fetch;
    delete window.asastatsNfdNames;
    jest.useRealTimers();
  });

  test("binds once", () => {
    window.fetch = jest.fn();
    Nfd.init();
    expect(window.fetch).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-nfdnames-bound")).toBe(true);
  });

  test("waits for the document when it is still loading", () => {
    jest.isolateModules(() => {
      document.documentElement.removeAttribute("data-nfdnames-bound");
      Object.defineProperty(document, "readyState", { value: "loading", configurable: true });
      const spy = jest.spyOn(document, "addEventListener");
      require("../static/js/nfdnames.js");
      expect(spy).toHaveBeenCalledWith("DOMContentLoaded", expect.any(Function));
      spy.mockRestore();
      delete document.readyState;
    });
  });

  test("no URL on the page, no request", () => {
    page(false);
    window.fetch = jest.fn();
    expect(Nfd.load()).toBeUndefined();
    expect(window.fetch).not.toHaveBeenCalled();
  });

  test("puts each name after its address, once", async () => {
    page();
    window.fetch = jest.fn(() => answer({ names: { A: "x", [A2]: "two.algo" } }));
    await Nfd.load();
    expect(window.fetch).toHaveBeenCalledWith("/x/nfd/", {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    });
    const buttons = document.querySelectorAll(".nfd-name");
    expect(buttons.length).toBe(1);
    expect(buttons[0].previousElementSibling.getAttribute("data-nfd-address")).toBe(A2);
    expect(buttons[0].className).toBe("nfd-name ghost");
    expect(buttons[0].title).toBe("Copy two.algo");
    expect(window.asastatsNfdNames[A2]).toBe("two.algo");
    Nfd.show({ [A2]: "two.algo" }, "");
    expect(document.querySelectorAll(".nfd-name").length).toBe(1);
  });

  test("a missing class list leaves just the hook class", () => {
    page();
    document.querySelector("[data-nfd-url]").removeAttribute("data-nfd-class");
    window.fetch = jest.fn(() => answer({ names: { [A1]: "one.algo" } }));
    return Nfd.load().then(() => {
      expect(document.querySelector(".nfd-name").className).toBe("nfd-name ");
    });
  });

  test.each([
    ["below the tier", () => answer(null, 403)],
    ["no names in the body", () => answer({})],
    ["a network failure", () => Promise.reject(new Error("offline"))],
  ])("%s shows nothing", async (label, reply) => {
    page();
    window.fetch = jest.fn(reply);
    await Nfd.load();
    expect(document.querySelector(".nfd-name")).toBeNull();
  });

  test("a press copies the name and says so for a moment", async () => {
    jest.useFakeTimers();
    navigator.clipboard = { writeText: jest.fn() };
    page();
    Nfd.show({ [A1]: "one.algo" }, "");
    const button = document.querySelector(".nfd-name");
    button.click();
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith("one.algo");
    expect(button.textContent).toBe("Copied");
    jest.advanceTimersByTime(1200);
    expect(button.textContent).toBe("one.algo");
    delete navigator.clipboard;
  });

  test("without a clipboard a press does nothing", () => {
    page();
    Nfd.show({ [A1]: "one.algo" }, "");
    const button = document.querySelector(".nfd-name");
    button.click();
    expect(button.textContent).toBe("one.algo");
  });
});
