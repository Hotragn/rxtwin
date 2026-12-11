// Usage: node tests/wasm/features_browser.mjs  -> runs runFeatures on the page thread of headless Chrome.
import http from "node:http";
import { readFileSync, existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const vendor = path.resolve(here, "../../web/wasm/vendor/relate-wasm");
const types = { ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".html": "text/html" };
const server = http.createServer((req, res) => {
  const p = new URL(req.url, "http://x").pathname;
  let file = null;
  if (p === "/") { res.writeHead(200, { "content-type": "text/html" }); return res.end("<!doctype html><link rel=icon href=\"data:,\"><title>features</title>"); }
  if (p === "/features_core.mjs") file = path.join(here, "features_core.mjs");
  else if (p.startsWith("/vendor/")) file = path.join(vendor, decodeURIComponent(p.slice(8)));
  const allowed = file && (file === path.join(here, "features_core.mjs") || file.startsWith(vendor + path.sep));
  if (!allowed || !existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": types[path.extname(file)] || "application/octet-stream" });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox"] });
try {
  const page = await browser.newPage();
  await page.goto(base + "/");
  const out = await page.evaluate(async () => {
    const relate = await import("/vendor/relate.js");
    const { parseEnvelope } = await import("/vendor/envelope.js");
    await relate.default("/vendor/relate_bg.wasm");
    const { runFeatures } = await import("/features_core.mjs");
    return { ...runFeatures(relate, parseEnvelope), user_agent: navigator.userAgent };
  });
  process.stdout.write(JSON.stringify(out));
} finally {
  await browser.close();
  server.close();
}
