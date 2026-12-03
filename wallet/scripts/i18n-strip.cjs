#!/usr/bin/env node
// Writes the wallet's sources without types into website/wallet_i18n/ for
// `makemessages -d djangojs`; `--clean` removes it. See docs/logbook.md.
// TypeScript, not esbuild: esbuild drops the "Translators:" comments.
const fs = require("fs");
const path = require("path");
const ts = require("typescript");

const SRC = path.join(__dirname, "..", "src");
const OUT = path.join(__dirname, "..", "..", "website", "wallet_i18n");
const SKIP = /(\.test\.ts|\.d\.ts|^setupTests\.ts|^walletTestHarness\.ts)$/;

function sources(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return sources(full);
    return entry.name.endsWith(".ts") && !SKIP.test(entry.name) ? [full] : [];
  });
}

fs.rmSync(OUT, { recursive: true, force: true });
if (process.argv.includes("--clean")) process.exit(0);

for (const file of sources(SRC)) {
  const { outputText } = ts.transpileModule(fs.readFileSync(file, "utf8"), {
    // ES2015: the plainest output for xgettext 0.21 to parse.
    compilerOptions: { target: ts.ScriptTarget.ES2015, removeComments: false },
    fileName: file,
  });
  const target = path.join(OUT, path.relative(SRC, file)).replace(/\.ts$/, ".js");
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, outputText);
}
console.log(`wallet sources stripped into ${path.relative(process.cwd(), OUT) || OUT}`);
