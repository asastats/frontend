/**
 * @jest-environment jsdom
 */

"use strict";

require("../static/js/byaddress.js");

const ByAddress = window.ByAddress;

const A = "EP2YRTCL3SAA7HYG7KKWUC6ZH36SLYIKOX4FORKXZLUUQASP5JDJP4UU5A";
const B = "B".repeat(58);
const ALGO = { id: 0, unit: "ALGO", name: "Algo", decimals: 6 };
const USDC = { id: 31566704, unit: "USDC", name: "USDC", decimals: 6 };
const NFT = { id: 5, unit: "", name: 'Odd, "quoted"', decimals: 0 };

function wallet(address, assets) {
  return { address, assets };
}

function holding(asset, amount, value) {
  return { ...asset, amount, value };
}

const WALLETS = [
  wallet(A, [holding(ALGO, 169514449, "169.514449"), holding(USDC, 2500000, "11.2")]),
  wallet(B, [holding(ALGO, 1000000, "1"), holding(NFT, 1, "0")]),
];

function page() {
  document.body.innerHTML =
    '<div class="byaddress" data-byaddress-url="/' +
    "H".repeat(40) +
    '/wallets/0/"><button class="byaddress-load">By address</button>' +
    '<button class="byaddress-csv" hidden>Download CSV</button>' +
    '<div class="byaddress-table"></div><p class="byaddress-note"></p></div>' +
    '<button class="byaddress-load" id="stray">x</button>';
  return document.querySelector(".byaddress");
}

function answer(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: () => Promise.resolve(body) });
}

function reply(index, address, assets, extra = {}) {
  return answer({ index, count: 2, total_addresses: 2, address, total: "1", assets, ...extra });
}

const flush = async () => {
  for (let i = 0; i < 5; i += 1) await new Promise((resolve) => setTimeout(resolve, 0));
};

