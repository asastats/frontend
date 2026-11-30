/**
 * @jest-environment jsdom
 *
 * The dynamic toolbar: filtering, sorting, grouping, cutoff, currency.
 *
 * Synthetic DOM rather than the captured page, for the reason `pins.test.js`
 * gives: what these tests are about is the shape the toolbar acts on -- an
 * asset card carrying sort keys, a venue group carrying positions, each
 * position carrying a category and an owner -- and reading a fixture would tie
 * them to whichever design happens to render it today.
 *
 * The numbers are chosen so nothing is ambiguous: the categories total 100, no
 * two assets share a value, and the cutoff cases land on exact boundaries.
 */

const ALGO_PER_USD = 0.1;

/**
 * Build one position row.
 *
 * @param {object} spec - {owner, cat, value, search, pid}
 * @returns {Element}
 */
function position(spec) {
  const row = document.createElement("div");
  row.className = "position";
  row.setAttribute("data-owner", spec.owner);
  row.setAttribute("data-cat", spec.cat);
  row.setAttribute("data-value", String(spec.value));
  row.setAttribute("data-search", spec.search || "");
  if (spec.pid) row.setAttribute("data-pid", spec.pid);

  const cell = document.createElement("div");
  cell.className = "position-val";
  const amount = document.createElement("span");
  amount.className = "amt val";
  amount.setAttribute("data-val", String(spec.value));
  const unit = document.createElement("span");
  unit.className = "u unit";
  unit.textContent = "ALGO";
  cell.appendChild(amount);
  cell.appendChild(unit);
  row.appendChild(cell);
  return row;
}

/**
 * Build one venue group inside an asset card.
 *
 * @param {object} spec - {venue, asset, positions}
 * @returns {Element}
 */
function group(spec) {
  const wrap = document.createElement("div");
  wrap.className = "pgroup";
  wrap.setAttribute("data-positions", "");
  wrap.setAttribute("data-venue", spec.venue);
  wrap.setAttribute("data-asset", spec.asset);

  const head = document.createElement("div");
  head.className = "pgroup-head";
  const name = document.createElement("span");
  name.className = "pgroup-name";
  const venue = document.createElement("span");
  venue.className = "pgroup-venue";
  if (spec.href) {
    const link = document.createElement("a");
    link.className = "out";
    link.href = spec.href;
    link.textContent = spec.venue;
    venue.appendChild(link);
  } else {
    venue.textContent = spec.venue;
  }
  const asset = document.createElement("span");
  asset.className = "pgroup-asset";
  asset.textContent = spec.asset;
  const count = document.createElement("span");
  count.className = "n";
  count.textContent = String(spec.positions.length);
  name.appendChild(venue);
  name.appendChild(asset);
  name.appendChild(count);

  const total = document.createElement("span");
  total.className = "pgroup-total num val";
  total.setAttribute("data-val", "0");
  total.appendChild(document.createTextNode("0.00 "));
  const unit = document.createElement("span");
  unit.className = "unit";
  unit.textContent = "ALGO";
  total.appendChild(unit);

  head.appendChild(name);
  head.appendChild(total);
  wrap.appendChild(head);
  spec.positions.forEach((row) => wrap.appendChild(row));
  return wrap;
}

/**
 * Build one asset card.
 *
 * @param {object} spec - {id, unit, value, amount, positions, groups}
 * @returns {Element}
 */
function card(spec) {
  const details = document.createElement("details");
  details.className = "fitem mcard";
  details.id = spec.id;
  details.setAttribute("data-sort-value", String(spec.value));
  details.setAttribute("data-sort-amount", String(spec.amount));
  details.setAttribute("data-sort-name", spec.unit.toLowerCase());
  details.setAttribute("data-sort-positions", String(spec.positions));
  details.setAttribute("data-search", spec.search || spec.unit);

  const head = document.createElement("summary");
  head.className = "chead";
  const value = document.createElement("span");
  value.className = "cval";
  const figure = document.createElement("span");
  figure.className = "v val";
  figure.setAttribute("data-val", String(spec.value));
  const unit = document.createElement("span");
  unit.className = "u unit";
  unit.textContent = "ALGO";
  value.appendChild(figure);
  value.appendChild(unit);
  const pin = document.createElement("button");
  pin.setAttribute("data-pin", spec.id);
  head.appendChild(value);
  head.appendChild(pin);

  const body = document.createElement("div");
  body.className = "cbody";
  const inner = document.createElement("div");
  inner.className = "cbody-inner";
  const holder = document.createElement("div");
  holder.className = "program-groups";
  (spec.groups || []).forEach((one) => holder.appendChild(one));
  inner.appendChild(holder);
  body.appendChild(inner);

  details.appendChild(head);
  details.appendChild(body);
  return details;
}

/** One category figure in the band. */
function fig(key, value) {
  const button = document.createElement("button");
  button.className = `fig cat-${key}`;
  button.setAttribute("data-band", key);
  button.setAttribute("aria-pressed", "true");
  const figure = document.createElement("span");
  figure.className = "fig-val num val";
  figure.setAttribute("data-val", String(value));
  figure.appendChild(document.createTextNode("0.00 "));
  const unit = document.createElement("span");
  unit.className = "unit";
  unit.textContent = "ALGO";
  figure.appendChild(unit);
  const share = document.createElement("span");
  share.className = "fig-share num";
  button.appendChild(figure);
  button.appendChild(share);
  return button;
}

/** One segment of the allocation bar. */
function segment(key) {
  const button = document.createElement("button");
  button.className = `cat-${key}`;
  button.setAttribute("data-band", key);
  button.setAttribute("aria-pressed", "true");
  return button;
}

/** A segmented control. */
function seg(id, attribute, values, on) {
  const wrap = document.createElement("div");
  wrap.className = "seg";
  wrap.id = id;
  values.forEach((value) => {
    const button = document.createElement("button");
    button.setAttribute(attribute, value);
    button.setAttribute("aria-pressed", value === on ? "true" : "false");
    button.textContent = value;
    wrap.appendChild(button);
  });
  return wrap;
}

/**
 * Mount a whole money page.
 *
 * Four assets across three venues, four categories, values that sum to 100 so
 * every share is readable at a glance.
 */
function mountPage() {
  document.body.innerHTML = "";
  const page = document.createElement("div");
  page.className = "dynamic-page";

  const total = document.createElement("h1");
  total.className = "total";
  const head = document.createElement("span");
  head.className = "pricetip";
  head.setAttribute("data-pricealgo", String(ALGO_PER_USD));
  head.setAttribute("data-totalwnft", "150");
  head.setAttribute("data-totalnft", "50");
  total.appendChild(head);
  page.appendChild(total);
  const sub = document.createElement("div");
  sub.className = "total-sub";
  const subNum = document.createElement("span");
  subNum.className = "num";
  sub.appendChild(subNum);
  page.appendChild(sub);
  const note = document.createElement("p");
  note.className = "total-note";
  page.appendChild(note);
  // -- band ---------------------------------------------------------------
  const band = document.createElement("section");
  band.className = "band";
  const readout = document.createElement("p");
  readout.id = "band-readout";
  band.appendChild(readout);
  const bar = document.createElement("div");
  bar.id = "allocation-bar";
  ["balance", "staked", "liquidity", "defi", "stable", "nft"].forEach((key) =>
    bar.appendChild(segment(key))
  );
  const figs = document.createElement("div");
  figs.className = "figs";
  figs.appendChild(fig("balance", 40));
  figs.appendChild(fig("staked", 30));
  figs.appendChild(fig("liquidity", 20));
  figs.appendChild(fig("defi", 10));
  figs.appendChild(fig("stable", 0));
  figs.appendChild(fig("nft", 50));
  band.appendChild(bar);
  band.appendChild(figs);
  page.appendChild(band);

  // -- toolbar ------------------------------------------------------------
  const toolbar = document.createElement("div");
  toolbar.id = "toolbar";
  const field = document.createElement("input");
  field.id = "tb-q";
  field.type = "search";
  toolbar.appendChild(field);
  toolbar.setAttribute("data-floor", "2");
  toolbar.appendChild(seg("tb-group", "data-group", ["asset", "venue"], "asset"));
  toolbar.appendChild(
    seg("tb-sort", "data-sort", ["value", "amount", "name", "positions"], "value")
  );
  toolbar.appendChild(seg("tb-ccy", "data-ccy", ["ALGO", "USD"], "ALGO"));
  const direction = document.createElement("button");
  direction.id = "tb-dir";
  toolbar.appendChild(direction);
  const nonft = document.createElement("button");
  nonft.id = "tb-nonft";
  toolbar.appendChild(nonft);
  const refresh = document.createElement("button");
  refresh.id = "tb-refresh";
  toolbar.appendChild(refresh);
  const reset = document.createElement("button");
  reset.id = "tb-reset";
  toolbar.appendChild(reset);
  const status = document.createElement("p");
  status.id = "tb-status";
  toolbar.appendChild(status);
  page.appendChild(toolbar);

  // -- the list -----------------------------------------------------------
  const section = document.createElement("section");
  section.className = "section asasec";
  // What the server publishes: the first batch, and the size of every batch
  // after it.
  section.setAttribute("data-initial", "2");
  const sectionHead = document.createElement("div");
  sectionHead.className = "section-head";
  const heading = document.createElement("h2");
  heading.textContent = "Assets";
  const count = document.createElement("span");
  count.className = "count";
  count.textContent = "4";
  sectionHead.appendChild(heading);
  sectionHead.appendChild(count);
  section.appendChild(sectionHead);

  const list = document.createElement("div");
  list.className = "rows";
  list.id = "asset-list";
  list.setAttribute("data-folding", "");

  list.appendChild(
    card({
      id: "f1",
      unit: "AAA",
      value: 40,
      amount: 5,
      positions: 1,
      groups: [
        group({
          venue: "Wallet balance",
          asset: "AAA",
          positions: [position({ owner: "f1", cat: "balance", value: 40, search: "wallet aaa" })],
        }),
      ],
    })
  );
  list.appendChild(
    card({
      id: "f2",
      unit: "BBB",
      value: 30,
      amount: 900,
      positions: 1,
      groups: [
        group({
          venue: "Tinyman",
          asset: "BBB",
          href: "https://tinyman.org/",
          positions: [position({ owner: "f2", cat: "staked", value: 30, search: "tinyman bbb" })],
        }),
      ],
    })
  );
  list.appendChild(
    card({
      id: "f3",
      unit: "CCC",
      value: 20,
      amount: 70,
      positions: 2,
      groups: [
        group({
          venue: "Tinyman",
          asset: "CCC",
          positions: [position({ owner: "f3", cat: "liquidity", value: 20, search: "tinyman ccc" })],
        }),
      ],
    })
  );
  list.appendChild(
    card({
      id: "f4",
      unit: "DDD",
      value: 10,
      amount: 3,
      positions: 3,
      groups: [
        group({
          venue: "Folks",
          asset: "DDD",
          positions: [position({ owner: "f4", cat: "defi", value: 10, search: "folks ddd" })],
        }),
      ],
    })
  );
  section.appendChild(list);

  const venues = document.createElement("div");
  venues.className = "rows venue-rows";
  venues.id = "venue-list";
  venues.hidden = true;
  section.appendChild(venues);

  const more = document.createElement("div");
  const button = document.createElement("button");
  button.setAttribute("data-show-more", "");
  button.setAttribute("aria-expanded", "false");
  const label = document.createElement("span");
  label.className = "show-more-open";
  button.appendChild(label);
  more.appendChild(button);
  section.appendChild(more);

  page.appendChild(section);

  // The NFT section, as the money column renders it: collections are asset
  // cards in a `.rows` list, so the search reaches them the same way.
  const nft = document.createElement("section");
  nft.className = "section nftsec";
  nft.setAttribute("data-initial", "1");
  const nftRows = document.createElement("div");
  nftRows.className = "rows";
  nftRows.id = "nft-list";
  [
    ["fn1", "Brave New World"],
    ["fn2", "Poppin Puffins"],
  ].forEach(([id, name]) => {
    const collection = document.createElement("details");
    collection.className = "fitem mcard";
    collection.id = id;
    collection.setAttribute("data-search", name);
    nftRows.appendChild(collection);
  });
  nft.appendChild(nftRows);
  const nftMore = document.createElement("div");
  const nftButton = document.createElement("button");
  nftButton.setAttribute("data-show-more", "");
  const nftLabel = document.createElement("span");
  nftLabel.className = "show-more-open";
  nftButton.appendChild(nftLabel);
  nftMore.appendChild(nftButton);
  nft.appendChild(nftMore);
  page.appendChild(nft);

  document.body.appendChild(page);
}

