// Headless smoke test of the SPA over the Chrome DevTools protocol (no npm deps; Node >= 22).
//   node smoke.mjs <base-url> <out-dir> [chrome-binary]
// Visits every page, collects JS exceptions / console errors, checks the page rendered (no error
// box unless expected), runs a few interactions, and writes a screenshot per page.
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const base = process.argv[2] || "http://127.0.0.1:8799/?mock=1";
const out = process.argv[3] || "/tmp/sx-shots";
const chrome = process.argv[4] || `${process.env.HOME}/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`;
mkdirSync(out, { recursive: true });
const port = 9300 + Math.floor(Math.random() * 500);
const proc = spawn(chrome, [`--remote-debugging-port=${port}`, "--headless", "--no-sandbox", "--disable-gpu", "--window-size=1440,1000", `--user-data-dir=/tmp/sx-chrome-${port}`, "about:blank"], { stdio: "ignore" });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let targets;
for (let i = 0; i < 50; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); break; } catch { await sleep(200); } }
const page = targets.find(t => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener("open", r));
let id = 0; const pending = new Map(); const errors = [];
ws.addEventListener("message", ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); return; }
  if (m.method === "Runtime.exceptionThrown") errors.push("EXC " + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
  if (m.method === "Runtime.consoleAPICalled" && (m.params.type === "error" || m.params.type === "assert")) errors.push("CONSOLE " + m.params.args.map(a => a.value ?? a.description).join(" "));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon/.test(m.params.entry.url || "")) errors.push("LOG " + m.params.entry.text + " " + (m.params.entry.url || ""));
});
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => { const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true }); return r.result?.result?.value; };
await send("Runtime.enable"); await send("Log.enable"); await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });

const shot = async (name, full) => {
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: !!full, clip: full ? { x: 0, y: 0, width: 1440, height: Math.min(3000, await ev("document.documentElement.scrollHeight")), scale: 1 } : undefined });
  writeFileSync(`${out}/${name}.png`, Buffer.from(r.result.data, "base64"));
};
const results = [];
async function visit(name, hash, opts = {}) {
  const before = errors.length;
  await send("Page.navigate", { url: base + hash });
  await sleep(opts.wait || 1800);
  if (opts.act) { await ev(opts.act); await sleep(opts.after || 1500); }
  const info = await ev(`(() => ({ title: document.title, main: (document.querySelector('main')||{}).innerText?.length || 0,
     errBoxes: Array.from(document.querySelectorAll('.err-box')).map(e => e.innerText.slice(0, 200)),
     loading: document.querySelectorAll('main .loading').length }))()`);
  await shot(name, opts.full);
  // an expected error page logs its own 4xx resource load; that line is the expectation, not a failure
  const errs = errors.slice(before).filter(e => !(opts.expectError && /status of 4\d\d/.test(e)));
  const ok = info && info.main > 50 && !errs.length && (opts.expectError ? info.errBoxes.length > 0 : info.errBoxes.length === 0);
  results.push({ name, ok, ...info, errs });
  console.log(`${ok ? "PASS" : "FAIL"} ${name.padEnd(22)} main=${info?.main} err-boxes=${info?.errBoxes.length} loading=${info?.loading} ${errs.length ? "\n   " + errs.join("\n   ") : ""}${info?.errBoxes.length && !opts.expectError ? "\n   " + info.errBoxes.join("\n   ") : ""}`);
}

