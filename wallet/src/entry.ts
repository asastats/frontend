/**
 * @file bundle.js: loads main.ts once the page can use a wallet. Nothing may import this file (docs/logbook.md).
 */

/** What main.ts mounts on; a new mount point has to be added here, or it never starts. */
const MOUNTS = [
  "#wallet-connect",
  '[id^="wallet-"]',
  "#evm-wallet-connect",
  "#connected-addresses",
  "#id-swap-swap",
  "#id-swap-enabled",
  "#id-dustsweep",
  "#id-dao-vote-panel",
].join(", ");

/** Whether main.ts has been asked for. */
let started = false;

/** Load main.ts, once. */
function start(): void {
  if (started) return;
  started = true;
  void import("./main");
}

/** The sign-in dialog of base.html, on every signed-out page. */
function signIn(): HTMLDialogElement | null {
  return document.querySelector<HTMLDialogElement>("#modalLogin");
}

/** Load main.ts if a mount point is here, except one inside the closed sign-in dialog. */
function check(): void {
  const dialog = signIn();
  const mounts = Array.from(document.querySelectorAll(MOUNTS));
  if (mounts.some((mount) => dialog?.open || !dialog?.contains(mount))) start();
}

// The app finishes interrupted wallet steps on any page, so it loads as before.
if (document.documentElement.classList.contains("in-app") || (window as any).__WALLET_TEST__) {
  start();
} else {
  check();
  // The swap and sweep markers arrive by htmx after the page.
  document.body.addEventListener("htmx:after:settle", check);
  const dialog = signIn();
  if (dialog) new MutationObserver(check).observe(dialog, { attributeFilter: ["open"] });
}
