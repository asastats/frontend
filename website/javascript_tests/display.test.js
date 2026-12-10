/**
 * @jest-environment jsdom
 */

"use strict";

const BASE_TITLE = "Address - ASA Stats";

/** One asset row as both designs render it: `details#f<id>` with a money cell. */
function row(id, value, { button = true, cell = "summary" } = {}) {
  const valueCell =
    cell === "summary"
      ? `<span class="val" data-val="${value}">${value} ALGO</span>`
      : "";
  const inner =
    cell === "body" ? `<span class="val" data-val="${value}">${value}</span>` : "";
  return (
    `<details id="f${id}" class="fitem"><summary>` +
    `<span id="q${id}">1,000</span> TKN${valueCell}</summary>` +
    `<div class="fitem" id="${id}">${inner}` +
    (button ? `<button type="button" data-hide-asset="${id}">Hide asset</button>` : "") +
    "</div></details>"
  );
}

/** A page with the classic controls (checkboxes) unless `buttons`. */
function mount({ buttons = false, main = true, head = true, note = true } = {}) {
  const controls = buttons
    ? '<button id="dc-mask" aria-pressed="false">Mask</button>' +
      '<button id="dc-short" aria-pressed="false">Short</button>' +
      '<button id="dc-title" aria-pressed="false">Title</button>'
    : '<input type="checkbox" id="dc-mask"><input type="checkbox" id="dc-short">' +
      '<input type="checkbox" id="dc-title">';
  const html =
    (head
      ? '<h1><span class="pricetip" data-tip="123,456.78 USD">1,234,567.89 ALGO</span></h1>'
      : "") +
    controls +
    '<input id="dc-below" type="number"><input id="dc-flash" type="number"><input id="other" type="text" value="42">' +
    '<span class="cons-value" data-band="nft">8,500 ALGO</span>' +
    '<p class="words">NFT #12 on v2 at 3/7, holding 25,000 of 1,000,000.</p>' +
    '<script type="application/json">{"n": 12345}</script>' +
    '<div class="asasec"><div data-folding>' +
    row(1, 100) +
    row(2, 0.5) +
    row(3, -3) +
    "</div>" +
    (note
      ? '<p class="hidden-note" hidden><span class="hidden-count"></span> ' +
        '<button type="button" class="hidden-reveal">Show</button> ' +
        '<button type="button" class="hidden-unhide" hidden>Unhide all</button> ' +
        '<button type="button" class="hidden-below-clear" hidden>Clear</button></p>'
      : "") +
    "</div>";
  document.body.innerHTML = main ? `<main>${html}</main>` : html;
  document.title = BASE_TITLE;
}

function load() {
  jest.resetModules();
  delete require.cache[require.resolve("../static/js/display.js")];
  require("../static/js/display.js");
  return window.asastatsDisplay;
}

/** Let the MutationObservers run. */
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

const $ = (selector) => document.querySelector(selector);
const text = (selector) => $(selector).textContent;

function change(element, value) {
  if (element.type === "checkbox") element.checked = value;
  else element.value = value;
  element.dispatchEvent(new Event("change", { bubbles: true }));
}

beforeEach(() => {
  localStorage.clear();
  jest.restoreAllMocks();
  document.documentElement.removeAttribute("data-masked");
  delete window.Chart;
  delete window.asastatsToolbar;
  delete window.asastatsShowMore;
});

describe("with nothing stored", () => {
  test("changes nothing on the page", () => {
    mount();
    const api = load();
    expect(api.state()).toEqual({
      hidden: [], below: 0, mask: false, short: false, title: false, noborrow: false, flash: 2,
    });
    expect(document.documentElement.getAttribute("data-flash-move")).toBe("2");
    expect($("#f1").hidden).toBe(false);
    expect($(".hidden-note").hidden).toBe(true);
    expect(text(".pricetip")).toBe("1,234,567.89 ALGO");
    expect(document.title).toBe(BASE_TITLE);
    expect(document.documentElement.hasAttribute("data-masked")).toBe(false);
  });

  test("a page without a main element is read from the body", () => {
    mount({ main: false });
    localStorage.setItem("masked", "y");
    const api = load();
    expect(text(".pricetip")).toBe("•••• ALGO");
    // Its observer is on `document.body`, which outlives this test.
    api.write(Object.assign(api.state(), { mask: false }));
  });
});