describe("byaddress.js", () => {
  afterEach(() => {
    document.body.innerHTML = "";
    delete window.fetch;
    delete window.asastatsNfdNames;
  });

  test("binds once, on the document", () => {
    const spy = jest.spyOn(document, "addEventListener");
    ByAddress.init();
    expect(spy).not.toHaveBeenCalled();
    expect(document.documentElement.hasAttribute("data-byaddress-bound")).toBe(true);
    spy.mockRestore();
  });

  test("formats base units without losing precision", () => {
    expect(ByAddress.units(169514449n, 6)).toBe("169.514449");
    expect(ByAddress.units(2500000n, 6)).toBe("2.5");
    expect(ByAddress.units(5n, 6)).toBe("0.000005");
    expect(ByAddress.units(3n, 0)).toBe("3");
    expect(ByAddress.units(-1500n, 3)).toBe("-1.5");
    expect(ByAddress.units(12345678901234567891n, 19)).toBe("1.2345678901234567891");
    expect(ByAddress.grouped("1234567.25")).toBe("1,234,567.25");
    expect(ByAddress.grouped("999")).toBe("999");
  });

  test("labels prefer the NFD name", () => {
    expect(ByAddress.label(A)).toBe("EP2YRT…UU5A");
    window.asastatsNfdNames = { [A]: "sam.algo" };
    expect(ByAddress.label(A)).toBe("sam.algo");
  });

  test("merges wallets into rows, richest first", () => {
    const rows = ByAddress.rows([WALLETS[0], undefined, WALLETS[1]]);
    expect(rows.map((row) => row.id)).toEqual([0, 31566704, 5]);
    expect(rows[0].amounts).toEqual({ [A]: 169514449n, [B]: 1000000n });
    expect(rows[0].value).toBeCloseTo(170.514449);
    expect(ByAddress.rowTotal(rows[0])).toBe(170514449n);
    const tie = ByAddress.rows([wallet(A, [holding(NFT, 1, "x"), holding({ ...NFT, id: 2 }, 1, "0")])]);
    expect(tie.map((row) => row.id)).toEqual([2, 5]);
    const same = ByAddress.rows([wallet(A, [holding(ALGO, 1, "1"), holding(ALGO, 2, "1")])]);
    expect(same[0].amounts[A]).toBe(3n);
  });

  test("writes a CSV with whole units and quoted fields", () => {
    const text = ByAddress.csv([WALLETS[0], undefined, WALLETS[1]]);
    expect(text.split("\n")).toEqual([
      "asset_id,unit,name," + A + "," + B + ",total,value_algo",
      "0,ALGO,Algo,169.514449,1,170.514449,170.514449",
      "31566704,USDC,USDC,2.5,,2.5,11.200000",
      '5,,"Odd, ""quoted""",,1,1,0.000000',
      "",
    ]);
  });

  test("draws the table with a column per address and a total", () => {
    const target = document.createElement("div");
    ByAddress.draw(target, WALLETS);
    const heads = [...target.querySelectorAll("th")].map((th) => th.textContent);
    expect(heads).toEqual(["Asset", "EP2YRT…UU5A", "BBBBBB…BBBB", "Total"]);
    expect(target.querySelector("th[title]").title).toBe(A);
    const first = [...target.querySelectorAll("tbody tr")[0].children].map((td) => td.textContent);
    expect(first).toEqual(["ALGO", "169.514449", "1", "170.514449"]);
    const odd = target.querySelectorAll("tbody tr")[2];
    expect(odd.firstElementChild.textContent).toBe('Odd, "quoted"');
    expect(odd.firstElementChild.title).toBe('#5 Odd, "quoted"');
    expect(odd.lastElementChild.title).toBe("0.00 ALGO");
    const bare = document.createElement("div");
    ByAddress.draw(bare, [wallet(A, [holding({ id: 9, unit: "", name: "", decimals: 0 }, 1, "0")])]);
    expect(bare.querySelector("tbody td").textContent).toBe("#9");
    expect(bare.querySelector("tbody td").title).toBe("#9");
  });

  test("loads every address on press, then offers the CSV", async () => {
    window.fetch = jest
      .fn()
      .mockReturnValueOnce(reply(0, A, WALLETS[0].assets))
      .mockReturnValueOnce(reply(1, B, WALLETS[1].assets));
    const box = page();
    box.querySelector(".byaddress-load").click();
    await flush();
    expect(window.fetch.mock.calls.map((call) => call[0])).toEqual([
      "/" + "H".repeat(40) + "/wallets/0/?assets=1",
      "/" + "H".repeat(40) + "/wallets/1/?assets=1",
    ]);
    expect(box.querySelectorAll("tbody tr")).toHaveLength(3);
    expect(box.querySelector(".byaddress-csv").hidden).toBe(false);
    expect(box.querySelector(".byaddress-note").textContent).toBe("");
    expect(box.byaddress).toHaveLength(2);
  });

  test("a missing assets list and a cut bundle are said", async () => {
    window.fetch = jest
      .fn()
      .mockReturnValueOnce(answer({ index: 0, count: 1, total_addresses: 60, address: A }));
    const box = page();
    await ByAddress.load(box);
    expect(box.querySelector(".byaddress-note").textContent).toBe("The first 1 addresses of 60.");
    expect(box.querySelectorAll("tbody tr")).toHaveLength(0);
  });

  test("a failed later address leaves its column out and says so", async () => {
    window.fetch = jest
      .fn()
      .mockReturnValueOnce(reply(0, A, WALLETS[0].assets))
      .mockReturnValueOnce(answer({}, 503));
    const box = page();
    await ByAddress.load(box);
    expect(box.querySelector(".byaddress-note").textContent).toMatch(/^Some addresses/);
    expect(box.querySelectorAll("thead th")).toHaveLength(3);
  });

  test("a failed first address stops and lets the reader retry", async () => {
    window.fetch = jest.fn(() => Promise.reject(new TypeError("offline")));
    const box = page();
    await ByAddress.load(box);
    expect(box.querySelector(".byaddress-note").textContent).toMatch(/^Some addresses/);
    expect(box.querySelector(".byaddress-load").disabled).toBe(false);
  });

  test.each([
    [403, true, /Asastatser/],
    [429, false, /Too many/],
  ])("a %s is said", async (status, disabled, text) => {
    window.fetch = jest.fn(() => answer(null, status));
    const box = page();
    await ByAddress.load(box);
    expect(box.querySelector(".byaddress-note").textContent).toMatch(text);
    expect(box.querySelector(".byaddress-load").disabled).toBe(disabled);
  });

  test("the CSV button saves the loaded table", () => {
    const box = page();
    box.byaddress = WALLETS;
    URL.createObjectURL = jest.fn(() => "blob:x");
    URL.revokeObjectURL = jest.fn();
    const click = jest.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    box.querySelector(".byaddress-csv").click();
    expect(click).toHaveBeenCalled();
    expect(URL.createObjectURL.mock.calls[0][0]).toBeInstanceOf(Blob);
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:x");
    ByAddress.save(page());
    click.mockRestore();
  });

  test("clicks elsewhere, and a button outside a box, do nothing", () => {
    window.fetch = jest.fn();
    page();
    document.getElementById("stray").click();
    document.body.click();
    document.dispatchEvent(new Event("click"));
    expect(window.fetch).not.toHaveBeenCalled();
  });
});
