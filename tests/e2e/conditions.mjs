// The page under hostile conditions (team/briefs/v2.md, second stream), in headless Chrome:
//   inputs   what /app/'s own check form says for odd text typed into it
//   nowasm   / and /app/ with every .wasm request blocked: the page must say so and fall back or explain
//   slowcpu  / with the CPU slowed 6x: time to the first verdict and to the live engine
//   cold     /app/ with the HTTP cache off
// Prints one JSON object.   node conditions.mjs <site base url, ending in />
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import puppeteer from 'puppeteer-core';

const base = process.argv[2];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const launch = () => puppeteer.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', headless: true,
  userDataDir: fs.mkdtempSync(path.join(os.tmpdir(), 'qa-cond-')), args: ['--no-sandbox', '--no-first-run'] });
const out = {};

async function open(browser, url, { block = null, cpu = 1, cache = true } = {}) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  const log = { errors: [], console: [] };
  page.on('pageerror', (e) => log.errors.push(String(e.message ?? e).slice(0, 200)));
  page.on('console', (m) => { if (m.type() === 'error') log.console.push(m.text().slice(0, 200)); });
  if (block) {
    await page.setRequestInterception(true);
    page.on('request', (r) => (block.test(r.url()) ? r.abort() : r.continue()));
  }
  if (cpu > 1) await (await page.createCDPSession()).send('Emulation.setCPUThrottlingRate', { rate: cpu });
  await page.setCacheEnabled(cache);
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  return { page, log, t0 };
}

const state = (page) => page.evaluate(() => ({
  engine: document.querySelector('[data-qa="engine"]')?.dataset.mode ?? null,
  engine_text: (document.querySelector('[data-qa="engine"]')?.innerText ?? '').trim().replace(/\s+/g, ' ').slice(0, 300),
  verdict: document.querySelector('[data-qa="verdict"]')?.dataset.verdict ?? null,
}));

const browser = await launch();
try {
  // inputs: event mode, so a lone product runs check_against_event against Helene.
  {
    const { page, log } = await open(browser, base + 'app/');
    await page.waitForFunction(() => document.querySelector('[data-qa="engine"]')?.dataset.mode === 'live', { timeout: 120000 }).catch(() => {});
    out.inputs = {};
    for (const text of ['0942-0641', '0942-0641,', 'ndc 0942-0641', '00942064102', '"0942-0641";', '12345-6789', 'hello', '']) {
      await page.$eval('#check-own input[name="check-mode"][value="event"]', (e) => e.click());
      await page.$eval('[data-qa="own-input"]', (e, v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }, text);
      await page.keyboard.press('Escape');
      await page.$eval('[data-qa="own-run"]', (e) => e.click());
      await sleep(2500);
      out.inputs[JSON.stringify(text)] = await page.evaluate(() => {
        const res = document.querySelector('#check-own')?.closest('section, .panel-in, main')?.querySelector('[data-qa="result"], [data-qa="input-note"]');
        return {
          verdict: document.querySelector('[data-qa="result"] [data-qa="verdict"]')?.dataset.verdict ?? null,
          notes: [...document.querySelectorAll('[data-qa="input-note"]')].map((n) => n.innerText.trim().slice(0, 200)),
          form_err: document.querySelector('#check-own .form-err')?.innerText.trim() ?? '',
          hash: document.querySelector('[data-qa="result"] [data-qa="rows-sha256"]')?.dataset.hash?.slice(0, 12) ?? null,
          any: !!res,
        };
      });
    }
    out.inputs_log = log;
    await page.close();
  }
  // nowasm
  out.nowasm = {};
  for (const p of ['', 'app/']) {
    const { page, log } = await open(browser, base + p, { block: /\.wasm(\?|$)/ });
    await sleep(20000);
    out.nowasm[p || '/'] = { ...(await state(page)), log };
    await page.screenshot({ path: path.join(process.env.QA_SHOTS ?? os.tmpdir(), `cond-nowasm-${p ? 'app' : 'home'}.png`) });
    await page.close();
  }
  // slowcpu
  {
    const { page, log, t0 } = await open(browser, base, { cpu: 6 });
    await page.waitForSelector('[data-qa="verdict"]', { timeout: 120000 }).catch(() => {});
    const first = (Date.now() - t0) / 1000;
    await page.waitForFunction(() => document.querySelector('[data-qa="engine"]')?.dataset.mode === 'live', { timeout: 180000 }).catch(() => {});
    out.slowcpu = { first_verdict_s: first, live_s: (Date.now() - t0) / 1000, ...(await state(page)), log };
    await page.close();
  }
  // cold
  {
    const { page, log, t0 } = await open(browser, base + 'app/', { cache: false });
    await page.waitForFunction(() => document.querySelector('[data-qa="engine"]')?.dataset.mode === 'live', { timeout: 180000 }).catch(() => {});
    out.cold = { live_s: (Date.now() - t0) / 1000, ...(await state(page)), log };
    await page.close();
  }
} finally {
  await browser.close();
}
process.stdout.write(JSON.stringify(out, null, 1));