describe("storage", () => {
  test("unusable hidden lists read as empty", () => {
    mount();
    for (const raw of ["not json", '{"a": 1}', "null"]) {
      localStorage.setItem("hiddenassets", raw);
      expect(load().state().hidden).toEqual([]);
    }
  });

  test("only asset ids survive the hidden list", () => {
    mount();
    localStorage.setItem("hiddenassets", JSON.stringify(["1", 2, "x", "3a"]));
    expect(load().state().hidden).toEqual(["1", "2"]);
  });

  test("a threshold that is not a positive number is no threshold", () => {
    mount();
    for (const raw of ["abc", "-5", "0"]) {
      localStorage.setItem("hidebelow", raw);
      expect(load().state().below).toBe(0);
    }
  });

  test("a store that throws reads as empty and refuses writes quietly", () => {
    mount();
    const api = load();
    // Redefined on `window`, as pins.test.js does: neither a prototype spy nor
    // assignment reaches jest-localstorage-mock.
    const real = window.localStorage;
    const denied = () => {
      throw new Error("denied");
    };
    const define = (value) =>
      Object.defineProperty(window, "localStorage", { value, configurable: true });
    define({ getItem: denied, setItem: denied, removeItem: denied });
    try {
      expect(api.read().mask).toBe(false);
      api.write({ hidden: ["1"], below: 0, mask: true, short: false, title: false });
      expect($("#f1").hidden).toBe(true);
    } finally {
      define(real);
    }
  });

  test("write stores every choice and announces it", () => {
    mount();
    const api = load();
    const heard = jest.fn();
    document.addEventListener("asastats:display", heard);
    api.write({ hidden: ["2"], below: 5, mask: true, short: true, title: true });
    expect(localStorage.getItem("hiddenassets")).toBe('["2"]');
    expect(localStorage.getItem("hidebelow")).toBe("5");
    expect(localStorage.getItem("masked")).toBe("y");
    expect(localStorage.getItem("shortfig")).toBe("y");
    expect(localStorage.getItem("titletotal")).toBe("y");
    expect(heard).toHaveBeenCalled();
    api.write({ hidden: [], below: 0, mask: false, short: false, title: false });
    expect(localStorage.getItem("hiddenassets")).toBeNull();
    expect(localStorage.getItem("masked")).toBeNull();
    document.removeEventListener("asastats:display", heard);
  });
});