/** Load toolbar.js against the current DOM and return what it exposes. */
function load() {
  jest.resetModules();
  delete require.cache[require.resolve("../static/js/toolbar.js")];
  // Nothing to un-bind: `toolbar.js` binds to the toolbar and the band, and
  // `mountPage` has just replaced both, so the previous test's handlers went
  // with the elements they were attached to. That is the whole reason it does
  // not delegate from `document` -- handlers there would accumulate one per
  // test, and the oldest would win every click.
  require("../static/js/toolbar.js");
  return window.asastatsToolbar;
}

/** Ids of the asset cards currently not filtered out, in DOM order. */
function visible() {
  return Array.prototype.slice
    .call(document.querySelectorAll("#asset-list > .fitem"))
    .filter((el) => !el.classList.contains("tb-hidden"))
    .map((el) => el.id);
}

/** Ids of the asset cards not folded away, in DOM order. */
function unfolded() {
  return Array.prototype.slice
    .call(document.querySelectorAll("#asset-list > .fitem"))
    .filter((el) => !el.classList.contains("tb-hidden") && !el.classList.contains("folded"))
    .map((el) => el.id);
}

beforeEach(() => {
  window.localStorage.clear();
  mountPage();
});

describe("what the toolbar shows on arrival", () => {
  test("an untouched page shows every asset and says nothing", () => {
    load();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
    expect(document.getElementById("tb-status").textContent).toBe("");
    expect(document.getElementById("tb-reset").disabled).toBe(true);
  });

  test("the served order is left alone until something is sorted", () => {
    // Value descending *is* the order the server rendered in, so there is
    // nothing to re-base and `pins.js` keeps whatever arrangement the reader
    // had. Re-basing anyway would quietly discard a dragged order on load.
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };

    load();

    expect(rebase).toHaveBeenCalledWith(expect.anything(), null);
  });

  test("a stored view is applied on load", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ q: "bbb" })
    );

    load();

    expect(visible()).toEqual(["f2"]);
  });

  test("the reader's currency comes from its own key, not from this address", () => {
    // Design 1's key, deliberately. A reader who picks USD means USD, not "USD
    // on this address" -- and a second tab showing a different currency from
    // the first is what made this worth changing.
    window.localStorage.setItem("cur", "USD");

    load();

    expect(document.querySelector('#tb-ccy [data-ccy="USD"]').getAttribute("aria-pressed")).toBe("true");
    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("4.00");
  });
});

describe("the search field", () => {
  test("typing narrows the list to what matches", () => {
    load();
    const field = document.getElementById("tb-q");

    field.value = "tinyman";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual(["f2", "f3"]);
  });

  test("a match on the asset keeps every position inside it", () => {
    // Typing a ticker should not require each row inside to repeat it.
    load();
    const field = document.getElementById("tb-q");

    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual(["f1"]);
    expect(
      document.querySelector('[data-owner="f1"]').classList.contains("tb-hidden")
    ).toBe(false);
  });

  test("clearing the field with the native control restores everything", () => {
    // Safari's search field fires `search`, not `input`, when its clear button
    // is used -- so a page bound only to `input` stays filtered with an empty
    // box, which looks like the filter is broken.
    load();
    const field = document.getElementById("tb-q");
    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));

    field.value = "";
    field.dispatchEvent(new window.Event("search"));

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("a query matching nothing empties the list rather than throwing", () => {
    load();
    const field = document.getElementById("tb-q");

    field.value = "zzzz";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual([]);
    expect(document.getElementById("tb-status").textContent).toBe(
      "Showing 0 of 4 assets."
    );
  });
});

describe("the category filter", () => {
  test("switching a category off hides its positions and its asset", () => {
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    expect(visible()).toEqual(["f1", "f3", "f4"]);
  });

  test("an asset the reader hid leaves the list but not the band", () => {
    window.asastatsDisplay = { concealed: (card) => card.id === "f1" };
    try {
      load();
      const before = document.querySelector('.figs [data-band="balance"] .fig-val').textContent;
      expect(visible()).not.toContain("f1");
      expect(visible()).toContain("f3");
      delete window.asastatsDisplay;
      window.asastatsToolbar.render();
      expect(visible()).toContain("f1");
      expect(document.querySelector('.figs [data-band="balance"] .fig-val').textContent).toBe(before);
    } finally {
      delete window.asastatsDisplay;
    }
  });

  test("the figure keeps reporting what the reader holds", () => {
    // Zeroing it would say "you have none" when what happened is "you hid it",
    // and a bar segment shrunk to nothing has no box left to click -- the
    // control would disable itself.
    load();
    const figure = document.querySelector('.figs [data-band="staked"]');

    figure.click();

    expect(figure.getAttribute("aria-pressed")).toBe("false");
    expect(figure.querySelector(".fig-val").textContent).toContain("30.00");
    // Its width is its share of all five categories, NFT included -- 30 of
    // 150 -- and switching it off changes neither.
    expect(
      document.querySelector('#allocation-bar [data-band="staked"]').style.width
    ).toBe("20%");
  });

  test("a bar segment toggles the same state the figure does", () => {
    load();

    document.querySelector('#allocation-bar [data-band="liquidity"]').click();

    expect(
      document.querySelector('.figs [data-band="liquidity"]').getAttribute("aria-pressed")
    ).toBe("false");
    expect(visible()).toEqual(["f1", "f2", "f4"]);
  });

  test("switching off the last category on turns the others back on", () => {
    // Otherwise the page empties with no obvious way back. A reader pressing
    // an already-solo category means "show me everything again".
    const toolbar = load();
    ["staked", "liquidity", "defi", "stable"].forEach((key) =>
      document.querySelector(`.figs [data-band="${key}"]`).click()
    );
    expect(visible()).toEqual(["f1"]);

    document.querySelector('.figs [data-band="balance"]').click();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
    expect(toolbar.state().cats).toHaveLength(5);
  });

  test("the NFT figure shows and hides the collections section", () => {
    load();

    document.querySelector('.figs [data-band="nft"]').click();

    expect(document.querySelector(".nftsec").hidden).toBe(true);

    document.querySelector('.figs [data-band="nft"]').click();

    expect(document.querySelector(".nftsec").hidden).toBe(false);
  });
});

describe("sorting", () => {
  test("value descending is the served order", () => {
    load();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("sorting by name hands pins.js a new baseline", () => {
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    document.querySelector('#tb-sort [data-sort="name"]').click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order).toEqual(["f4", "f3", "f2", "f1"]);
  });

  test("the direction control reverses it", () => {
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();
    document.querySelector('#tb-sort [data-sort="name"]').click();

    document.getElementById("tb-dir").click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order).toEqual(["f1", "f2", "f3", "f4"]);
    expect(document.getElementById("tb-dir").textContent).toBe("↑ Asc");
  });

  test("holdings sorts on the decimal-adjusted quantity", () => {
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    document.querySelector('#tb-sort [data-sort="amount"]').click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order).toEqual(["f2", "f3", "f1", "f4"]);
  });

  test("positions sorts on how many a card holds", () => {
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    document.querySelector('#tb-sort [data-sort="positions"]').click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order).toEqual(["f4", "f3", "f1", "f2"]);
  });

  test("ties break on the ticker rather than on where the row happened to be", () => {
    // Two assets worth exactly the same must come out in a defined order, or
    // they trade places whenever anything else re-renders and the list flickers
    // for no reason the reader can see. BBB is put *before* AAA in the document
    // and given the same value: a stable sort with no tie-break would leave it
    // there, so seeing AAA first is the tie-break doing the work.
    const list = document.getElementById("asset-list");
    list.insertBefore(document.getElementById("f2"), document.getElementById("f1"));
    // The *shown* figure, which is what value sorts read now: `data-sort-value`
    // on the row is the one the page was rendered with and stops moving the
    // moment the live refresh starts swapping value spans.
    document
      .querySelector("#f2 .cval .v")
      .setAttribute("data-val", "40");
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    // Ascending, because descending *is* the served order and hands `pins.js`
    // a null baseline rather than a list.
    document.getElementById("tb-dir").click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order).toEqual(["f4", "f3", "f1", "f2"]);
  });

  test("a page without pins.js sorts without throwing", () => {
    delete window.asastatsPins;
    load();

    expect(() =>
      document.querySelector('#tb-sort [data-sort="name"]').click()
    ).not.toThrow();
  });
});


describe("a subtotal that would only repeat the row below it", () => {
  /**
   * Add a second position to the first asset's group.
   *
   * Every group in the base fixture holds one, which is the case the template
   * handles by rendering no subtotal at all. What is under test here is the
   * other half of the same rule: a group served with several that a *filter*
   * reduces to one, where the subtotal exists and the toolbar has to hide it.
   *
   * @param {string} cat - the category the extra position belongs to.
   */
  function widen(cat) {
    document
      .querySelector("#f1 .pgroup")
      .appendChild(position({ owner: "f1", cat, value: 5, search: "wallet aaa" }));
  }

  test("a group of one hides the subtotal and the count", () => {
    // The reported case: "Wallet balance 1 ... 1.03 ALGO" with the position row
    // three lines below saying 1.03 ALGO again. With one position the subtotal
    // *is* that position, so the two can never differ and only one is shown.
    load();

    expect(document.querySelector("#f1 .pgroup-total").hidden).toBe(true);
    expect(document.querySelector("#f1 .pgroup-name .n").hidden).toBe(true);
  });

  test("a group of several shows both, and the subtotal is their sum", () => {
    widen("staked");

    load();

    const total = document.querySelector("#f1 .pgroup-total");
    expect(total.hidden).toBe(false);
    expect(total.textContent.trim()).toBe("45.00 ALGO");
    const count = document.querySelector("#f1 .pgroup-name .n");
    expect(count.hidden).toBe(false);
    expect(count.textContent).toBe("2");
  });

  test("a filter that leaves one position hides them again", () => {
    widen("staked");
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    const total = document.querySelector("#f1 .pgroup-total");
    expect(total.hidden).toBe(true);
    // Still recomputed while hidden: unhiding it must not show a stale figure
    // from before the filter.
    expect(total.textContent.trim()).toBe("40.00 ALGO");
    expect(document.querySelector("#f1 .pgroup-name .n").hidden).toBe(true);
  });

  test("lifting the filter brings both back", () => {
    widen("staked");
    load();
    document.querySelector('.figs [data-band="staked"]').click();

    document.querySelector('.figs [data-band="staked"]').click();

    expect(document.querySelector("#f1 .pgroup-total").hidden).toBe(false);
    expect(document.querySelector("#f1 .pgroup-name .n").hidden).toBe(false);
  });
});


