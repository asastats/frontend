import { WalletManager } from "@txnlab/use-wallet";
import { createWalletManager } from "./walletAdapters";
import { gettext } from "./i18n";
import { WalletComponent } from "./walletComponent";
import { install as installTestHarness } from "./walletTestHarness";
import { initEvm } from "./evmBootstrap";
import { initManageAddresses } from "./manageBootstrap";
import { initSwapBridge } from "./swapBootstrap";
import { initVotePanel } from "./voteBootstrap";
import {
  RESUMABLE,
  inApp,
  installLogoutForget,
  offerSignIn,
  resumeStep,
  say,
  type Resumed,
} from "./walletResume";

/** Default mount point of the walletauth API (overridable via data attribute). */
const DEFAULT_API_BASE = "/api/v2/wallet";

/** The CSRF token, from the cookie or the page's hidden input. */
function csrfToken(): string {
  return (
    document.cookie.match("(^|;)\\s*csrftoken\\s*=\\s*([^;]+)")?.pop() ||
    document.querySelector<HTMLInputElement>('input[name="csrfmiddlewaretoken"]')?.value ||
    ""
  );
}

/**
 * Bootstraps the wallet-connect experience on the website authorize page.
 *
 * Initializes only when wallet card elements are present, fetches the list of
 * supported wallets from the backend, builds a mainnet `WalletManager`, binds a
 * `WalletComponent` per wallet, and resumes any prior sessions. There is no
 * network selector: website authorizes on mainnet only.
 */
export class App {
  /** The wallet manager, or null until {@link App.init} runs. */
  walletManager: WalletManager | null = null;
  /** Bound wallet components, retained for cleanup. */
  private walletComponents: WalletComponent[] = [];
  /** Resolved walletauth API base path. */
  private apiBase: string = DEFAULT_API_BASE;

  /** Installs the logout hook; `init` is started by the bootstrap below. */
  constructor() {
    installLogoutForget();
  }

  /**
   * Initializes wallets and binds components.
   *
   * No-ops on pages without wallet cards. On failure it reveals the
   * `#app-error` element if present and logs the error.
   */
  async init() {
    try {
      /** Root carrying optional `data-api-base`; also gates initialization. */
      const container = document.querySelector<HTMLElement>("#wallet-connect");
      /** Whether any wallet card exists on this page. */
      const hasWalletElements =
        !!container || document.querySelector('[id^="wallet-"]') !== null;
      if (!hasWalletElements) {
        return;
      }
      this.apiBase = container?.dataset.apiBase || DEFAULT_API_BASE;

      const walletsResponse = await fetch(`${this.apiBase}/wallets/`);
      if (!walletsResponse.ok) {
        throw new Error("Failed to fetch supported wallets");
      }
      /** Backend wallet descriptors: `[{ id, name }, ...]`. */
      const walletsData = await walletsResponse.json();

      // Before the manager loads its stored state: a resumed connect is stored for it.
      const resumed = await this.resume();

      this.walletManager = createWalletManager(walletsData);

      walletsData.forEach((walletData: any) => {
        /** The use-wallet wallet instance for this id. */
        const wallet = this.walletManager!.getWallet(walletData.id);
        if (wallet) {
          /** The wallet's card root, if rendered on this page. */
          const walletEl = document.getElementById(`wallet-${wallet.id}`);
          if (walletEl) {
            const component = new WalletComponent(
              wallet,
              this.walletManager!,
              this.apiBase
            );
            component.bind(walletEl);
            this.walletComponents.push(component);
          }
        }
      });

      // Before resumeSessions: it waits for every wallet, and one can take long in the app.
      this.explain(resumed);
      await this.walletManager.resumeSessions();

      // Not beforeunload: a wallet hand-off (wc:) fires it and keeps the page (docs/logbook.md)
      window.addEventListener("pagehide", (event: PageTransitionEvent) => {
        if (!event.persisted) this.walletComponents.forEach((c) => c.destroy?.());
      });
    } catch (error) {
      console.error("Error initializing wallet app:", error);
      /** Optional page-level error banner. */
      const errorDiv = document.getElementById("app-error");
      if (errorDiv) {
        errorDiv.style.display = "block";
      }
    }
  }

  /**
   * In the app, finish a step the phone interrupted (walletResume.ts).
   *
   * @returns what was found.
   */
  private async resume(): Promise<Resumed> {
    if (!inApp()) return { kind: "none" };
    const pending = document.querySelector("[data-notice]")?.closest('[id^="wallet-"]');
    const wallet = pending?.id.replace(/^wallet-/, "");
    if (wallet && RESUMABLE[wallet]) {
      // Translators: wallet is a wallet name such as Pera.
      say(document, wallet, gettext("Checking %(wallet)s's answer…", { wallet: RESUMABLE[wallet].name }));
    }
    return resumeStep(window.location.href);
  }