describe("hidden assets", () => {
  test("a stored id hides its row everywhere and the note counts it", () => {
    mount();
    localStorage.setItem("hiddenassets", '["1"]');
    load();
    expect($("#f1").hidden).toBe(true);
    expect($("#f1").hasAttribute("data-user-hidden")).toBe(true);
    expect($(".hidden-note").hidden).toBe(false);
    expect(text(".hidden-count")).toBe("1 asset hidden (100.00 ALGO)");
    expect(text("#f1 [data-hide-asset]")).toBe("Unhide asset");
    expect($("#f1 [data-hide-asset]").getAttribute("aria-pressed")).toBe("true");
    expect(text("#f2 [data-hide-asset]")).toBe("Hide asset");
  });

  test("the row button hides and unhides", () => {
    mount();
    load();
    $("#f2 [data-hide-asset]").click();
    expect($("#f2").hidden).toBe(true);
    expect(localStorage.getItem("hiddenassets")).toBe('["2"]');
    $("#f2 [data-hide-asset]").click();
    expect($("#f2").hidden).toBe(false);
    expect(localStorage.getItem("hiddenassets")).toBeNull();
  });

  test("a threshold hides small rows by size, debts included", () => {
    mount();
    localStorage.setItem("hidebelow", "1");
    load();
    expect($("#f2").hidden).toBe(true);
    expect($("#f3").hidden).toBe(false);
    expect(text(".hidden-count")).toBe("1 asset hidden (0.50 ALGO), under 1 ALGO");
    expect(text("#f2 [data-hide-asset]")).toBe("Hide asset");
  });

  test("the note counts in the plural", () => {
    mount();
    localStorage.setItem("hidebelow", "1000");
    load();
    expect(text(".hidden-count")).toBe("3 assets hidden (97.50 ALGO), all under 1000 ALGO");
  });

  test("revealing shows hidden rows until asked to hide them again", () => {
    mount();
    localStorage.setItem("hiddenassets", '["1"]');
    const api = load();
    $(".hidden-reveal").click();
    expect($("#f1").hidden).toBe(false);
    expect(api.concealed($("#f1"))).toBe(false);
    expect(text(".hidden-reveal")).toBe("Hide them again");
    expect($(".hidden-reveal").getAttribute("aria-expanded")).toBe("true");
    $(".hidden-reveal").click();
    expect($("#f1").hidden).toBe(true);
    expect(api.concealed($("#f1"))).toBe(true);
    expect(text(".hidden-reveal")).toBe("Show");
  });

  test("unhiding the last asset ends the reveal, so later hiding hides", () => {
    mount();
    localStorage.setItem("hiddenassets", '["1"]');
    load();
    $(".hidden-reveal").click();
    $("#f1 [data-hide-asset]").click();
    expect($(".hidden-note").hidden).toBe(true);
    $("#f2 [data-hide-asset]").click();
    expect($("#f2").hidden).toBe(true);
    expect(text(".hidden-reveal")).toBe("Show");
  });

  test("unhide all brings back this page's assets and keeps other pages'", () => {
    mount();
    localStorage.setItem("hiddenassets", '["1", "3", "99"]');
    localStorage.setItem("hidebelow", "1");
    load();
    expect($(".hidden-unhide").hidden).toBe(false);
    $(".hidden-reveal").click();
    $(".hidden-unhide").click();
    expect(localStorage.getItem("hiddenassets")).toBe('["99"]');
    expect($("#f1").hidden).toBe(false);
    expect($("#f3").hidden).toBe(false);
    // The threshold is not a hand-hidden asset: it stays, with no Unhide all.
    expect($("#f2").hidden).toBe(true);
    expect($(".hidden-unhide").hidden).toBe(true);
    expect(text(".hidden-reveal")).toBe("Show");
  });

  test("the note names the limit and clears it", () => {
    mount();
    localStorage.setItem("hiddenassets", '["1"]');
    localStorage.setItem("hidebelow", "1");
    load();
    expect(text(".hidden-count")).toBe(
      "2 assets hidden (100.50 ALGO), 1 of them under 1 ALGO"
    );
    expect($(".hidden-below-clear").hidden).toBe(false);
    $(".hidden-below-clear").click();
    expect(localStorage.getItem("hidebelow")).toBeNull();
    expect($("#dc-below").value).toBe("");
    expect($("#f2").hidden).toBe(false);
    expect($("#f1").hidden).toBe(true);
    expect(text(".hidden-count")).toBe("1 asset hidden (100.00 ALGO)");
    expect($(".hidden-below-clear").hidden).toBe(true);
  });

  test("a row's value falls back to the body cell, then to zero", () => {
    document.body.innerHTML =
      '<main><div class="asasec">' +
      row(7, 3, { cell: "body", button: false }) +
      row(8, 0, { cell: "none", button: false }) +
      '<details id="f9" class="fitem"><summary><span class="val" data-val="x">x</span></summary></details>' +
      '</div><p class="hidden-note" hidden></p></main>';
    localStorage.setItem("hidebelow", "2");
    const api = load();
    expect(api.isHidden($("#f7"))).toBe(false);
    expect(api.isHidden($("#f8"))).toBe(true);
    expect(api.isHidden($("#f9"))).toBe(true);
    expect($(".hidden-note").hidden).toBe(false);
  });
});

describe("the fold", () => {
  test("the dynamic designs re-render the toolbar once it is running", () => {
    mount();
    document.body.firstChild.classList.add("dynamic-page");
    const render = jest.fn();
    let running = null;
    window.asastatsToolbar = { state: () => running, render };
    localStorage.setItem("hiddenassets", '["1"]');
    load();
    expect(render).not.toHaveBeenCalled();
    running = {};
    $("#f2 [data-hide-asset]").click();
    expect(render).toHaveBeenCalledTimes(1);
  });

  test("design 1 refolds each section, and once more after the last unhide", () => {
    mount();
    const paint = jest.fn();
    const container = $("[data-folding]");
    window.asastatsShowMore = {
      containerFor: (button) => (button.id === "lost" ? null : container),
      paint,
    };
    $(".asasec").insertAdjacentHTML(
      "beforeend",
      '<button data-show-more id="kept"></button><button data-show-more id="lost"></button>'
    );
    const api = load();
    expect(paint).not.toHaveBeenCalled();
    $("#f1 [data-hide-asset]").click();
    expect(paint).toHaveBeenCalledTimes(1);
    $("#f1 [data-hide-asset]").click();
    expect(paint).toHaveBeenCalledTimes(2);
    api.write(api.state());
    expect(paint).toHaveBeenCalledTimes(2);
  });

  test("hiding without any fold script does not throw", () => {
    mount();
    load();
    expect(() => $("#f1 [data-hide-asset]").click()).not.toThrow();
  });
});