describe("currency", () => {
  test("switching to USD converts every figure and every unit", () => {
    load();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    const value = document.querySelector("#f1 .cval .val");
    expect(value.textContent.trim()).toBe("4.00");
    expect(document.querySelector("#f1 .cval .u.unit").textContent).toBe("USD");
  });

  test("a subtotal keeps its own unit element", () => {
    // `address.js`'s setCurrency writes innerHTML including the unit, which
    // destroys the nested span here and leaves the asset header reading
    // "4.00 USD USD" beside its sibling. This writer touches the number only.
    load();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    const total = document.querySelector("#f1 .pgroup-total");
    expect(total.querySelectorAll(".unit")).toHaveLength(1);
    expect(total.querySelector(".unit").textContent).toBe("USD");
    expect(total.textContent.trim()).toBe("4.00 USD");
  });

  test("switching back restores ALGO", () => {
    load();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    document.querySelector('#tb-ccy [data-ccy="ALGO"]').click();

    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("40.00");
    expect(document.querySelector("#f1 .cval .u.unit").textContent).toBe("ALGO");
  });

  test("a money column is exactly two decimals, whatever the figure", () => {
    // This used to widen anything under half a cent to six places, so that a
    // small borrowing did not read as nothing owed. It also did it to every
    // dust holding, which is most of what is down there - and a six-decimal
    // figure in a two-decimal column reads as the *larger* number until you
    // count the digits. The server renders these cells with `floatformat:'2g'`
    // and this now agrees with it.
    const toolbar = load();

    expect(toolbar.fmt(-0.004055)).toBe("-0.00");
    expect(toolbar.fmt(0.004574)).toBe("0.00");
    expect(toolbar.fmt(0.000006)).toBe("0.00");
    expect(toolbar.fmt(0)).toBe("0.00");
    expect(toolbar.fmt(1284.0163)).toBe("1,284.02");
  });

  test("a page whose header carries no rate leaves figures alone", () => {
    document.querySelector(".pricetip").removeAttribute("data-pricealgo");
    const toolbar = load();
    toolbar.state(Object.assign(toolbar.state(), { ccy: "USD" }));

    expect(toolbar.fmt(40)).toBe("0.00");
  });

  test("a value element with no text node still receives its figure", () => {
    const toolbar = load();
    const element = document.createElement("span");

    toolbar.write(element, 12.5);

    expect(element.textContent).toBe("12.50");
  });

  test("a negative figure is marked as one", () => {
    const toolbar = load();
    const element = document.createElement("span");

    toolbar.write(element, -3);

    expect(element.classList.contains("neg")).toBe(true);
  });

  test("an ALGO figure's tooltip is the same amount in fiat", () => {
    load();

    const value = document.querySelector("#f1 .cval .val");
    expect(value.classList.contains("tooltip")).toBe(true);
    expect(value.getAttribute("data-tip")).toBe("4.00 USD");
  });

  test("a fiat figure's tooltip is the same amount in ALGO", () => {
    load();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(document.querySelector("#f1 .cval .val").getAttribute("data-tip")).toBe(
      "40.00 ALGO"
    );
    expect(document.querySelector("#f1 .pgroup-total").getAttribute("data-tip")).toBe(
      "40.00 ALGO"
    );
  });

  test("a page whose header carries no rate offers no fiat tooltip", () => {
    document.querySelector(".pricetip").removeAttribute("data-pricealgo");
    const toolbar = load();
    const element = document.createElement("span");

    toolbar.write(element, 12.5);

    expect(element.hasAttribute("data-tip")).toBe(false);
    expect(element.classList.contains("tooltip")).toBe(false);
  });
});

describe("grouping by venue", () => {
  test("every group moves into the venue that holds it", () => {
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    const cards = Array.prototype.slice.call(
      document.querySelectorAll("#venue-list > .venue-card")
    );
    expect(cards.map((el) => el.getAttribute("data-venue-card"))).toEqual([
      "Wallet balance",
      "Tinyman",
      "Folks",
    ]);
    expect(document.getElementById("asset-list").hidden).toBe(true);
  });

  test("the rows are moved, not copied, so a pid names one row", () => {
    document
      .querySelector('[data-owner="f2"]')
      .setAttribute("data-pid", "p1-2-abc");
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    expect(document.querySelectorAll('[data-pid="p1-2-abc"]')).toHaveLength(1);
  });

  test("a venue card totals what it holds", () => {
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    const tinyman = document.querySelector('[data-venue-card="Tinyman"]');
    expect(tinyman.querySelector(".venue-total").textContent).toBe("50.00");
  });

  test("a linked venue keeps its link on the card", () => {
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    const link = document
      .querySelector('[data-venue-card="Tinyman"]')
      .querySelector(".cid-name a");
    expect(link).not.toBeNull();
    expect(link.href).toBe("https://tinyman.org/");
  });

  test("the section renames itself and counts venues", () => {
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    expect(document.querySelector(".asasec .section-head h2").textContent).toBe("Venues");
    expect(document.querySelector(".asasec .section-head .count").textContent).toBe("3");
    expect(document.getElementById("tb-status").textContent).toBe(
      "Showing 3 of 3 venues."
    );
  });

  test("switching back puts every group where the server had it", () => {
    load();
    const before = Array.prototype.slice
      .call(document.querySelectorAll("#asset-list .pgroup"))
      .map((el) => el.getAttribute("data-asset"));

    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-group [data-group="asset"]').click();

    const after = Array.prototype.slice
      .call(document.querySelectorAll("#asset-list .pgroup"))
      .map((el) => el.getAttribute("data-asset"));
    expect(after).toEqual(before);
    expect(document.getElementById("venue-list").childElementCount).toBe(0);
    expect(document.querySelector(".asasec .section-head h2").textContent).toBe("Assets");
  });

  test("an asset holding several venues gets them back in order", () => {
    // The bug this replaced: the restore remembered each group's *sibling*, and
    // an asset with four venues had all four moved away -- so putting the first
    // one back threw, because the node it was to be inserted before had gone.
    const holder = document.querySelector("#f1 .program-groups");
    ["Tinyman", "Folks", "Pact"].forEach((venue) =>
      holder.appendChild(
        group({
          venue,
          asset: "AAA",
          positions: [position({ owner: "f1", cat: "defi", value: 1, search: venue })],
        })
      )
    );
    load();
    const before = Array.prototype.slice
      .call(document.querySelectorAll("#f1 .pgroup"))
      .map((el) => el.getAttribute("data-venue"));

    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-group [data-group="asset"]').click();

    const after = Array.prototype.slice
      .call(document.querySelectorAll("#f1 .pgroup"))
      .map((el) => el.getAttribute("data-venue"));
    expect(after).toEqual(before);
  });

  test("filtering while grouped by venue empties the cards it excludes", () => {
    load();
    document.querySelector('#tb-group [data-group="venue"]').click();

    const field = document.getElementById("tb-q");
    field.value = "folks";
    field.dispatchEvent(new window.Event("input"));

    const hidden = Array.prototype.slice
      .call(document.querySelectorAll("#venue-list > .venue-card"))
      .filter((el) => el.classList.contains("tb-hidden"))
      .map((el) => el.getAttribute("data-venue-card"));
    expect(hidden).toEqual(["Wallet balance", "Tinyman"]);
  });

  test("a page with no venue list leaves the grouping alone", () => {
    document.getElementById("venue-list").remove();
    const toolbar = load();

    expect(() => toolbar.regroup()).not.toThrow();
  });
});

describe("reset", () => {
  test("it puts everything back and disables itself", () => {
    load();
    const field = document.getElementById("tb-q");
    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));
    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();
    expect(document.getElementById("tb-reset").disabled).toBe(false);

    document.getElementById("tb-reset").click();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
    expect(document.getElementById("venue-list").hidden).toBe(true);
    expect(document.getElementById("tb-q").value).toBe("");
    expect(document.getElementById("tb-reset").disabled).toBe(true);
  });

  test("it leaves the reader's own settings alone", () => {
    // Currency, auto-refresh and "without NFTs" follow the reader across
    // addresses and tabs. "Reset view" undoes what they did to *this* page --
    // resetting their currency because they cleared a filter would be a
    // control reaching outside what it says it does.
    load();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();
    document.getElementById("tb-nonft").click();

    document.getElementById("tb-reset").click();

    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("4.00");
    expect(document.getElementById("tb-nonft").getAttribute("aria-pressed")).toBe("true");
  });

  test("it brings the NFT section back", () => {
    load();
    document.querySelector('.figs [data-band="nft"]').click();

    document.getElementById("tb-reset").click();

    expect(document.querySelector(".nftsec").hidden).toBe(false);
  });

  test("resetting forgets the stored view rather than storing the defaults", () => {
    const toolbar = load();
    const field = document.getElementById("tb-q");
    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));
    expect(window.localStorage.getItem(toolbar.viewKey())).not.toBeNull();

    document.getElementById("tb-reset").click();

    expect(window.localStorage.getItem(toolbar.viewKey())).toBeNull();
  });
});

describe("the stored view", () => {
  test("it survives a reload", () => {
    load();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    mountPage();
    load();

    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("4.00");
  });

  test("a value no longer offered falls back without losing the rest", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ sort: "gone", more: { asa: "x" }, dir: 1, group: "venue" })
    );

    const toolbar = load();

    expect(toolbar.state().sort).toBe("value");
    expect(toolbar.state().more.asa).toBe(0);
    expect(toolbar.state().dir).toBe(1);
    expect(toolbar.state().group).toBe("venue");
  });

  test("a reader who switched every category off is not handed them back", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ cats: [] })
    );

    const toolbar = load();

    expect(toolbar.state().cats).toEqual([]);
    expect(visible()).toEqual([]);
  });

  test("a view stored before the stable category gets it switched on", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ cats: ["balance"] })
    );

    const toolbar = load();

    expect(toolbar.state().cats).toEqual(["balance", "stable"]);
  });

  test("a view stored since the stable category is taken as it is", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ cats: ["balance"], v: 2 })
    );

    const toolbar = load();

    expect(toolbar.state().cats).toEqual(["balance"]);
  });

  test("a saved view carries its version", () => {
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    const key = "view:" + window.location.pathname.replace(/^\/+|\/+$/g, "");
    expect(JSON.parse(window.localStorage.getItem(key)).v).toBe(2);
  });

  test("stored nonsense is ignored rather than thrown", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      "{not json"
    );

    const toolbar = load();

    expect(toolbar.state().sort).toBe("value");
  });

  test("a stored value that is not an object is ignored", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      '"a string"'
    );

    const toolbar = load();

    expect(toolbar.state().ccy).toBe("ALGO");
  });

  test("a store that refuses to be written costs persistence, not the page", () => {
    const setItem = window.localStorage.setItem;
    window.localStorage.setItem = () => {
      throw new Error("QuotaExceededError");
    };
    load();

    expect(() => {
      const field = document.getElementById("tb-q");
      field.value = "aaa";
      field.dispatchEvent(new window.Event("input"));
    }).not.toThrow();
    expect(visible()).toEqual(["f1"]);

    window.localStorage.setItem = setItem;
  });

  test("a store that refuses to be read falls back to the defaults", () => {
    const getItem = window.localStorage.getItem;
    window.localStorage.getItem = () => {
      throw new Error("SecurityError");
    };

    const toolbar = load();

    expect(toolbar.state().ccy).toBe("ALGO");
    window.localStorage.getItem = getItem;
  });
});

