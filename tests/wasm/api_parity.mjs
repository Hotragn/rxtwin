// Usage: node tests/wasm/api_parity.mjs <base url of a running rxtwin.api server> <calls.json> [today]
// Opens a page on that server and runs each call twice through web/wasm/rxtwin.js: once on the in-tab
// engine (wasm.*) and once on the server (api.*). Prints {meta, wasm: [...], api: [...], console, bad_responses}.
import { readFileSync } from "node:fs";
import puppeteer from "puppeteer-core";

const [base, callsPath, today] = process.argv.slice(2);
const calls = JSON.parse(readFileSync(callsPath, "utf8"));
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox"] });
const consoleLines = [];
const badResponses = [];
try {
  const page = await browser.newPage();
  page.on("console", (m) => consoleLines.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => consoleLines.push(`pageerror: ${e.message}`));
  page.on("response", (r) => { if (r.status() >= 400) badResponses.push(`${r.status()} ${new URL(r.url()).pathname}`); });
  await page.goto(`${base}/api/health`);
  const out = await page.evaluate(async (calls, today) => {
    const rx = await import("/wasm/rxtwin.js");
    const auto = await rx.init({ backend: "auto" });
    const chose = rx.backend();
    const wasmMeta = await rx.wasm.init({});
    const run = async (engine, c) => {
      try {
        if (c.op === "whatIf") return await engine.whatIf(c.request, { today });
        if (c.op === "readCypher") return await engine.readCypher(c.statement, c.params || {});
        return await engine.runTool(c.tool, c.args, { today });
      } catch (e) {
        return { error: e.message, kind: e.kind };
      }
    };
    const wasm = [], api = [];
    for (const c of calls) {
      wasm.push(await run(rx.wasm, c));
      api.push(await run(rx.api, c));
    }
    const viaActive = await rx.runTool("who_makes", { ndc: "0942-0641" }, { today });
    await rx.setBackend("wasm");
    return { auto_backend: chose, auto_meta: auto, wasm_meta: wasmMeta, after_switch: rx.backend(), via_active: viaActive, wasm, api };
  }, calls, today || null);
  out.console = consoleLines;
  out.bad_responses = badResponses;
  process.stdout.write(JSON.stringify(out));
} finally {
  await browser.close();
}