describe("masked figures", () => {
  test("every figure and figure attribute is masked, and only figures", () => {
    mount();
    localStorage.setItem("masked", "y");
    load();
    expect(document.documentElement.hasAttribute("data-masked")).toBe(true);
    expect(text(".pricetip")).toBe("•••• ALGO");
    expect($(".pricetip").getAttribute("data-tip")).toBe("•••• USD");
    expect(text(".words")).toBe("NFT #12 on v2 at 3/7, holding •••• of ••••.");
    expect(text("#q1")).toBe("••••");
    expect(text("#f3 .val")).toBe("•••• ALGO");
    expect(text("script")).toBe('{"n": 12345}');
    expect($("#other").value).toBe("42");
  });

  test("unmasking puts back what was there", () => {
    mount({ buttons: true });
    load();
    $("#dc-mask").click();
    expect($("#dc-mask").getAttribute("aria-pressed")).toBe("true");
    expect(text(".pricetip")).toBe("•••• ALGO");
    $("#dc-mask").click();
    expect(text(".pricetip")).toBe("1,234,567.89 ALGO");
    expect($(".pricetip").getAttribute("data-tip")).toBe("123,456.78 USD");
    expect(document.documentElement.hasAttribute("data-masked")).toBe(false);
  });

  test("figures written while masked are masked, and kept for unmasking", async () => {
    mount();
    localStorage.setItem("masked", "y");
    const api = load();
    $(".pricetip").textContent = "99.00 USD";
    $(".pricetip").setAttribute("data-tip", "990.00 ALGO");
    $("#q1").firstChild.nodeValue = "2,000";
    $(".asasec").insertAdjacentHTML("beforeend", '<span class="late" title="7 ALGO">5 ALGO</span><!-- 6 -->');
    const fresh = document.createTextNode("8 ALGO");
    $(".words").appendChild(fresh);
    await flush();
    expect(text(".pricetip")).toBe("•••• USD");
    expect($(".pricetip").getAttribute("data-tip")).toBe("•••• ALGO");
    expect(text("#q1")).toBe("••••");
    expect(text(".late")).toBe("•••• ALGO");
    expect($(".late").getAttribute("title")).toBe("•••• ALGO");
    expect(fresh.nodeValue).toBe("•••• ALGO");

    api.write(Object.assign(api.state(), { mask: false }));
    expect(text(".pricetip")).toBe("99.00 USD");
    expect(text("#q1")).toBe("2,000");
    expect($(".late").getAttribute("title")).toBe("7 ALGO");
  });

  test("a figure removed before the observer reaches it is left alone", async () => {
    mount();
    localStorage.setItem("masked", "y");
    load();
    const node = $("#q1").firstChild;
    node.nodeValue = "3";
    node.remove();
    await flush();
    expect(node.nodeValue).toBe("3");
  });

  test("without MutationObserver the page is masked once", () => {
    mount();
    localStorage.setItem("masked", "y");
    const saved = window.MutationObserver;
    delete window.MutationObserver;
    try {
      load();
      expect(text(".pricetip")).toBe("•••• ALGO");
    } finally {
      window.MutationObserver = saved;
    }
  });

  test("design 1's charts lose tooltips and number axes while masked", () => {
    mount();
    const plugins = [];
    const update = jest.fn(function () {
      plugins.forEach((plugin) => plugin.beforeUpdate(this));
    });
    const bar = {
      options: {
        plugins: { tooltip: { enabled: true } },
        scales: { x: { type: "linear", ticks: {} }, y: { type: "category", ticks: {} }, z: { type: "linear" } },
      },
      update,
    };
    const bare = { update };
    const nothing = { options: { plugins: {} }, update };
    window.Chart = { instances: { 0: bar, 1: bare, 2: nothing }, register: (p) => plugins.push(p) };
    localStorage.setItem("masked", "y");
    const api = load();
    expect(bar.options.plugins.tooltip.enabled).toBe(false);
    expect(bar.options.scales.x.ticks.display).toBe(false);
    expect(bar.options.scales.y.ticks.display).toBeUndefined();
    api.write(Object.assign(api.state(), { mask: false }));
    expect(bar.options.plugins.tooltip.enabled).toBe(true);
    expect(bar.options.scales.x.ticks.display).toBe(true);
    expect(plugins).toHaveLength(1);
  });

  test("a Chart without a plugin registry or instances is left alone", () => {
    mount();
    window.Chart = { instances: { 0: { update: jest.fn() } } };
    load();
    expect(window.Chart.instances[0].update).toHaveBeenCalled();
    window.Chart = {};
    expect(() => load()).not.toThrow();
  });
});