  /**
   * Tell the reader how the resumed step ended.
   *
   * @param resumed - from {@link App.resume}.
   */
  private explain(resumed: Resumed) {
    if (resumed.kind === "connected") {
      /** The card's own next-step label: "Sign in" on login, "Authorize address" when linking. */
      const next = document.getElementById(`auth-button-${resumed.wallet}`)?.textContent?.trim() || gettext("Sign in");
      // Translators: wallet is a wallet name; next is the label of the button to tap, such as "Sign in".
      say(
        document,
        resumed.wallet,
        gettext("%(wallet)s is connected. Tap %(next)s to finish.", { wallet: RESUMABLE[resumed.wallet].name, next })
      );
    } else if (resumed.kind === "signed") {
      offerSignIn(document, resumed.step, resumed.signed, csrfToken());
    } else if (resumed.kind === "lost") {
      say(
        document,
        resumed.wallet,
        gettext("%(wallet)s did not answer in time, so that step did not finish. Please connect again.", {
          wallet: RESUMABLE[resumed.wallet].name,
        })
      );
    }
  }
}

/* istanbul ignore next -- bootstrap glue; App.init is tested directly */
{
  // entry.ts imports this module after DOMContentLoaded has usually fired.
  const app = new App();
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => void app.init());
  } else {
    void app.init();
  }
}

/* istanbul ignore next -- bootstrap glue; orchestration is tested in evmBootstrap.test */
{
  // Mount the EVM/xChain wallet UI when present. No-ops on pages without the
  // `#evm-wallet-connect` container, so it is safe to run everywhere.
  const bootstrapEvm = () => {
    void initEvm();
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapEvm);
  } else {
    bootstrapEvm();
  }
}

/* istanbul ignore next -- bootstrap glue; orchestration is tested in manageBridge.test */
{
  // Mount the connected-addresses manager when present. No-ops on pages without
  // the `#connected-addresses` container, so it is safe to run everywhere.
  const bootstrapManage = () => {
    void initManageAddresses();
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapManage);
  } else {
    bootstrapManage();
  }
}

/* istanbul ignore next -- bootstrap glue; orchestration is tested in swapBridge.test */
{
  // Mount wallet connection state when anything on the page needs it, and the
  // swap bridge when a swap entry is present. No-ops on pages with neither.
  const bootstrapSwap = () => {
    void initSwapBridge();
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapSwap);
  } else {
    bootstrapSwap();
  }
  // The #id-swap-enabled marker is a non-cached htmx partial (hx-trigger="load"
  // in address.html), so it arrives after DOMContentLoaded. Re-attempt whenever
  // htmx settles new content, until this page's needs are met.
  //
  // The guard that used to live here -- `if (!window.asastatsSwap)` -- cannot
  // ask the question any more: a page carrying only the dust sweep publishes
  // wallet state and no swap bridge, so that condition would be true forever
  // and re-resume the wallet on every settle. `initSwapBridge` owns the
  // decision now, because it is the half that knows what this page asked for.
  // `htmx:after:settle` is htmx 4's spelling; htmx 2 called it
  // `htmx:afterSettle` and fires nothing under the new name. This bundle is
  // vendored into the Django static tree as a built artifact, so a page serving
  // htmx 4 against a stale bundle would simply never re-init the swap bridge -
  // no error, just a Swap button and a Dust Sweep button that never wire up,
  // because the entry partial arrives by htmx swap after DOMContentLoaded.
  document.body.addEventListener("htmx:after:settle", () => {
    void initSwapBridge();
  });
}

/* istanbul ignore next -- bootstrap glue; orchestration is tested in voteBootstrap.test */
{
  // The DAO vote panel; a no-op on pages without #id-dao-vote-panel.
  const bootstrapVote = () => {
    void initVotePanel();
  };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapVote);
  } else {
    bootstrapVote();
  }
}

// Test-only: when the page sets `window.__WALLET_TEST__` (emitted solely under
// settings.WALLET_TEST_MODE), install the mock wallet harness synchronously so
// `window.__installMockWallet` is defined by the time bundle.js finishes
// executing -- before Selenium regains control. The harness is inert (never
// installed) when the flag is absent, so production is unaffected.
if ((window as any).__WALLET_TEST__) {
  installTestHarness();
}
