// Usage: node tests/wasm/bench.mjs <calls.json> <warmup> <runs> [today]
// Serves web/ over HTTP, opens a blank page in headless Chrome, loads web/data/graph.json into Relate WASM through
// web/wasm/rxtwin.js (the page's own module and worker), and times each call: `warmup` untimed runs, then `runs`
// timed ones, measured in the page with performance.now() around runTool (worker round trip included).
// Prints {load, calls: [{tool, rows_sha256, ms: [...]}], user_agent}.
import http from "node:http";
import { readFileSync, existsSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(here, "../../web");
const [callsPath, warmup, runs, today] = process.argv.slice(2);
const calls = JSON.parse(readFileSync(callsPath, "utf8"));
const types = { ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json", ".html": "text/html" };
const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://x");
  if (url.pathname === "/__bench__.html") {
    res.writeHead(200, { "content-type": "text/html" });
    return res.end("<!doctype html><link rel=icon href=\"data:,\"><title>rxtwin bench</title>");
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
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox"],
                                         protocolTimeout: 3_600_000 });  // every call, 55 runs each, in one evaluate
try {
  const page = await browser.newPage();
  await page.goto(`${base}/__bench__.html`);
  const out = await page.evaluate(async (calls, warmup, runs, today) => {
    const t0 = performance.now();
    const rx = await import("/wasm/rxtwin.js");
    const meta = await rx.init({ graphUrl: "/data/graph.json" });
    const ready = performance.now();
    const first = await rx.runTool(calls[0].tool, calls[0].args, { today });
    const firstVerdict = performance.now();
    const res = [];
    for (const c of calls) {
      let r;
      for (let i = 0; i < warmup; i++) r = await rx.runTool(c.tool, c.args, { today });
      const ms = [];
      for (let i = 0; i < runs; i++) {
        const s = performance.now();
        r = await rx.runTool(c.tool, c.args, { today });
        ms.push(performance.now() - s);
      }
      res.push({ tool: c.tool, rows: r.rows.length, rows_sha256: r.rows_sha256, ms });
    }
    return { load: { init_ms: ready - t0, first_answer_ms: firstVerdict - t0, first_tool: first.tool, relate_version: meta.relate_version },
             calls: res, user_agent: navigator.userAgent };
  }, calls, Number(warmup), Number(runs), today || null);
  out.browser_version = await browser.version();
  process.stdout.write(JSON.stringify(out));
} finally {
  await browser.close();
  server.close();
}