describe("short totals", () => {
  test("only the headline and band figures are abbreviated", () => {
    mount();
    localStorage.setItem("shortfig", "y");
    load();
    expect(text(".pricetip")).toBe("1.23M ALGO");
    expect(text(".cons-value")).toBe("8,500 ALGO");
    expect(text(".words")).toContain("25,000");
  });

  test("short and masked together mask the short figure", () => {
    mount({ buttons: true });
    load();
    $("#dc-short").click();
    $("#dc-mask").click();
    expect(text(".pricetip")).toBe("•••• ALGO");
    $("#dc-mask").click();
    expect(text(".pricetip")).toBe("1.23M ALGO");
    $("#dc-short").click();
    expect(text(".pricetip")).toBe("1,234,567.89 ALGO");
  });

  test("shorten leaves small and unreadable figures exact", () => {
    mount();
    const api = load();
    expect(api.shorten("9,999.99 ALGO")).toBe("9,999.99 ALGO");
    expect(api.shorten("-25,000 ALGO")).toBe("-25K ALGO");
    expect(api.mask("(1.5)")).toBe("(••••)");
    expect(api.mask("11.4M ALGO, 2.5K.")).toBe("•••• ALGO, ••••.");
  });

  test("shorten and mask read the page language's separators", () => {
    mount();
    const formats = { THOUSAND_SEPARATOR: ".", DECIMAL_SEPARATOR: "," };
    window.django = { get_format: (name) => formats[name] };
    const api = load();
    delete window.django;
    expect(api.shorten("1.234.567,89 ALGO")).toBe("1.23M ALGO");
    expect(api.shorten("9.999,99 ALGO")).toBe("9.999,99 ALGO");
    expect(api.mask("(1,5)")).toBe("(••••)");
  });
});

describe("the total in the tab title", () => {
  test("follows the headline, masked when the figures are", async () => {
    mount();
    localStorage.setItem("titletotal", "y");
    const api = load();
    expect(document.title).toBe("1,234,567.89 ALGO · " + BASE_TITLE);
    $(".pricetip").textContent = "10.00 USD";
    await flush();
    expect(document.title).toBe("10.00 USD · " + BASE_TITLE);
    api.write(Object.assign(api.state(), { mask: true }));
    expect(document.title).toBe("•••• USD · " + BASE_TITLE);
    api.write(Object.assign(api.state(), { title: false }));
    expect(document.title).toBe(BASE_TITLE);
  });

  test("a page without a headline keeps its title", () => {
    mount({ head: false });
    localStorage.setItem("titletotal", "y");
    load();
    expect(document.title).toBe(BASE_TITLE);
  });

  test("a headline outside an h1 is watched through its parent", async () => {
    document.body.innerHTML = '<main><div><span class="pricetip">5 ALGO</span></div></main>';
    document.title = BASE_TITLE;
    localStorage.setItem("titletotal", "y");
    load();
    $(".pricetip").textContent = "6 ALGO";
    await flush();
    expect(document.title).toBe("6 ALGO · " + BASE_TITLE);
  });

  test("without MutationObserver the title is set once", () => {
    mount();
    localStorage.setItem("titletotal", "y");
    const saved = window.MutationObserver;
    delete window.MutationObserver;
    try {
      load();
      expect(document.title).toBe("1,234,567.89 ALGO · " + BASE_TITLE);
    } finally {
      window.MutationObserver = saved;
    }
  });
});