if (base.includes("mock=1")) {
await visit("01-status", "#/", { full: true });
await visit("02-search", "#/search?q=admissible", { full: true });
await visit("03-row0", "#/row/0", { full: true, wait: 2200 });
await visit("04-row1", "#/row/1", { wait: 2000 });
await visit("05-const7", "#/const/7");
await visit("06-const-ambient", "#/const/541817");
await visit("07-view0", "#/view/0", { full: true, wait: 2200 });
await visit("08-view-ids", "#/view/2", { act: `document.querySelector('.seg button[data-v=ids]').click()` });
await visit("09-view-byrow", "#/view?row=3");
await visit("10-assemble", "#/assemble?row=0&seed=20261004&epoch=0&arm=pilot40m-v6", { full: true, wait: 2600 });
await visit("11-draws", "#/draws?dataset=s43f/none.seed1.e100", { full: true, wait: 2600 });
await visit("12-draws-diff", "#/draws?dataset=s43f/none.seed1.e100&target=ADEInequality.admissible_D'", { wait: 2400,
  act: `Array.from(document.querySelectorAll('.draw .dh button')).filter(b => b.textContent.startsWith('Diff'))[1]?.click()`, after: 1800 });
await visit("13-verify-syntax", "#/verify?row=1", { wait: 2200, act: `(() => { const ta = document.querySelector('.ed-input'); ta.value = ':=\\n  Or.inl ⟨x₀, x₁, rfl⟩)'; ta.dispatchEvent(new Event('input')); document.querySelector('.card-h .btn.primary').click(); })()`, after: 1500 });
await visit("14-verify-kernel", "#/verify?row=0", { wait: 2200, act: `(() => { document.querySelector('.seg button[data-v=kernel]').click(); const ta = document.querySelector('.ed-input'); ta.value = ta.value + '\\n  exact Multiset.mem_cons_self _ _\\n  sorry'; ta.dispatchEvent(new Event('input')); document.querySelector('.card-h .btn.primary').click(); })()`, after: 3200, full: true });
await visit("15-verify-empty", "#/verify");
await visit("16-row-missing", "#/row/999999", { expectError: true });
await visit("17-dark-row", "#/row/0", { act: `(() => { localStorage.setItem('sx.theme', '"dark"'); document.documentElement.dataset.theme = 'dark'; window.SX.dispatch(); })()`, after: 1800 });
await visit("18-dark-assemble", "#/assemble?row=2", { wait: 2600 });
await visit("19-dark-verify", "#/verify?row=0", { wait: 2000, act: `document.querySelector('.card-h .btn.primary').click()`, after: 1500 });
} else {
// LIVE mode (any base without mock=1): real v6b rows/views and real draw datasets
const R_ML = 726126, R_INIT = 132849;          // SemigroupIdeal.mem_closure_of_mem (Mathlib), Function.comp_const (Init.Core)
const S43F = encodeURIComponent("s43f_v1:none/seed1/epoch100"), GOLD = encodeURIComponent("v6:verify/gold150/verify-auto");
await visit("01-status", "#/", { full: true, wait: 2500 });
await visit("02-search", "#/search?q=mem_closure_of_mem", { full: true, wait: 2500 });
await visit("03-row-mathlib", `#/row/${R_ML}`, { full: true, wait: 3000 });
await visit("04-row-init", `#/row/${R_INIT}`, { wait: 3000 });
await visit("05-const", "#/const/1521744", { wait: 2500 });
await visit("06-const-ambient", "#/const/552539", { wait: 2500 });
await visit("07-view", "#/view/477415", { full: true, wait: 2500 });
await visit("08-view-ids", "#/view/74729", { wait: 2500, act: `document.querySelector('.seg button[data-v=ids]').click()` });
await visit("09-view-byrow", `#/view?row=${R_INIT}`, { wait: 2500 });
await visit("10-assemble", `#/assemble?row=${R_ML}&seed=20261004&epoch=0&arm=pilot40m-v6`, { full: true, wait: 4000 });
await visit("11-draws", `#/draws?dataset=${S43F}`, { full: true, wait: 4000 });
await visit("12-draws-target", `#/draws?dataset=${S43F}&target=ArithmeticFunction.log_apply`, { wait: 4000 });
await visit("13-draws-gold150", `#/draws?dataset=${GOLD}`, { wait: 3000 });
await visit("14-verify-syntax", `#/verify?row=${R_INIT}`, { wait: 3000, act: `(() => { const ta = document.querySelector('.ed-input'); ta.value = ':= by\\n  intro h'; ta.dispatchEvent(new Event('input')); document.querySelector('.card-h .btn.primary').click(); })()`, after: 4000 });
await visit("15-verify-kernel", `#/verify?row=${R_ML}`, { wait: 3000, act: `(() => { document.querySelector('.seg button[data-v=kernel]').click(); const ta = document.querySelector('.ed-input'); ta.value = ':= by\\n  exact SubMulAction.mem_closure_of_mem h₁'; ta.dispatchEvent(new Event('input')); document.querySelector('.card-h .btn.primary').click(); })()`, after: 5000, full: true });
await visit("16-verify-empty", "#/verify", { wait: 2000 });
await visit("17-row-missing", "#/row/99999999", { expectError: true, wait: 2500 });
await visit("18-dark-row", `#/row/${R_ML}`, { act: `(() => { localStorage.setItem('sx.theme', '"dark"'); document.documentElement.dataset.theme = 'dark'; window.SX.dispatch(); })()`, after: 2500 });
await visit("19-dark-assemble", `#/assemble?row=${R_INIT}`, { wait: 4000 });
await visit("20-dark-verify", `#/verify?row=${R_ML}`, { wait: 3000, act: `document.querySelector('.card-h .btn.primary').click()`, after: 4000 });
}
await ev(`localStorage.removeItem('sx.theme')`);
await send("Emulation.setDeviceMetricsOverride", { width: 420, height: 900, deviceScaleFactor: 1, mobile: true });
await visit("21-mobile-row", base.includes("mock=1") ? "#/row/0" : "#/row/726126", { wait: 2500 });

writeFileSync(`${out}/results.json`, JSON.stringify(results, null, 1));
const nfail = results.filter(r => !r.ok).length;
console.log(`\n${results.length - nfail}/${results.length} pages passed; screenshots in ${out}`);
ws.close(); proc.kill();
process.exit(nfail ? 1 : 0);