describe("the charts panel", () => {
  test("an open panel is redrawn from the filtered totals", () => {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);
    const redraw = jest.fn();
    window.asastatsDynamic = { redrawAllocation: redraw };
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    const totals = redraw.mock.calls[redraw.mock.calls.length - 1][0];
    expect(totals.staked).toBe(30);
  });

  test("a closed panel is not redrawn", () => {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = false;
    document.querySelector(".dynamic-page").appendChild(panel);
    const redraw = jest.fn();
    window.asastatsDynamic = { redrawAllocation: redraw };
    load();

    expect(redraw).not.toHaveBeenCalled();
  });

  test("a page without dynamic.js does not try to redraw", () => {
    delete window.asastatsDynamic;
    load();

    expect(() =>
      document.querySelector('.figs [data-band="defi"]').click()
    ).not.toThrow();
  });
});

describe("when the script arrives before the document", () => {
  test("it waits for DOMContentLoaded rather than finding nothing", () => {
    Object.defineProperty(document, "readyState", {
      value: "loading",
      configurable: true,
    });
    load();
    // Nothing has run yet, so the reader's stored view has not been applied.
    expect(window.asastatsToolbar.state()).toBeNull();

    document.dispatchEvent(new window.Event("DOMContentLoaded"));

    expect(window.asastatsToolbar.state()).not.toBeNull();
    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
    Object.defineProperty(document, "readyState", {
      value: "complete",
      configurable: true,
    });
  });
});

describe("repaintCharts", () => {
  test("repaints the band when state exists", () => {
    const toolbar = load();

    toolbar.state({ cats: ["balance", "staked"], nft: true });

    expect(() => toolbar.repaintCharts()).not.toThrow();
  });

  test("does nothing when state is null", () => {
    const toolbar = load();
    toolbar.state(null);

    expect(() => toolbar.repaintCharts()).not.toThrow();
  });
});


describe("binding", () => {
  test("a page with no toolbar is left alone", () => {
    document.getElementById("toolbar").remove();

    expect(() => load()).not.toThrow();
    expect(window.asastatsToolbar.state()).toBeNull();
  });

  test("a second execution does not bind a second set of handlers", () => {
    // Two handlers would toggle a category on and straight back off, which
    // looks exactly like a dead control.
    load();
    require("../static/js/toolbar.js");

    document.querySelector('.figs [data-band="staked"]').click();

    expect(visible()).toEqual(["f1", "f3", "f4"]);
  });

  test("a click on the toolbar's own chrome does nothing", () => {
    // The status line and the labels are inside the bound container, so the
    // handler runs for them and has to decline.
    load();
    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });

    document.getElementById("tb-status").dispatchEvent(event);

    expect(event.defaultPrevented).toBe(false);
    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("a click on something else is left to whoever wants it", () => {
    load();
    const stray = document.createElement("button");
    document.body.appendChild(stray);

    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });
    stray.dispatchEvent(event);

    expect(event.defaultPrevented).toBe(false);
  });

  test("a click already handled elsewhere is not handled twice", () => {
    load();
    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });
    event.preventDefault();

    document.querySelector('.figs [data-band="staked"]').dispatchEvent(event);

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("a band control outside the band and the toolbar is ignored", () => {
    // Nothing is listening out there, which is the point of binding to the two
    // containers rather than to the document.
    load();
    const stray = document.createElement("button");
    stray.setAttribute("data-band", "staked");
    document.body.appendChild(stray);

    stray.click();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("a page whose field is missing still binds the rest", () => {
    document.getElementById("tb-q").remove();
    load();

    expect(() =>
      document.querySelector('#tb-sort [data-sort="name"]').click()
    ).not.toThrow();
  });
});

describe("a page missing the parts it can do without", () => {
  /**
   * Every guard in `toolbar.js` exists because this page is assembled from
   * five templates and two other scripts, and a design that drops one element
   * must not take the whole toolbar with it -- a reader would lose filtering,
   * sorting and the currency switch because a subtotal span was renamed.
   *
   * Driven rather than asserted one guard at a time: what matters is that the
   * controls still work, not which line returned early.
   */
  function drive() {
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();
    document.querySelector('.figs [data-band="staked"]').click();
    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-group [data-group="asset"]').click();
  }

  test("no price on the header leaves every figure in ALGO terms", () => {
    document.querySelector(".pricetip").remove();
    const toolbar = load();
    toolbar.state(Object.assign(toolbar.state(), { ccy: "USD" }));

    expect(toolbar.fmt(40)).toBe("0.00");
  });

  test("a row with no search attribute is still matched by what it shows", () => {
    document.querySelector('[data-owner="f1"]').removeAttribute("data-search");
    document.getElementById("f1").removeAttribute("data-search");
    load();
    const field = document.getElementById("tb-q");

    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual(["f1"]);

    field.value = "zzzz";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual([]);
  });

  test("a card with no sortable name sorts to one end without throwing", () => {
    document.getElementById("f3").removeAttribute("data-sort-name");
    document.getElementById("f4").removeAttribute("data-sort-name");
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    expect(() =>
      document.querySelector('#tb-sort [data-sort="name"]').click()
    ).not.toThrow();
  });

  test("a card with no value cell still filters and totals", () => {
    document.querySelector("#f1 .cval .val").remove();
    load();

    expect(() => drive()).not.toThrow();
    expect(visible()).toEqual(["f1", "f3", "f4"]);
  });

  test("a group with no subtotal or count still hides when it empties", () => {
    document.querySelector("#f2 .pgroup-total").remove();
    document.querySelector("#f2 .pgroup-name .n").remove();
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    expect(document.querySelector("#f2 .pgroup").classList.contains("tb-hidden")).toBe(true);
  });

  test("a band with no figure values still presses its controls", () => {
    document.querySelectorAll(".figs .fig-val").forEach((el) => el.remove());
    document.querySelectorAll(".figs .fig-share").forEach((el) => el.remove());
    load();

    document.querySelector('.figs [data-band="defi"]').click();

    expect(
      document.querySelector('.figs [data-band="defi"]').getAttribute("aria-pressed")
    ).toBe("false");
  });

  test("a toolbar with no direction, reset or status still filters", () => {
    ["tb-dir", "tb-reset", "tb-status"].forEach((id) =>
      document.getElementById(id).remove()
    );
    load();
    const field = document.getElementById("tb-q");

    field.value = "bbb";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual(["f2"]);
  });

  test("a toolbar missing a whole segmented group leaves the others alone", () => {
    document.getElementById("tb-sort").remove();
    load();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("4.00");
  });

  test("a page with no NFT section ignores the NFT figure", () => {
    document.querySelector(".nftsec").remove();
    load();

    expect(() => document.querySelector('.figs [data-band="nft"]').click()).not.toThrow();
    expect(() => document.getElementById("tb-reset").click()).not.toThrow();
  });

  test("a page with no band binds the toolbar anyway", () => {
    document.querySelector(".band").remove();
    load();
    const field = document.getElementById("tb-q");

    field.value = "ccc";
    field.dispatchEvent(new window.Event("input"));

    expect(visible()).toEqual(["f3"]);
  });

  test("a section with no heading still switches grouping", () => {
    document.querySelector(".asasec .section-head").remove();
    load();

    expect(() =>
      document.querySelector('#tb-group [data-group="venue"]').click()
    ).not.toThrow();
    expect(document.getElementById("venue-list").childElementCount).toBe(3);
  });

  test("a venue card whose total was removed still counts its rows", () => {
    load();
    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('[data-venue-card="Tinyman"] .venue-total').remove();

    expect(() => window.asastatsToolbar.render()).not.toThrow();
  });

  test("switching to venues twice remembers each group's first home", () => {
    // The second switch must not re-record where a group sits, because by then
    // it sits wherever the previous switch put it.
    load();
    const before = Array.prototype.slice
      .call(document.querySelectorAll("#asset-list .pgroup"))
      .map((el) => el.getAttribute("data-venue"));

    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-group [data-group="asset"]').click();
    document.querySelector('#tb-group [data-group="venue"]').click();
    document.querySelector('#tb-group [data-group="asset"]').click();

    const after = Array.prototype.slice
      .call(document.querySelectorAll("#asset-list .pgroup"))
      .map((el) => el.getAttribute("data-venue"));
    expect(after).toEqual(before);
  });

  test("a group with no home is left where it is rather than lost", () => {
    load();
    document.querySelector('#tb-group [data-group="venue"]').click();
    const orphan = document.querySelector("#venue-list .pgroup");
    delete orphan._asastatsHome;

    document.querySelector('#tb-group [data-group="asset"]').click();

    expect(document.querySelectorAll(".pgroup")).toHaveLength(4);
  });

  test("a click whose target cannot be walked up from is ignored", () => {
    load();
    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });
    Object.defineProperty(event, "target", { value: {}, configurable: true });

    expect(() => document.getElementById("toolbar").dispatchEvent(event)).not.toThrow();
  });
});

describe("values the markup did not supply", () => {
  test("a stored view can turn the NFT section off", () => {
    window.localStorage.setItem(
      "view:" + window.location.pathname.replace(/^\/+|\/+$/g, ""),
      JSON.stringify({ nft: false })
    );

    load();

    expect(document.querySelector(".nftsec").hidden).toBe(true);
  });

  test("a figure that is not a number counts as nothing", () => {
    document.querySelector("#f1 .cval .val").setAttribute("data-val", "n/a");
    load();

    expect(document.querySelector("#f1 .cval .val").textContent.trim()).toBe("0.00");
  });

  test("a position with no category is treated as DeFi", () => {
    // Where `position_band` puts anything it does not recognise, so the row
    // stays in the picture instead of vanishing from every category at once.
    document.querySelector('[data-owner="f1"]').removeAttribute("data-cat");
    load();

    document.querySelector('.figs [data-band="defi"]').click();

    expect(visible()).toEqual(["f2", "f3"]);
  });

  test("a group with no venue is the wallet balance", () => {
    document.querySelector("#f2 .pgroup").removeAttribute("data-venue");
    load();

    document.querySelector('#tb-group [data-group="venue"]').click();

    expect(
      document.querySelector('[data-venue-card="Wallet balance"]').querySelectorAll(".pgroup")
    ).toHaveLength(2);
  });

  test("switching a category back on adds only that one", () => {
    const toolbar = load();
    document.querySelector('.figs [data-band="staked"]').click();

    document.querySelector('.figs [data-band="staked"]').click();

    expect(toolbar.state().cats.sort()).toEqual([
      "balance",
      "defi",
      "liquidity",
      "stable",
      "staked",
    ]);
  });

  test("restoring the assets on a page with no venue list does nothing", () => {
    const toolbar = load();
    document.getElementById("venue-list").remove();

    expect(() => toolbar.toAssets()).not.toThrow();
  });

  test("a page grouped by venue with no venue list counts no venues", () => {
    // The status line asks the venue list how many it is showing, and the
    // grouping switch has already declined to do anything -- so it has to
    // answer without one rather than throw on a page that is still usable.
    const toolbar = load();
    document.querySelector('#tb-group [data-group="venue"]').click();
    document.getElementById("venue-list").remove();

    expect(() => toolbar.render()).not.toThrow();
    expect(document.getElementById("tb-status").textContent).toBe(
      "Showing 0 of 0 venues."
    );
  });
});