describe("the total without borrows", () => {
  /** Design 1 marks the program panel, design 2 the position row. */
  function borrows({ classic = -40, dynamic = -10, total = "1000" } = {}) {
    document.body.innerHTML =
      "<main>" +
      `<h1><span class="pricetip" data-totalwnft="${total}">1,000 ALGO</span></h1>` +
      '<input type="checkbox" id="dc-noborrow">' +
      '<p class="borrow-note" hidden></p>' +
      (classic === null
        ? ""
        : `<div data-borrowed><span class="program-value" data-val="${classic}">x</span></div>`) +
      (dynamic === null
        ? ""
        : `<div class="position" data-borrowed><span class="amt val" data-val="${dynamic}">y</span></div>`) +
      '<div class="position"><span class="amt val" data-val="500">z</span></div>' +
      '<div data-borrowed><span class="program-value" data-val="nope">n</span></div>' +
      "</main>";
  }

  test("is off by default and the note stays hidden", () => {
    borrows();
    load();
    expect($(".borrow-note").hidden).toBe(true);
    expect($("#dc-noborrow").checked).toBe(false);
  });

  test("the checkbox shows the total without both designs' borrows", () => {
    borrows();
    load();
    change($("#dc-noborrow"), true);
    expect(localStorage.getItem("noborrow")).toBe("y");
    expect($(".borrow-note").hidden).toBe(false);
    expect(text(".borrow-note")).toBe("Without borrows: 1,050.00 ALGO (50.00 ALGO borrowed)");
    change($("#dc-noborrow"), false);
    expect($(".borrow-note").hidden).toBe(true);
    expect(localStorage.getItem("noborrow")).toBeNull();
  });

  test("a page with nothing borrowed says so", () => {
    borrows({ classic: null, dynamic: null });
    localStorage.setItem("noborrow", "y");
    load();
    expect(text(".borrow-note")).toBe("Nothing borrowed here");
  });

  test("without a headline total only the borrowed amount is given", () => {
    borrows({ total: "" });
    localStorage.setItem("noborrow", "y");
    load();
    expect(text(".borrow-note")).toBe("50.00 ALGO borrowed");
  });

  test("the button form toggles it", () => {
    borrows();
    $("#dc-noborrow").outerHTML = '<button id="dc-noborrow" aria-pressed="false">B</button>';
    load();
    $("#dc-noborrow").click();
    expect($("#dc-noborrow").getAttribute("aria-pressed")).toBe("true");
    expect($(".borrow-note").hidden).toBe(false);
  });

  test("a live swap repaints the note, only while the choice is on", () => {
    borrows();
    load();
    $(".position[data-borrowed] .val").setAttribute("data-val", "-60");
    document.dispatchEvent(new Event("htmx:oobAfterSwap"));
    expect($(".borrow-note").textContent).toBe("");

    change($("#dc-noborrow"), true);
    $(".position[data-borrowed] .val").setAttribute("data-val", "-20");
    document.dispatchEvent(new Event("htmx:afterSettle"));
    expect(text(".borrow-note")).toBe("Without borrows: 1,060.00 ALGO (60.00 ALGO borrowed)");
  });

  test("a stale instance ignores swaps", () => {
    borrows();
    localStorage.setItem("noborrow", "y");
    load();
    window.asastatsDisplay = {};
    $(".position[data-borrowed] .val").setAttribute("data-val", "-90");
    document.dispatchEvent(new Event("htmx:afterSettle"));
    expect(text(".borrow-note")).toBe("Without borrows: 1,050.00 ALGO (50.00 ALGO borrowed)");
  });

  test("the account's choice is read back", () => {
    borrows();
    const api = load();
    api.write(Object.assign(api.state(), { noborrow: true }));
    const note = $(".borrow-note").firstChild;
    api.write(api.state());
    expect(api.state().noborrow).toBe(true);
    // an unchanged note is not rewritten (the mask observer would repaint it)
    expect($(".borrow-note").firstChild).toBe(note);
  });
});

