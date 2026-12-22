import { readFileSync } from "fs";
import { join } from "path";

const loaded = jest.fn();

jest.mock("./main", () => {
  loaded();
  return {};
});

const DIALOG = '<dialog id="modalLogin"><div id="wallet-connect"><div id="wallet-pera"></div></div></dialog>';

/** Run entry.ts on `body`, as a page would. */
async function open(body: string): Promise<void> {
  document.body.innerHTML = body;
  await import("./entry");
  await settle();
}

const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

beforeEach(() => {
  jest.resetModules();
  loaded.mockClear();
  document.documentElement.className = "";
  delete (window as any).__WALLET_TEST__;
});

describe("entry", () => {
  it.each([
    '<div id="wallet-connect"></div>',
    '<div id="wallet-pera"></div>',
    '<div id="evm-wallet-connect"></div>',
    '<div id="connected-addresses"></div>',
    '<div id="id-swap-swap"></div>',
    '<span id="id-swap-enabled"></span>',
    '<div id="id-dustsweep"></div>',
    '<div id="id-dao-vote-panel"></div>',
    `${DIALOG}<div id="wallet-connect"></div>`,
  ])("loads main.ts at once for %s", async (body) => {
    await open(body);
    expect(loaded).toHaveBeenCalledTimes(1);
  });

  it.each(["<p>about</p>", DIALOG])("does not load main.ts for %s", async (body) => {
    await open(body);
    document.body.dispatchEvent(new Event("htmx:after:settle"));
    await settle();
    expect(loaded).not.toHaveBeenCalled();
  });

  it("loads main.ts when the sign-in dialog opens, once", async () => {
    await open(DIALOG);
    const dialog = document.querySelector("dialog")!;
    for (const state of [true, false, true]) {
      dialog.toggleAttribute("open", state);
      await settle();
    }
    expect(loaded).toHaveBeenCalledTimes(1);
  });

  it("loads main.ts when htmx brings a swap or sweep in", async () => {
    await open(DIALOG);
    document.body.insertAdjacentHTML("beforeend", '<span id="id-swap-enabled"></span>');
    document.body.dispatchEvent(new Event("htmx:after:settle"));
    await settle();
    expect(loaded).toHaveBeenCalledTimes(1);
  });

  it("loads main.ts on every page of the app", async () => {
    document.documentElement.className = "in-app";
    await open(DIALOG);
    expect(loaded).toHaveBeenCalledTimes(1);
  });

  it("knows every mount point the bootstraps look for", () => {
    const read = (name: string) => readFileSync(join(__dirname, name), "utf8");
    const gates = [
      ...read("swapBootstrap.ts").match(/const WALLET_ENTRIES = \[(.*?)\]/s)![1].match(/#[\w-]+/g)!,
      read("voteBootstrap.ts").match(/const PANEL = "(#[\w-]+)"/)![1],
      ...["evmBootstrap.ts", "manageBootstrap.ts"].map(
        (name) => read(name).match(/doc\.querySelector<HTMLElement>\("(#[\w-]+)"\)/)![1]
      ),
    ];
    expect(gates).toHaveLength(6);
    gates.forEach((gate) => expect(read("entry.ts")).toContain(`"${gate}"`));
  });

  it("loads main.ts for the mock wallet of the browser tests", async () => {
    (window as any).__WALLET_TEST__ = true;
    await open("<p>authorize</p>");
    expect(loaded).toHaveBeenCalledTimes(1);
  });
});