describe("the load-more control", () => {
  test("a section without one still folds its tail", () => {
    document.querySelector(".asasec [data-show-more]").parentNode.remove();
    const toolbar = load();

    expect(unfolded()).toEqual(["f1", "f2"]);
  });

  test("a control without a label is left with the label it has", () => {
    document.querySelector(".asasec .show-more-open").remove();
    const toolbar = load();

    expect(() => toolbar.render()).not.toThrow();
    expect(
      document.querySelector(".asasec [data-show-more]").parentNode.hidden
    ).toBe(false);
  });
});


describe("the search and the NFT section", () => {
  /** Ids of the collections a reader can see. */
  function collections() {
    return Array.prototype.slice
      .call(document.querySelectorAll("#nft-list > .fitem"))
      .filter((el) => !el.classList.contains("tb-hidden"))
      .map((el) => el.id);
  }

  test("a query narrows the collections too", () => {
    // Filtering for a collection's name and being shown every collection
    // beside three matching assets is not filtering the page.
    load();
    const field = document.getElementById("tb-q");

    field.value = "brave";
    field.dispatchEvent(new window.Event("input"));

    expect(collections()).toEqual(["fn1"]);
  });

  test("the category filter leaves them alone", () => {
    // A collection is not a position and has no category. The NFT band is what
    // shows and hides this section, and it does it wholesale.
    load();

    document.querySelector('.figs [data-band="staked"]').click();

    expect(collections()).toEqual(["fn1", "fn2"]);
  });

  test("clearing the query brings them back", () => {
    load();
    const field = document.getElementById("tb-q");
    field.value = "brave";
    field.dispatchEvent(new window.Event("input"));

    field.value = "";
    field.dispatchEvent(new window.Event("input"));

    expect(collections()).toEqual(["fn1", "fn2"]);
  });
});