describe("controls", () => {
  test("checkboxes reflect and change the choices", () => {
    mount();
    localStorage.setItem("shortfig", "y");
    load();
    expect($("#dc-short").checked).toBe(true);
    expect($("#dc-mask").checked).toBe(false);
    change($("#dc-title"), true);
    expect(localStorage.getItem("titletotal")).toBe("y");
    $("#dc-mask").click();
    expect(localStorage.getItem("masked")).toBe("y");
  });

  test("the threshold field sets and clears the threshold", () => {
    mount();
    localStorage.setItem("hidebelow", "2");
    load();
    expect($("#dc-below").value).toBe("2");
    change($("#dc-below"), "50");
    expect(localStorage.getItem("hidebelow")).toBe("50");
    expect($("#f1").hidden).toBe(false);
    change($("#dc-below"), "");
    expect(localStorage.getItem("hidebelow")).toBeNull();
  });

  test("the flash field sets the live refresh threshold; 0 is off, empty the default", () => {
    mount();
    load();
    expect($("#dc-flash").value).toBe("2");
    change($("#dc-flash"), "5");
    expect(localStorage.getItem("flashmove")).toBe("5");
    expect(document.documentElement.getAttribute("data-flash-move")).toBe("5");
    change($("#dc-flash"), "0");
    expect(localStorage.getItem("flashmove")).toBe("0");
    expect(document.documentElement.getAttribute("data-flash-move")).toBe("0");
    change($("#dc-flash"), "500");
    expect(localStorage.getItem("flashmove")).toBe("100");
    for (const typed of ["", "-3", "x"]) {
      change($("#dc-flash"), typed);
      expect(localStorage.getItem("flashmove")).toBeNull();
      expect($("#dc-flash").value).toBe("2");
    }
  });

  test("a stored flash threshold is read back", () => {
    mount();
    localStorage.setItem("flashmove", "0.5");
    expect(load().state().flash).toBe(0.5);
  });

  test("the field being typed into is not rewritten under the cursor", () => {
    mount();
    const api = load();
    $("#dc-below").focus();
    $("#dc-below").value = "7";
    api.write(Object.assign(api.state(), { below: 1 }));
    expect($("#dc-below").value).toBe("7");
  });

  test("other changes and clicks are not ours", () => {
    mount();
    load();
    change($("#other"), "7");
    const bare = document.createElement("input");
    document.body.appendChild(bare);
    change(bare, "1");
    document.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    $(".words").click();
    expect(localStorage.length).toBe(0);
  });

  test("a page without the controls or the note still applies the choices", () => {
    document.body.innerHTML = "<main><div class=\"asasec\">" + row(1, 1) + "</div></main>";
    localStorage.setItem("hiddenassets", '["1"]');
    localStorage.setItem("masked", "y");
    load();
    expect($("#f1").hidden).toBe(true);
  });

  test("a second run of the script leaves the first one inert", () => {
    mount();
    load();
    load();
    $("#f2 [data-hide-asset]").click();
    expect(localStorage.getItem("hiddenassets")).toBe('["2"]');
    change($("#dc-mask"), true);
    expect(localStorage.getItem("masked")).toBe("y");
  });
});

