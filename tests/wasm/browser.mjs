// Usage: node tests/wasm/browser.mjs <graph.json> <calls.json> [today]
// Serves web/ over HTTP, opens it in headless Chrome, and runs each call through web/wasm/rxtwin.js
// (the page module, which runs Relate WASM in a module worker). Prints {meta, results, console}.
import http from "node:http";
import { readFileSync, existsSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(here, "../../web");
const [graphPath, callsPath, today] = process.argv.slice(2);
const calls = JSON.parse(readFileSync(callsPath, "utf8"));
const types = { ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".json": "application/json", ".html": "text/html" };

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://x");
  if (url.pathname === "/__test__/graph.json") {
    res.writeHead(200, { "content-type": "application/json" });
    return res.end(readFileSync(graphPath));
  }
  if (url.pathname === "/__test__/blank.html") {
    res.writeHead(200, { "content-type": "text/html" });
    return res.end("<!doctype html><link rel=icon href=\"data:,\"><title>rxtwin wasm test</title>");
  }
  const file = path.join(webRoot, decodeURIComponent(url.pathname));
  if (!file.startsWith(webRoot) || !existsSync(file) || statSync(file).isDirectory()) {
    res.writeHead(404);
    return res.end("not found");
  }
  res.writeHead(200, { "content-type": types[path.extname(file)] || "application/octet-stream" });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;
const chrome = process.env.CHROME || "/usr/bin/google-chrome";
const browser = await puppeteer.launch({ executablePath: chrome, headless: true, args: ["--no-sandbox"] });
const consoleLines = [];
try {
  const page = await browser.newPage();
  page.on("console", (m) => consoleLines.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => consoleLines.push(`pageerror: ${e.message}`));
  await page.goto(`${base}/__test__/blank.html`);
  const out = await page.evaluate(async (calls, today, graphUrl) => {
    const rx = await import("/wasm/rxtwin.js");
    const progress = [];
    const t0 = performance.now();
    const meta = await rx.init({ graphUrl, onProgress: (p) => progress.push(p.stage) });
    const initMs = performance.now() - t0;
    const results = [];
    for (const c of calls) {
      try {
        if (c.op === "whatIf") results.push(await rx.whatIf(c.request, { today }));
        else if (c.op === "readCypher") results.push(await rx.readCypher(c.statement, c.params || {}));
        else results.push(await rx.runTool(c.tool, c.args, { today }));
      } catch (e) {
        results.push({ error: e.message, kind: e.kind });
      }
    }
    return { meta, init_ms: initMs, progress_stages: [...new Set(progress)], results, user_agent: navigator.userAgent };
  }, calls, today || null, `${base}/__test__/graph.json`);
  out.console = consoleLines;
  process.stdout.write(JSON.stringify(out));
} finally {
  await browser.close();
  server.close();
}