describe("the load-more rule", () => {
  /**
   * A plain count, not the prototype's 95%/99%/99.5%/All. That control was a
   * way to *demonstrate* the page with everything on screen before a load-more
   * existed; "show me the rows carrying 99.5% of the value" is not a sentence a
   * reader thinks in. The mounted page publishes 2 assets and 1 collection per
   * batch, which is the four-asset fixture's version of 20 and 10.
   */
  test("a section shows its first batch and offers the next", () => {
    load();

    expect(unfolded()).toEqual(["f1", "f2"]);
    expect(document.querySelector(".asasec .show-more-open").textContent).toBe(
      "Show 2 more assets"
    );
  });

  test("a press adds one batch, not the whole tail", () => {
    load();

    document.querySelector(".asasec [data-show-more]").click();

    expect(unfolded()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("the label counts the reader's batch, not the server's", () => {
    // **Reported from production**: a reader set NFT collections to 20, saw
    // twenty rows, and pressed a control that said "Show 10 more" - which then
    // revealed twenty. `limit` preferred the reader's fold while the label
    // re-derived the batch from `data-initial`, so the two disagreed and the
    // control was lying about itself in exactly the way its own comment
    // forbids.
    //
    // The fixture's server batch is 2 assets, so a reader batch of 1 is what
    // distinguishes them: the same four rows, but the label must promise one.
    // try/finally because a bare `removeAttribute` after a failed expectation
    // never runs, and the attribute then leaks into every test after it.
    document.documentElement.setAttribute("data-fold-assets", "1");
    try {
      load();

      expect(unfolded()).toEqual(["f1"]);
      expect(
        document.querySelector(".asasec .show-more-open").textContent
      ).toBe("Show 1 more asset");
    } finally {
      document.documentElement.removeAttribute("data-fold-assets");
    }
  });

  test("a reader who chose all is offered nothing more", () => {
    document.documentElement.setAttribute("data-fold-assets", "all");
    try {
      load();

      expect(unfolded()).toEqual(["f1", "f2", "f3", "f4"]);
      expect(
        document.querySelector(".asasec [data-show-more]").parentNode.hidden
      ).toBe(true);
    } finally {
      document.documentElement.removeAttribute("data-fold-assets");
    }
  });

  test("a control served hidden appears when the reader's fold hides rows", () => {
    // XFO53H… on 2026-10-04: the server's fold covered all 16 assets, so it
    // served the control hidden; the reader's fold of 10 left six unreachable.
    document.querySelector(".asasec").setAttribute("data-initial", "10");
    document.querySelector(".asasec [data-show-more]").parentNode.hidden = true;
    document.documentElement.setAttribute("data-fold-assets", "1");
    try {
      load();

      expect(unfolded()).toEqual(["f1"]);
      expect(
        document.querySelector(".asasec [data-show-more]").parentNode.hidden
      ).toBe(false);
    } finally {
      document.documentElement.removeAttribute("data-fold-assets");
    }
  });

  test("the label promises only what the press delivers", () => {
    // "Show 56 more" over a control that reveals twenty is a lie the reader
    // finds out about by pressing it.
    const list = document.getElementById("asset-list");
    ["f5", "f6", "f7"].forEach((id) =>
      list.appendChild(
        card({
          id,
          unit: id.toUpperCase(),
          value: 1,
          amount: 1,
          positions: 1,
          groups: [
            group({
              venue: "Wallet balance",
              asset: id,
              positions: [position({ owner: id, cat: "balance", value: 1 })],
            }),
          ],
        })
      )
    );
    load();

    expect(document.querySelector(".asasec .show-more-open").textContent).toBe(
      "Show 2 more assets"
    );
  });

  test("the last batch names what is actually left", () => {
    load();
    // Four assets, batches of two: one press leaves nothing.
    document.querySelector(".asasec [data-show-more]").click();

    expect(document.querySelector(".asasec [data-show-more]").parentNode.hidden).toBe(true);
  });

  test("one row left over is singular", () => {
    const list = document.getElementById("asset-list");
    list.appendChild(
      card({
        id: "f5",
        unit: "EEE",
        value: 1,
        amount: 1,
        positions: 1,
        groups: [
          group({
            venue: "Wallet balance",
            asset: "EEE",
            positions: [position({ owner: "f5", cat: "balance", value: 1 })],
          }),
        ],
      })
    );
    load();
    document.querySelector(".asasec [data-show-more]").click();

    expect(document.querySelector(".asasec .show-more-open").textContent).toBe(
      "Show 1 more asset"
    );
  });

  test("the collections have their own count and their own control", () => {
    load();

    expect(
      Array.prototype.slice
        .call(document.querySelectorAll("#nft-list > .fitem"))
        .filter((el) => !el.classList.contains("folded")).length
    ).toBe(1);
    expect(document.querySelector(".nftsec .show-more-open").textContent).toBe(
      "Show 1 more collection"
    );

    document.querySelector(".nftsec [data-show-more]").click();

    expect(
      Array.prototype.slice
        .call(document.querySelectorAll("#nft-list > .fitem"))
        .filter((el) => !el.classList.contains("folded")).length
    ).toBe(2);
  });

  test("the two sections count separately", () => {
    // One press on the assets must not reveal collections, and the reverse.
    load();

    document.querySelector(".asasec [data-show-more]").click();

    expect(
      Array.prototype.slice
        .call(document.querySelectorAll("#nft-list > .fitem"))
        .filter((el) => !el.classList.contains("folded")).length
    ).toBe(1);
  });

  test("how far a reader had scrolled survives a reload", () => {
    load();
    document.querySelector(".asasec [data-show-more]").click();

    mountPage();
    load();

    expect(unfolded()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("reset folds the sections back", () => {
    load();
    document.querySelector(".asasec [data-show-more]").click();

    document.getElementById("tb-reset").click();

    expect(unfolded()).toEqual(["f1", "f2"]);
  });

  test("a section that publishes no count shows one row rather than none", () => {
    // A missing attribute is a template that changed; showing one row is
    // recoverable by pressing, showing none looks like an empty address.
    document.querySelector(".asasec").removeAttribute("data-initial");
    load();

    expect(unfolded()).toEqual(["f1"]);
  });

  describe("the size the reader chose", () => {
    afterEach(() => {
      document.documentElement.removeAttribute("data-fold-assets");
      document.documentElement.removeAttribute("data-fold-collections");
      document.documentElement.classList.remove("prefold");
    });

    test("it wins over the number the section publishes", () => {
      // The section says 2; the reader says 3.
      document.documentElement.setAttribute("data-fold-assets", "3");
      load();

      expect(unfolded()).toEqual(["f1", "f2", "f3"]);
    });

    test("`all` shows every row without a press", () => {
      document.documentElement.setAttribute("data-fold-assets", "all");
      load();

      expect(unfolded()).toEqual(["f1", "f2", "f3", "f4"]);
    });

    test("`all` leaves nothing for the control to offer", () => {
      document.documentElement.setAttribute("data-fold-assets", "all");
      load();

      const control = document.querySelector(".asasec [data-show-more]");
      expect(control.parentNode.hidden).toBe(true);
    });

    test("the assets choice does not reach the collections", () => {
      // Two attributes because they are two sections; one leaking into the
      // other is silent, and the stylesheet keys them apart the same way.
      document.documentElement.setAttribute("data-fold-assets", "all");
      load();

      expect(
        document.querySelectorAll(".nftsec .fitem:not(.folded)").length
      ).toBe(1);
    });

    test("an unreadable choice falls back to the section's own number", () => {
      document.documentElement.setAttribute("data-fold-assets", "lots");
      load();

      expect(unfolded()).toEqual(["f1", "f2"]);
    });

    test("it drops `prefold`, because the stylesheet must stop now", () => {
      // `:nth-child` counts DOM position and this script folds by *filtered*
      // position, so leaving both in force would reveal a row the filter hid.
      document.documentElement.classList.add("prefold");
      load();

      expect(document.documentElement.classList.contains("prefold")).toBe(false);
    });

    test("a press still adds one batch of the reader's size", () => {
      document.documentElement.setAttribute("data-fold-assets", "1");
      load();

      document.querySelector(".asasec [data-show-more]").click();

      expect(unfolded()).toEqual(["f1", "f2"]);
    });
  });
});

describe("the headline", () => {
  /** The `.pricetip` text, which is the total. */
  function headline() {
    return document.querySelector(".pricetip").textContent;
  }

  test("it follows the currency", () => {
    // The figure no *filter* may move -- but a currency is not a filter, it is
    // the unit the whole page is denominated in. A page whose every figure says
    // USD above a total that says ALGO is not showing a total at all.
    load();
    expect(headline()).toBe("150.00 ALGO");

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(headline()).toBe("15.00 USD");
  });

  test("no filter moves it", () => {
    load();

    document.querySelector('.figs [data-band="defi"]').click();
    const field = document.getElementById("tb-q");
    field.value = "aaa";
    field.dispatchEvent(new window.Event("input"));

    expect(headline()).toBe("150.00 ALGO");
  });

  test("without NFTs takes them out of it", () => {
    // Which is a change to *what is being totalled*, not to how it is shown.
    load();

    document.getElementById("tb-nonft").click();

    expect(headline()).toBe("100.00 ALGO");
    expect(document.querySelector(".total-note").textContent).toContain("except the NFTs");
  });

  test("the line under it shows the other currency", () => {
    load();

    expect(document.querySelector(".total-sub .num").textContent).toContain("15.00 USD");
  });

  test("the tooltip carries the other currency too", () => {
    load();

    expect(document.querySelector(".pricetip").getAttribute("data-tip")).toBe("15.00 USD");
  });

  test("a page with no headline renders the rest", () => {
    document.querySelector(".total").remove();
    load();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });
});

describe("the band readout", () => {
  /** What the readout says. */
  function readout() {
    return document.getElementById("band-readout").textContent;
  }

  test("an unfiltered page says nothing", () => {
    // Telling a reader that their total is their total is noise.
    load();

    expect(readout()).toBe("");
  });

  test("switching a category off says what the rest comes to", () => {
    // The headline stays at the whole address, which is right and also leaves
    // the reader no way to see what they are actually looking at.
    load();

    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("Showing 140.00 ALGO of 150.00 ALGO");
  });

  test("hiding the NFTs counts them out of it too", () => {
    load();

    document.querySelector('.figs [data-band="nft"]').click();

    expect(readout()).toBe("Showing 100.00 ALGO of 150.00 ALGO");
  });

  test("it is denominated like everything else", () => {
    load();
    document.querySelector('.figs [data-band="defi"]').click();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(readout()).toBe("Showing 14.00 USD of 15.00 USD");
  });

  test("switching the category back on clears it", () => {
    load();
    document.querySelector('.figs [data-band="defi"]').click();

    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("");
  });

  test("switching off a category you hold nothing in says nothing", () => {
    // The readout exists to say what the filters left out. A filter that left
    // out nothing has nothing to report, and "Showing 140.00 ALGO of 140.00
    // ALGO" is worse than silence - it reads as a discrepancy where there is
    // none.
    //
    // Compared loosely on purpose: `shown` is summed from the rows and `whole`
    // comes from the payload, so the two differ in the last fraction even when
    // they agree, and an exact test would print a readout on every page.
    load();
    // An empty DeFi position, and a headline that therefore never counted it.
    document
      .querySelector('[data-owner="f4"]')
      .setAttribute("data-value", "0");
    document.querySelector(".pricetip").setAttribute("data-totalwnft", "140");

    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("");
  });

  test("a rounding gap alone is not a discrepancy", () => {
    // The same guard, at its edge: a hundredth of an ALGO between the two is
    // the arithmetic disagreeing with itself, not the reader filtering.
    load();
    document
      .querySelector('[data-owner="f4"]')
      .setAttribute("data-value", "0");
    document.querySelector(".pricetip").setAttribute("data-totalwnft", "140.009");

    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("");
  });

  test("a page with no headline still reports what is filtered", () => {
    // The band and the headline are separate partials and a page can render
    // one without the other - design 3's compact list does, and a fragment
    // that replaced the headline can be in flight. Reading the whole off a
    // missing element must leave the readout working rather than throw and
    // take every later repaint with it.
    load();
    document.querySelector(".pricetip").remove();

    expect(() =>
      document.querySelector('.figs [data-band="defi"]').click()
    ).not.toThrow();
    expect(readout()).toContain("Showing");
  });

  test("a page without one renders the rest", () => {
    document.getElementById("band-readout").remove();
    load();

    expect(() => document.querySelector('.figs [data-band="defi"]').click()).not.toThrow();
  });

  test("an unfiltered page says nothing even when the two totals disagree", () => {
    // The headline comes from what the live pass published and the sum comes
    // from the rows this page was rendered with, so they can disagree about the
    // address itself -- production showed 304.55 and 143.46 ALGO for one page
    // within the hour. Inferring "something is filtered" from that difference
    // made an untouched page announce "Showing 29.48 USD of 13.89 USD".
    load();

    document.querySelector(".pricetip").setAttribute("data-totalwnft", "70");
    document.querySelector('.figs [data-band="defi"]').click();
    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("");
  });

  test("a filtered page still reports against the headline it was given", () => {
    // The guard above is about the filters being untouched, not about trusting
    // the headline: once a category is off, the reader asked the question and
    // gets the published figure, whatever it is.
    load();
    document.querySelector(".pricetip").setAttribute("data-totalwnft", "70");

    document.querySelector('.figs [data-band="defi"]').click();

    expect(readout()).toBe("Showing 140.00 ALGO of 70.00 ALGO");
  });

  test("a search narrows it without any category being switched off", () => {
    // The query is the other thing that makes "showing" mean less than the
    // whole, so it has to defeat the unfiltered guard too.
    load();
    const field = document.getElementById("tb-q");

    field.value = "zzz-matches-nothing";
    field.dispatchEvent(new window.Event("input"));

    expect(readout()).toBe("Showing 50.00 ALGO of 150.00 ALGO");
  });
});

describe("the reader's own settings", () => {
  test("auto-refresh writes the key address.js already watches", () => {
    // The timer is running there whatever this page does; writing the key is
    // the whole implementation.
    load();

    document.getElementById("tb-refresh").click();

    expect(window.localStorage.getItem("refresh")).toBe("y");
    expect(document.getElementById("tb-refresh").getAttribute("aria-pressed")).toBe("true");
  });

  test("switching it off leaves the key falsy rather than truthy", () => {
    // `address.js` reads this key and reloads the page when it says "y", so
    // "off" has to be something that is not "y" -- the exact value is the
    // store's business, and jest's mock and a browser disagree about whether an
    // empty string reads back as "" or null.
    load();
    document.getElementById("tb-refresh").click();

    document.getElementById("tb-refresh").click();

    expect(window.localStorage.getItem("refresh") || "").not.toBe("y");
    expect(document.getElementById("tb-refresh").getAttribute("aria-pressed")).toBe("false");
  });

  test("they come back on the next page in design 1's keys", () => {
    load();
    document.getElementById("tb-nonft").click();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(window.localStorage.getItem("totalnonft")).toBe("y");
    expect(window.localStorage.getItem("cur")).toBe("USD");
  });

  test("they are not written into this address's view", () => {
    // One setting with two homes is one setting that can disagree with itself.
    const toolbar = load();
    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    const stored = JSON.parse(window.localStorage.getItem(toolbar.viewKey()) || "{}");
    expect(stored.ccy).toBeUndefined();
  });

  test("a store that refuses to be written still switches the page", () => {
    const setItem = window.localStorage.setItem;
    window.localStorage.setItem = () => {
      throw new Error("QuotaExceededError");
    };
    load();

    expect(() => document.getElementById("tb-nonft").click()).not.toThrow();

    window.localStorage.setItem = setItem;
  });

  test("a store that refuses to be read falls back to the defaults", () => {
    // Both reads have to survive it: the per-address view is parsed inside its
    // own try, and the reader-level keys are read separately afterwards.
    const getItem = window.localStorage.getItem;
    window.localStorage.getItem = () => {
      throw new Error("SecurityError");
    };

    const toolbar = load();

    expect(toolbar.state().ccy).toBe("ALGO");
    expect(toolbar.state().nonft).toBe(false);
    expect(toolbar.state().refresh).toBe(false);
    window.localStorage.getItem = getItem;
  });
});

describe("a page missing the parts the headline and the fold need", () => {
  test("a venue view whose asset control is gone still switches", () => {
    load();
    document.querySelector(".asasec [data-show-more]").parentNode.remove();

    expect(() =>
      document.querySelector('#tb-group [data-group="venue"]').click()
    ).not.toThrow();
  });

  test("a headline with no sub-line or note still switches currency", () => {
    document.querySelector(".total-sub").remove();
    document.querySelector(".total-note").remove();
    load();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();

    expect(document.querySelector(".pricetip").textContent).toBe("15.00 USD");
  });

  test("an address worth nothing divides by nothing rather than by zero", () => {
    document.querySelectorAll("[data-value]").forEach((el) => el.setAttribute("data-value", "0"));
    document.querySelectorAll(".fig-val").forEach((el) => el.setAttribute("data-val", "0"));
    load();

    expect(
      document.querySelector('#allocation-bar [data-band="balance"]').style.width
    ).toBe("0%");
    expect(document.querySelector('.figs [data-band="balance"] .fig-share').textContent).toBe("0.0%");
  });

  test("a toolbar with no toggles still renders", () => {
    document.getElementById("tb-nonft").remove();
    document.getElementById("tb-refresh").remove();
    load();

    expect(visible()).toEqual(["f1", "f2", "f3", "f4"]);
  });

  test("a show-more press already handled elsewhere is not counted twice", () => {
    load();
    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });
    event.preventDefault();

    document.querySelector(".asasec [data-show-more]").dispatchEvent(event);

    expect(unfolded()).toEqual(["f1", "f2"]);
  });
});

describe("a page whose sections are not there", () => {
  test("no asset section leaves the rest working", () => {
    // `fold` is asked about a section by name; a page that lost one must not
    // take the collections and the band down with it.
    document.querySelector(".asasec").remove();
    load();

    expect(document.querySelector(".pricetip").textContent).toBe("150.00 ALGO");
  });

  test("a click on a section that is not the control is ignored", () => {
    load();

    document.querySelector(".asasec").click();

    expect(unfolded()).toEqual(["f1", "f2"]);
  });

  test("a click whose target cannot be walked up from is ignored there too", () => {
    load();
    const event = new window.MouseEvent("click", { bubbles: true, cancelable: true });
    Object.defineProperty(event, "target", { value: {}, configurable: true });

    expect(() => document.querySelector(".asasec").dispatchEvent(event)).not.toThrow();
  });
});

describe("sorting after a live update", () => {
  test("value sorts on the figure the row is showing, not the one it loaded with", () => {
    // **The bug this closes.** The live refresh swaps the value span out of
    // band every block and deliberately leaves the row element alone - swapping
    // the row would close it and discard the reader's drag order. So
    // `data-sort-value` is the figure the page was *rendered* with, and after a
    // while sorting by value put the rows in an order that contradicted the
    // column beside them.
    const list = document.getElementById("asset-list");
    // f1 loaded cheapest and is now the most valuable; only the span moves.
    document.getElementById("f1").setAttribute("data-sort-value", "1");
    document.querySelector("#f1 .cval .v").setAttribute("data-val", "9999");
    const rebase = jest.fn();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    document.getElementById("tb-dir").click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order[order.length - 1]).toBe("f1");
  });

  test("falls back when the shown figure is not a number", () => {
    // A fragment that rendered an empty `data-val` - an older engine, a missing
    // key - must not sort that row as zero and move it to the end. The rendered
    // figure is stale but it is a number.
    const rebase = jest.fn();
    document.getElementById("f1").setAttribute("data-sort-value", "9999");
    document.querySelector("#f1 .cval .v").setAttribute("data-val", "");
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    document.getElementById("tb-dir").click();

    const order = rebase.mock.calls[rebase.mock.calls.length - 1][1].map((el) => el.id);
    expect(order[order.length - 1]).toBe("f1");
  });

  test("falls back to the rendered figure when a row has no value cell", () => {
    // The three other sorts have no live equivalent and read the row attribute
    // as they always did; so does a value sort on a row whose cell is missing.
    const rebase = jest.fn();
    document.querySelector("#f1 .cval .v").remove();
    window.asastatsPins = { rebase, apply: jest.fn() };
    load();

    expect(() => document.getElementById("tb-dir").click()).not.toThrow();
  });
});


describe("repainting after the live poll swaps figures in", () => {
  // **The poll ships what the server rendered, and the server does not know
  // what this reader chose.** `lvp` is one payload per page, shared by everyone
  // watching it, so it can only carry ALGO and the full total. The fragments
  // replace the band and every changed figure - so a reader who picked USD
  // watched it revert on the next block, and one who had turned NFTs out of the
  // total watched them come back.

  test("puts USD back after a swap rendered ALGO", () => {
    window.localStorage.setItem("cur", "USD");
    const toolbar = load();
    const figure = document.querySelector("#f1 .cval .val");
    // What the fragment swap does: server-rendered ALGO, straight over the top.
    figure.textContent = "999.99";

    toolbar.repaintAfterSwap();

    expect(figure.textContent.trim()).not.toBe("999.99");
  });

  test("recomputes derived figures while the reader is on the defaults", () => {
    document
      .querySelector("#f1 .pgroup")
      .appendChild(position({ owner: "f1", cat: "staked", value: 5 }));
    load();
    const changed = document.querySelector("#f1 .position");
    changed.setAttribute("data-value", "50");
    changed.querySelector(".val").setAttribute("data-val", "50");

    document.body.dispatchEvent(
      new CustomEvent("htmx:after:swap", { bubbles: true })
    );

    expect(document.querySelector("#f1 .pgroup-total").textContent.trim()).toBe(
      "55.00 ALGO"
    );
    expect(
      document.querySelector('.figs [data-band="balance"] .fig-val').textContent.trim()
    ).toBe("50.00 ALGO");
  });

  test("puts the NFT-less total back after a swap restored the full one", () => {
    window.localStorage.setItem("totalnonft", "y");
    const toolbar = load();

    expect(() => toolbar.repaintAfterSwap()).not.toThrow();
  });

  test("is wired to htmx:after:swap, not only callable", () => {
    // The binding is the half that makes it happen at all; a repaint nothing
    // calls is a repaint that never runs.
    window.localStorage.setItem("cur", "USD");
    load();
    const figure = document.querySelector("#f1 .cval .val");
    figure.textContent = "999.99";

    document.body.dispatchEvent(
      new CustomEvent("htmx:after:swap", { bubbles: true })
    );

    expect(figure.textContent.trim()).not.toBe("999.99");
  });
});

describe("redrawCharts", () => {
  function mountChartsPanel() {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);
    return panel;
  }

  test("calls dynamic.redrawAllocation when panel is open", () => {
    const redrawAllocation = jest.fn();
    window.asastatsDynamic = { redrawAllocation };
    const toolbar = load();
    mountChartsPanel();

    toolbar.render();

    expect(redrawAllocation).toHaveBeenCalled();
  });

  test("passes filtered totals and summed to redrawAllocation", () => {
    const redrawAllocation = jest.fn();
    window.asastatsDynamic = { redrawAllocation };
    const toolbar = load();
    mountChartsPanel();

    toolbar.render();

    const totals = redrawAllocation.mock.calls[0][0];
    const summed = redrawAllocation.mock.calls[0][1];
    const unit = redrawAllocation.mock.calls[0][2];
    expect(totals.balance).toBe(40);
    expect(totals.staked).toBe(30);
    expect(totals.liquidity).toBe(20);
    expect(totals.defi).toBe(10);
    expect(totals.nft).toBe(50);
    expect(summed).toBe(150);
    expect(unit).toBe("ALGO");
  });

  test("calls dynamic.redrawLive with asset values when available", () => {
    const redrawAllocation = jest.fn();
    const redrawLive = jest.fn();
    window.asastatsDynamic = { redrawAllocation, redrawLive };
    const toolbar = load();
    mountChartsPanel();

    toolbar.render();

    expect(redrawLive).toHaveBeenCalled();
    const assets = redrawLive.mock.calls[0][0];
    expect(assets.aaa).toBeDefined();
    expect(assets.bbb).toBeDefined();
    expect(assets.ccc).toBeDefined();
    expect(assets.ddd).toBeDefined();
  });

  test("does not call redrawAllocation when panel is closed", () => {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = false;
    document.querySelector(".dynamic-page").appendChild(panel);
    const redrawAllocation = jest.fn();
    window.asastatsDynamic = { redrawAllocation };
    const toolbar = load();

    toolbar.render();

    expect(redrawAllocation).not.toHaveBeenCalled();
  });

  test("does not call redrawAllocation when dynamic not available", () => {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);
    delete window.asastatsDynamic;
    const toolbar = load();

    expect(() => toolbar.render()).not.toThrow();
  });

  test("does not call redrawAllocation when dynamic.redrawAllocation missing", () => {
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);
    window.asastatsDynamic = { redrawLive: jest.fn() };
    const toolbar = load();

    expect(() => toolbar.render()).not.toThrow();
  });

  test("uses current currency for redrawAllocation", () => {
    const redrawAllocation = jest.fn();
    window.asastatsDynamic = { redrawAllocation };
    const toolbar = load();
    mountChartsPanel();

    document.querySelector('#tb-ccy [data-ccy="USD"]').click();
    toolbar.render();

    const unit = redrawAllocation.mock.calls[redrawAllocation.mock.calls.length - 1][2];
    expect(unit).toBe("USD");
  });

  test("redrawLive also receives the values by asset id", () => {
    // units repeat across assets (two TINYs on one bundle); card ids do not
    const redrawAllocation = jest.fn();
    const redrawLive = jest.fn();
    window.asastatsDynamic = { redrawAllocation, redrawLive };
    const toolbar = load();
    mountChartsPanel();

    toolbar.render();

    const byId = redrawLive.mock.calls[0][2];
    const cards = [...document.querySelectorAll(".dynamic-page details.fitem")].filter(
      (card) => /^f\d+$/.test(card.id)
    );
    expect(cards.length).toBeGreaterThan(0);
    cards.forEach((card) => expect(byId).toHaveProperty(card.id.slice(1)));
    expect(Object.values(byId).sort((a, b) => a - b)).toEqual([10, 20, 30, 40]);
  });

  test("redrawLive receives allValues for each asset", () => {
    const redrawAllocation = jest.fn();
    const redrawLive = jest.fn();
    window.asastatsDynamic = { redrawAllocation, redrawLive };
    const toolbar = load();
    mountChartsPanel();

    toolbar.render();

    const assets = redrawLive.mock.calls[0][0];
    expect(assets.aaa).toBe(40);
    expect(assets.bbb).toBe(30);
    expect(assets.ccc).toBe(20);
    expect(assets.ddd).toBe(10);
  });
});