describe("the account sync", () => {
  const URL = "/profile/display-choices/";

  function withMarker() {
    mount();
    document.querySelector("main").insertAdjacentHTML(
      "afterbegin",
      `<span hidden data-display-sync="${URL}"></span>`
    );
  }

  /** A fetch answering the GET with `body` (or `ok: false`), POSTs with {}. */
  function fakeFetch(body, { ok = true, post = () => Promise.resolve({ ok: true }) } = {}) {
    const fetch = jest.fn((url, options) => {
      if (options && options.method === "POST") return post();
      return Promise.resolve({ ok, json: () => Promise.resolve(body) });
    });
    window.fetch = fetch;
    return fetch;
  }

  const posts = (fetch) => fetch.mock.calls.filter(([, o]) => o && o.method === "POST");

  afterEach(() => {
    delete window.fetch;
  });

  test("a page without the marker asks nothing", () => {
    mount();
    const fetch = fakeFetch({ sync: false });
    load();
    expect(fetch).not.toHaveBeenCalled();
  });

  test("a browser without fetch keeps its own choices", () => {
    withMarker();
    expect(() => load()).not.toThrow();
  });

  test("a reader who does not sync never posts", async () => {
    withMarker();
    const fetch = fakeFetch({ sync: false });
    load();
    await flush();
    $("#f1 [data-hide-asset]").click();
    expect(posts(fetch)).toHaveLength(0);
  });

  test("a refused answer is no answer", async () => {
    withMarker();
    const fetch = fakeFetch(null, { ok: false });
    load();
    await flush();
    $("#f1 [data-hide-asset]").click();
    expect(posts(fetch)).toHaveLength(0);
  });

  test("an unreachable endpoint is no answer", async () => {
    withMarker();
    window.fetch = jest.fn(() => Promise.reject(new Error("offline")));
    load();
    await flush();
    expect($("#f1").hidden).toBe(false);
  });

  test("the account's choices replace this browser's, and changes go back", async () => {
    withMarker();
    const fetch = fakeFetch({
      sync: true,
      csrf: "tok",
      choices: { hidden: ["1", "x"], below: "junk", mask: "yes", short: true, title: false },
    });
    load();
    await flush();
    expect($("#f1").hidden).toBe(true);
    expect(localStorage.getItem("shortfig")).toBe("y");
    expect(localStorage.getItem("masked")).toBeNull();
    expect(posts(fetch)).toHaveLength(0);

    $("#f2 [data-hide-asset]").click();
    const [[url, options]] = posts(fetch);
    expect(url).toBe(URL);
    expect(options.headers["X-CSRFToken"]).toBe("tok");
    expect(JSON.parse(options.body)).toEqual({
      hidden: ["1", "2"], below: 0, mask: false, short: true, title: false, noborrow: false,
      flash: 2,
    });
  });

  test("the account's flash threshold applies, 0 included", async () => {
    withMarker();
    fakeFetch({ sync: true, csrf: "tok", choices: { hidden: [], flash: 0 } });
    const api = load();
    await flush();
    expect(api.state().flash).toBe(0);
    expect(localStorage.getItem("flashmove")).toBe("0");
    expect(document.documentElement.getAttribute("data-flash-move")).toBe("0");
  });

  test("an account that already agrees changes nothing", async () => {
    withMarker();
    localStorage.setItem("masked", "y");
    fakeFetch({
      sync: true, csrf: "tok",
      choices: { hidden: [], below: 0, mask: true, short: false, title: false },
    });
    const heard = jest.fn();
    document.addEventListener("asastats:display", heard);
    const api = load();
    await flush();
    expect(heard).not.toHaveBeenCalled();
    document.removeEventListener("asastats:display", heard);
    api.write(Object.assign(api.state(), { mask: false }));
  });

  test("a choice made before the account answers is kept and saved", async () => {
    withMarker();
    const fetch = fakeFetch({
      sync: true, csrf: "tok",
      choices: { hidden: ["9"], below: 0, mask: false, short: true, title: false },
    });
    const api = load();
    change($("#dc-below"), "50");
    expect(posts(fetch)).toHaveLength(0);
    await flush();
    // The account's other choices still apply.
    expect(api.state()).toMatchObject({ hidden: ["9"], below: 50, short: true });
    expect(posts(fetch)).toHaveLength(1);
    expect(JSON.parse(posts(fetch)[0][1].body)).toEqual(api.state());
  });

  test("assets hidden and unhidden before the account answers change its list", async () => {
    withMarker();
    localStorage.setItem("hiddenassets", '["1"]');
    fakeFetch({ sync: true, csrf: "tok", choices: { hidden: ["1", "9"] } });
    const api = load();
    $("#f1 [data-hide-asset]").click();
    $("#f2 [data-hide-asset]").click();
    await flush();
    expect(api.state().hidden).toEqual(["9", "2"]);
  });

  test("an early choice the account already has is not saved again", async () => {
    withMarker();
    const fetch = fakeFetch({ sync: true, csrf: "tok", choices: { hidden: ["1"], below: 50 } });
    const api = load();
    change($("#dc-below"), "50");
    $("#f1 [data-hide-asset]").click();
    await flush();
    expect(api.state()).toMatchObject({ hidden: ["1"], below: 50 });
    expect(posts(fetch)).toHaveLength(0);
  });

  test("a first sync uploads this browser's choices", async () => {
    withMarker();
    localStorage.setItem("hidebelow", "3");
    const fetch = fakeFetch({ sync: true, csrf: "tok", choices: null });
    load();
    await flush();
    expect(JSON.parse(posts(fetch)[0][1].body).below).toBe(3);
  });

  test("nothing to upload from an untouched browser", async () => {
    withMarker();
    const fetch = fakeFetch({ sync: true, csrf: "tok", choices: null });
    load();
    await flush();
    expect(posts(fetch)).toHaveLength(0);
  });

  test("a failed save leaves the choice in the browser", async () => {
    withMarker();
    fakeFetch({ sync: true, csrf: "tok", choices: null }, { post: () => Promise.reject(new Error("x")) });
    load();
    await flush();
    $("#f1 [data-hide-asset]").click();
    await flush();
    expect(localStorage.getItem("hiddenassets")).toBe('["1"]');
  });
});
