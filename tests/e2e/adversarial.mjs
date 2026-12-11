// The page surface of the adversarial sweep (adversarial.py): opens /app/, waits for the live engine,
// then sends each case to the page's own engine module (js/engine.js runTool, js/app/cypher-door.js
// cypher), the same module instance the page uses. Prints one JSON object, case id to answer.
//   node adversarial.mjs <app url> <cases.json>     (QA_BROWSER=firefox with FIREFOX=<path> for Firefox)
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import puppeteer from 'puppeteer-core';

const [url, casesFile] = process.argv.slice(2);
const cases = JSON.parse(fs.readFileSync(casesFile, 'utf8'));
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'qa-adv-'));
const ff = process.env.QA_BROWSER === 'firefox';
const browser = ff
  ? await puppeteer.launch({ browser: 'firefox', executablePath: process.env.FIREFOX, headless: true, userDataDir: profile })
  : await puppeteer.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true, userDataDir: profile, args: ['--no-sandbox', '--no-first-run'] });
const out = {};
try {
  const page = await browser.newPage();
  const pageErrors = [];
  page.on('pageerror', (e) => pageErrors.push(String(e.message ?? e).slice(0, 300)));
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForFunction(() => document.querySelector('[data-qa="engine"]')?.dataset.mode === 'live', { timeout: 120000 }).catch(() => {});
  out._engine = await page.$eval('[data-qa="engine"]', (e) => e.dataset.mode).catch(() => null);
  for (const c of cases) {
    const t0 = Date.now();
    out[c.id] = await page.evaluate(async (c) => {
      const pick = (r) => {
        const s = { verdict: r.verdict ?? null, rows_sha256: r.rows_sha256 ?? r._page?.hash ?? null, page_hash: r._page?.hash ?? null, n_rows: (r.rows ?? []).length, note: String(r.note ?? '').slice(0, 200) };
        for (const k of ['refused', 'query_type', 'reason', 'timed_out', 'truncated', 'error']) if (k in r) s[k] = typeof r[k] === 'string' ? r[k].slice(0, 300) : r[k];
        return s;
      };
      try {
        if (c.kind === 'tool') {
          const e = await import(new URL('../js/engine.js', location.href).href);
          return pick(await e.runTool(c.tool, c.args));
        }
        const d = await import(new URL('../js/app/cypher-door.js', location.href).href);
        return pick(await d.cypher(c.statement));
      } catch (err) {
        return { error: String(err?.message ?? err).slice(0, 300), kind: err?.name ?? 'Error' };
      }
    }, c);
    out[c.id].s = Math.round((Date.now() - t0) / 10) / 100;
  }
  out._pageErrors = pageErrors;
} finally {
  await browser.close();
}
process.stdout.write(JSON.stringify(out));