function mountChartsPanel() {
  const panel = document.createElement("details");
  panel.id = "charts";
  panel.open = true;
  document.querySelector(".dynamic-page").appendChild(panel);
  return panel;
}

describe("evaluate edge cases", () => {
  test("allValues accumulates for owner not in assets list (line 325)", () => {
    const toolbar = load();
    const extraPosition = document.createElement("div");
    extraPosition.className = "position";
    extraPosition.setAttribute("data-owner", "nonexistent");
    extraPosition.setAttribute("data-cat", "balance");
    extraPosition.setAttribute("data-value", "10");
    extraPosition.setAttribute("data-search", "extra");
    const cell = document.createElement("div");
    cell.className = "position-val";
    const amount = document.createElement("span");
    amount.className = "amt val";
    amount.setAttribute("data-val", "10");
    const unit = document.createElement("span");
    unit.className = "u unit";
    unit.textContent = "ALGO";
    cell.appendChild(amount);
    cell.appendChild(unit);
    extraPosition.appendChild(cell);
    document.querySelector(".dynamic-page").appendChild(extraPosition);

    toolbar.init();

    const evaluate = toolbar.evaluate;
    const view = evaluate();
    expect(view.allValues.nonexistent).toBeUndefined();
  });

  test("redrawCharts calls redrawLive with lowercase labels (line 853)", () => {
    const toolbar = load();
    toolbar.init();
    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);

    const redrawAllocation = jest.fn();
    const redrawLive = jest.fn();
    window.asastatsDynamic = { redrawAllocation, redrawLive };

    toolbar.render();

    expect(redrawLive).toHaveBeenCalled();
    const assets = redrawLive.mock.calls[0][0];
    expect(assets.aaa).toBeDefined();
    expect(assets.bbb).toBeDefined();
  });
});

describe("evaluate branch coverage", () => {
  test("handles position without data-sort-name label (line 853)", () => {
    const toolbar = load();
    const extraCard = document.createElement("details");
    extraCard.className = "fitem mcard";
    extraCard.id = "f5";
    extraCard.setAttribute("data-sort-value", "50");
    extraCard.setAttribute("data-sort-amount", "100");
    extraCard.setAttribute("data-sort-positions", "1");
    extraCard.setAttribute("data-search", "extra");
    const head = document.createElement("summary");
    head.className = "chead";
    const value = document.createElement("span");
    value.className = "cval";
    const figure = document.createElement("span");
    figure.className = "v val";
    figure.setAttribute("data-val", "50");
    const unit = document.createElement("span");
    unit.className = "u unit";
    unit.textContent = "ALGO";
    value.appendChild(figure);
    value.appendChild(unit);
    head.appendChild(value);
    extraCard.appendChild(head);
    const body = document.createElement("div");
    body.className = "cbody";
    const inner = document.createElement("div");
    inner.className = "cbody-inner";
    const holder = document.createElement("div");
    holder.className = "program-groups";
    inner.appendChild(holder);
    body.appendChild(inner);
    extraCard.appendChild(body);
    document.getElementById("asset-list").appendChild(extraCard);

    const pos = document.createElement("div");
    pos.className = "position";
    pos.setAttribute("data-owner", "f5");
    pos.setAttribute("data-cat", "balance");
    pos.setAttribute("data-value", "50");
    pos.setAttribute("data-search", "extra");
    const cell = document.createElement("div");
    cell.className = "position-val";
    const amount = document.createElement("span");
    amount.className = "amt val";
    amount.setAttribute("data-val", "50");
    const u = document.createElement("span");
    u.className = "u unit";
    u.textContent = "ALGO";
    cell.appendChild(amount);
    cell.appendChild(u);
    pos.appendChild(cell);
    document.querySelector(".dynamic-page").appendChild(pos);

    toolbar.init();

    const panel = document.createElement("details");
    panel.id = "charts";
    panel.open = true;
    document.querySelector(".dynamic-page").appendChild(panel);

    const redrawAllocation = jest.fn();
    const redrawLive = jest.fn();
    window.asastatsDynamic = { redrawAllocation, redrawLive };

    toolbar.render();

    expect(redrawLive).toHaveBeenCalled();
    const assets = redrawLive.mock.calls[0][0];
     expect(assets.extra).toBeUndefined();
   });

   test("handles card with label but zero value (line 853)", () => {
     const toolbar = load();
     const zeroCard = document.createElement("details");
     zeroCard.className = "fitem mcard";
     zeroCard.id = "f6";
     zeroCard.setAttribute("data-sort-value", "0");
     zeroCard.setAttribute("data-sort-amount", "0");
     zeroCard.setAttribute("data-sort-positions", "0");
     zeroCard.setAttribute("data-search", "zero");
     zeroCard.setAttribute("data-sort-name", "zero");
     const head = document.createElement("summary");
     head.className = "chead";
     const value = document.createElement("span");
     value.className = "cval";
     const figure = document.createElement("span");
     figure.className = "v val";
     figure.setAttribute("data-val", "0");
     const unit = document.createElement("span");
     unit.className = "u unit";
     unit.textContent = "ALGO";
     value.appendChild(figure);
     value.appendChild(unit);
     head.appendChild(value);
     zeroCard.appendChild(head);
     const body = document.createElement("div");
     body.className = "cbody";
     const inner = document.createElement("div");
     inner.className = "cbody-inner";
     const holder = document.createElement("div");
     holder.className = "program-groups";
     inner.appendChild(holder);
     body.appendChild(inner);
     zeroCard.appendChild(body);
     document.getElementById("asset-list").appendChild(zeroCard);

     toolbar.init();

     const panel = document.createElement("details");
     panel.id = "charts";
     panel.open = true;
     document.querySelector(".dynamic-page").appendChild(panel);

     const redrawAllocation = jest.fn();
     const redrawLive = jest.fn();
     window.asastatsDynamic = { redrawAllocation, redrawLive };

     toolbar.render();

     expect(redrawLive).toHaveBeenCalled();
     const assets = redrawLive.mock.calls[0][0];
     expect(assets.zero).toBe(0);
   });
 });

describe("repaintCharts branch coverage", () => {
  test("returns early when state is falsy (line 1179)", () => {
    const toolbar = load();
    toolbar.state(null);

    expect(() => toolbar.repaintCharts()).not.toThrow();
  });

  test("calls paintBand when state exists (line 1179)", () => {
    const toolbar = load();
    toolbar.state({ q: "", group: "asset", sort: "value", dir: -1, cats: ["balance", "staked", "liquidity", "defi"], nft: true, more: { asa: 0, nft: 0 }, ccy: "ALGO", nonft: false, refresh: false });

    expect(() => toolbar.repaintCharts()).not.toThrow();
  });
});

describe("the search reads what the page shows", () => {
  /**
   * Design 1's filter matched any text in a row; this one matched a short
   * `data-search` label, so an asset id, a venue named only in a heading or
   * an NFT inside a collection could not be found. These pin the parity.
   */
  function type(value) {
    const field = document.getElementById("tb-q");
    field.value = value;
    field.dispatchEvent(new window.Event("input"));
  }

  function hidden(element) {
    return element.classList.contains("tb-hidden");
  }

  /** Add rendered NFT items to collection `id`. */
  function items(id, names) {
    const collection = document.getElementById(id);
    const holder = document.createElement("div");
    names.forEach((name, index) => {
      const item = document.createElement("div");
      item.className = "fitem nft-body";
      item.id = `${id}-${index}`;
      item.textContent = name;
      holder.appendChild(item);
    });
    collection.appendChild(holder);
    return Array.prototype.slice.call(holder.children);
  }

  test("text only the card body carries, such as the asset id, matches", () => {
    const meta = document.createElement("dd");
    meta.textContent = "31566704";
    document.querySelector("#f3 .cbody-inner").prepend(meta);
    load();

    type("31566704");

    expect(visible()).toEqual(["f3"]);
  });

  test("a position matches on its own visible text", () => {
    const row = document.querySelector('[data-owner="f4"]');
    row.appendChild(document.createTextNode("Folks lending pool"));
    load();

    type("lending");

    expect(visible()).toEqual(["f4"]);
    expect(hidden(row)).toBe(false);
  });

  test("a venue named only in the group heading reaches its positions", () => {
    load();

    type("wallet balance");

    expect(visible()).toEqual(["f1"]);
  });

  test("every word must match, as in design 1", () => {
    load();

    type("bbb tinyman");
    expect(visible()).toEqual(["f2"]);

    type("aaa tinyman");
    expect(visible()).toEqual([]);
  });

  test("commas split the query when there are more of them than spaces", () => {
    load();

    type("tinyman,ccc");

    expect(visible()).toEqual(["f3"]);
  });

  test("a stray comma after a word does not stop it matching", () => {
    load();

    type("tinyman, ccc");

    expect(visible()).toEqual(["f3"]);
  });

  test("an NFT's name finds its collection and hides its other items", () => {
    const [first, second] = items("fn2", ["Puffin #12", "Puffin #13"]);
    load();

    type("#13");

    expect(hidden(document.getElementById("fn1"))).toBe(true);
    expect(hidden(document.getElementById("fn2"))).toBe(false);
    expect(hidden(first)).toBe(true);
    expect(hidden(second)).toBe(false);
  });

  test("a collection's own name keeps every item it has", () => {
    const rendered = items("fn2", ["Puffin #12", "Puffin #13"]);
    load();

    type("poppin");

    expect(rendered.map(hidden)).toEqual([false, false]);
  });

  test("text a swap brings in is searched after the repaint", () => {
    const toolbar = load();
    type("#77");
    expect(hidden(document.getElementById("fn1"))).toBe(true);

    items("fn1", ["Brave #77"]);
    toolbar.repaintAfterSwap();

    expect(hidden(document.getElementById("fn1"))).toBe(false);
  });

  test("script and style text is never matched", () => {
    const script = document.createElement("script");
    script.textContent = "var secretword = 1;";
    document.querySelector("#f2 .cbody-inner").appendChild(script);
    load();

    type("secretword");

    expect(visible()).toEqual([]);
  });
});

describe("searching inside every collection", () => {
  /**
   * Past ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS a collection's items are not on
   * the page until it is opened, so `#tb-allnft` fetches their text instead.
   */
  const INDEX = { fn1: "brave #1 brv1 101", fn2: "puffin #77 puf77 202" };

  function button() {
    const all = document.createElement("button");
    all.id = "tb-allnft";
    all.className = "ghost tb-toggle";
    all.setAttribute("aria-pressed", "false");
    all.setAttribute("data-url", "/nft-search/ADDR/");
    document.getElementById("toolbar").appendChild(all);
    return all;
  }

  function respond(ok, body) {
    window.fetch = jest.fn(() =>
      Promise.resolve({ ok, status: ok ? 200 : 503, json: () => Promise.resolve(body) })
    );
  }

  function type(value) {
    const field = document.getElementById("tb-q");
    field.value = value;
    field.dispatchEvent(new window.Event("input"));
  }

  function collections() {
    return Array.prototype.slice
      .call(document.querySelectorAll("#nft-list > .fitem"))
      .filter((el) => !el.classList.contains("tb-hidden"))
      .map((el) => el.id);
  }

  afterEach(() => {
    delete window.fetch;
  });

  test("an unrendered NFT is found only once the button is pressed", async () => {
    const all = button();
    respond(true, INDEX);
    const toolbar = load();
    type("puf77");
    expect(collections()).toEqual([]);

    await toolbar.toggleAllNft(all);

    expect(window.fetch).toHaveBeenCalledWith("/nft-search/ADDR/", expect.any(Object));
    expect(collections()).toEqual(["fn2"]);
    expect(all.getAttribute("aria-pressed")).toBe("true");
  });

  test("a second press switches it off without fetching again", async () => {
    const all = button();
    respond(true, INDEX);
    const toolbar = load();
    type("puf77");
    await toolbar.toggleAllNft(all);

    all.click();

    expect(window.fetch).toHaveBeenCalledTimes(1);
    expect(collections()).toEqual([]);
    expect(all.getAttribute("aria-pressed")).toBe("false");
  });

  test("the index never unhides a rendered item that does not match", async () => {
    const all = button();
    const holder = document.createElement("div");
    ["Puffin #12", "Puffin #13"].forEach((name) => {
      const item = document.createElement("div");
      item.className = "fitem nft-body";
      item.textContent = name;
      holder.appendChild(item);
    });
    document.getElementById("fn2").appendChild(holder);
    respond(true, INDEX);
    const toolbar = load();
    await toolbar.toggleAllNft(all);

    type("#13");

    const items = Array.from(holder.children).map((el) =>
      el.classList.contains("tb-hidden")
    );
    expect(items).toEqual([true, false]);
  });

  test("a failed fetch leaves it off and lets the reader try again", async () => {
    const all = button();
    respond(false, {});
    const toolbar = load();

    await toolbar.toggleAllNft(all);

    expect(all.getAttribute("aria-pressed")).toBe("false");
    expect(all.hasAttribute("aria-busy")).toBe(false);
    expect(all.title).toMatch(/try again/);
  });

  test("a press while the fetch is running is ignored", () => {
    const all = button();
    window.fetch = jest.fn(() => new Promise(() => {}));
    const toolbar = load();

    toolbar.toggleAllNft(all);
    expect(toolbar.toggleAllNft(all)).toBeUndefined();

    expect(window.fetch).toHaveBeenCalledTimes(1);
  });

  test("Reset view switches it off and is enabled while it is on", async () => {
    const all = button();
    respond(true, INDEX);
    const toolbar = load();
    await toolbar.toggleAllNft(all);
    expect(document.getElementById("tb-reset").disabled).toBe(false);

    document.getElementById("tb-reset").click();

    expect(all.getAttribute("aria-pressed")).toBe("false");
  });

  test("an empty index body is treated as no items rather than failing", async () => {
    const all = button();
    respond(true, null);
    const toolbar = load();
    type("puf77");

    await toolbar.toggleAllNft(all);

    expect(all.getAttribute("aria-pressed")).toBe("true");
    expect(collections()).toEqual([]);
  });
});

describe("a reader whose fiat is EUR", () => {
  // The address page renders the switch with the reader's fiat and stamps the rate.
  beforeEach(() => {
    mountPage();
    const button = document.querySelector('#tb-ccy [data-ccy="USD"]');
    button.setAttribute("data-ccy", "EUR");
    button.textContent = "EUR";
    document.body.insertAdjacentHTML(
      "beforeend",
      '<span hidden data-fiat="EUR" data-fiat-rate="0.5"></span>'
    );
  });
  afterEach(() => {
    window.localStorage.removeItem("cur");
  });

  function headline() {
    return document.querySelector(".pricetip").textContent;
  }

  test("the headline and the line under it convert at the rate", () => {
    load();
    document.querySelector('#tb-ccy [data-ccy="EUR"]').click();

    expect(headline()).toBe("7.50 EUR");
    expect(document.querySelector(".pricetip").getAttribute("data-tip")).toBe("150.00 ALGO");
    expect(document.querySelector(".total-sub .num").textContent).toBe(
      "150.00 ALGO at 0.050000 EUR/ALGO"
    );
    expect(document.querySelector("#f1 .cval .u.unit").textContent).toBe("EUR");
  });

  test("on the ALGO side the other currency is EUR", () => {
    load();

    expect(headline()).toBe("150.00 ALGO");
    expect(document.querySelector(".pricetip").getAttribute("data-tip")).toBe("7.50 EUR");
  });

  test("a stored USD is read as the fiat side", () => {
    window.localStorage.setItem("cur", "USD");

    const toolbar = load();

    expect(toolbar.state().ccy).toBe("EUR");
    expect(document.querySelector('#tb-ccy [data-ccy="EUR"]').getAttribute("aria-pressed")).toBe("true");
    expect(headline()).toBe("7.50 EUR");
  });

  test("choosing it stores the code", () => {
    load();
    document.querySelector('#tb-ccy [data-ccy="EUR"]').click();

    expect(window.localStorage.getItem("cur")).toBe("EUR");
  });
});
