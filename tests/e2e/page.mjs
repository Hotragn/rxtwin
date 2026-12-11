// The judge's path through the page, in headless Chrome with a clean profile.
// Prints one JSON object with what it saw; tests/e2e/test_page.py makes the assertions.
//
//   node tests/e2e/page.mjs <base url> <screenshot dir>
//
// Needs `npm ci` in tests/e2e (puppeteer-core, axe-core) and Chrome or Chromium on PATH
// (or CHROME=/path/to/chrome).

import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const [base, shotDir] = process.argv.slice(2);
fs.mkdirSync(shotDir, { recursive: true });

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  for (const c of ['google-chrome', 'chromium', 'chromium-browser']) {
    try { return execSync(`command -v ${c}`).toString().trim(); } catch { /* next */ }
  }
  throw new Error('no Chrome or Chromium on PATH');
}

const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'rxtwin-qa-'));
// QA_BROWSER=firefox with FIREFOX=/path/to/firefox runs the same path in Firefox.
const browser = process.env.QA_BROWSER === 'firefox'
  ? await puppeteer.launch({ browser: 'firefox', executablePath: process.env.FIREFOX, headless: true, userDataDir: profile })
  : await puppeteer.launch({ executablePath: findChrome(), headless: true, userDataDir: profile, args: ['--no-sandbox', '--no-first-run'] });
const out = { base, errors: [] };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const T0 = Date.now();
out.phase_s = {};
const mark = (name) => { out.phase_s[name] = Math.round((Date.now() - T0) / 100) / 10; };

async function openPage(url, { width = 1440, height = 900, reducedMotion = false } = {}) {
  const page = await browser.newPage();
  await page.setViewport({ width, height });
  // Reduced-motion emulation needs CDP, which Firefox does not offer; Chrome covers that check.
  if (reducedMotion && process.env.QA_BROWSER !== 'firefox') await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  const log = { console: [], pageErrors: [], http: [] };
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') log.console.push(`${m.type()}: ${m.text()}`); });
  page.on('pageerror', (e) => log.pageErrors.push(e.message));
  page.on('response', (r) => { if (r.status() >= 400) log.http.push(`${r.status()} ${r.url().replace(base, '')}`); });
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  const banners = [];
  let last = '';
  let ready = null;
  while (Date.now() - t0 < 120000) {
    const t = await page.$eval('#engine-text', (e) => e.innerText).catch(() => '');
    if (t !== last) { banners.push(t.slice(0, 200)); last = t; }
    if (/running in this tab|failed|Sample data/.test(t)) { ready = (Date.now() - t0) / 1000; break; }
    await sleep(200);
  }
  return { page, log, ready, banners };
}

// Focus a text box and select its contents (a triple click is not reliable in Firefox).
async function clearIn(page, sel) {
  await page.$eval(sel, (e) => { e.scrollIntoView({ block: 'center' }); e.focus(); e.select?.(); });
  await page.keyboard.press('Backspace');
}

const text = (page, sel) => page.$eval(sel, (e) => e.innerText.trim()).catch(() => null);

async function waitText(page, sel, re, ms = 30000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const t = await text(page, sel);
    if (t && re.test(t)) return t;
    await sleep(200);
  }
  return await text(page, sel);
}

// ---- 1. First load at 1440: banner, hero, hashes, sections, axe.
{
  const { page, log, ready, banners } = await openPage(base);
  out.ready_s = ready;
  out.banners = banners;
  await waitText(page, '#hero-result', /[0-9a-f]{10}/);
  await waitText(page, '#cant-lose-out', /[0-9a-f]{10}/);
  await sleep(1500);
  out.hero = await page.evaluate(() => ({
    result: document.querySelector('#hero-result')?.innerText.trim(),
    path: document.querySelector('#hero-path')?.innerText.trim(),
    hashes: [...document.querySelectorAll('#hero-result .hash-code')].map((e) => e.innerText.trim()),
    image: (() => { const i = document.querySelector('#label-img'); return i ? { shown: i.getBoundingClientRect().width > 0, loaded: i.complete && i.naturalWidth > 0, src: i.getAttribute('src') } : null; })(),
  }));
  out.sections = await page.evaluate(() => Object.fromEntries(['tape', 'arms', 'cant-lose-out', 'rm-out', 'results-out', 'judges-out']
    .map((id) => [id, document.getElementById(id)?.innerText.trim().slice(0, 400) ?? null])));
  out.badges = await page.$$eval('.hash', (els) => els.map((e) => ({ cls: e.className, text: e.innerText.trim().replace(/\s+/g, ' ') })));
  // Everything the page links to, for the link check.
  out.links = await page.$$eval('a[href]', (els) => [...new Set(els.map((a) => a.href))]);
  await page.addScriptTag({ content: AXE });
  out.axe = await page.evaluate(async () => (await window.axe.run(document, { resultTypes: ['violations'] })).violations
    .map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, help: v.help, targets: v.nodes.slice(0, 5).map((n) => n.target.join(' ')) })));
  await page.screenshot({ path: path.join(shotDir, 'page-1440.png'), fullPage: true });
  out.load_1440 = log;

  mark('load');
  const clear = (sel) => clearIn(page, sel);
  // ---- 2. Each typed tool by hand, through the form.
  const pick = async (sel, q, ndc) => {
    await clear(sel);
    await page.type(sel, q);
    await page.waitForSelector(`${sel}-list button`, { timeout: 15000 });
    const buttons = await page.$$(`${sel}-list button`);
    for (const b of buttons) {
      const t = await b.evaluate((e) => e.innerText);
      if (t.includes(ndc)) { await b.click(); return t.replace(/\s+/g, ' '); }
    }
    return null;
  };
  const runBench = async (tool, { a, b, plant, event, date } = {}) => {
    await page.click(`input[name=tool][value=${tool}]`);
    if (a) await pick('#bench-a', a, a);
    if (b) await pick('#bench-b', b, b);
    if (plant !== undefined) { await clear('#bench-plant'); await page.type('#bench-plant', plant); }
    if (event !== undefined) await page.select('#bench-event', event);
    await page.$eval('#bench-date', (e, v) => { e.value = v; }, date ?? '');
    await page.$eval('.bench-out', (e) => e.replaceChildren());
    await page.click('.bench-form button[type=submit]');
    const t = await waitText(page, '.bench-out', /[0-9a-f]{10}|failed|first|Pick/);
    return {
      text: t?.slice(0, 600),
      hash: await text(page, '.bench-out .hash-code'),
      hash_text: await text(page, '.bench-out .hash-text'),
      verdict: await page.$eval('.bench-out', (e) => (e.innerText.match(/SAME_PLANT|SAME_REGISTRANT|NO_SHARED_SOURCE|UNKNOWN|NOT_FOUND|FOUND|NONE_FOUND/) ?? [null])[0]).catch(() => null),
    };
  };
  out.bench = {};
  out.bench.check_backup = await runBench('check_backup', { a: '0942-0641', b: '14537-820', date: '2024-09-26' });
  out.bench.check_backup_arteriocyte = await runBench('check_backup', { a: '43203-852', b: '14537-820', date: '' });
  out.bench.check_against_event = await runBench('check_against_event', { a: '0942-0641', event: 'helene-2024', date: '2024-09-26' });
  out.bench.who_makes = await runBench('who_makes', { a: '0942-0641', date: '2024-09-26' });
  out.bench.nearest_independent_source = await runBench('nearest_independent_source', { a: '0942-0641', event: 'helene-2024', date: '2024-09-26' });
  out.bench.label_history = await runBench('label_history', { a: '0942-0641' });
  out.bench.plant_exposure = await runBench('plant_exposure', { plant: '059140764', date: '2024-09-26' });
  // Pick 0942-0641, then clear the box and type another NDC without picking from the list.
  await page.click('input[name=tool][value=who_makes]');
  await pick('#bench-a', '0942-0641', '0942-0641');
  await clear('#bench-a');
  await page.type('#bench-a', '14537-820');
  await page.keyboard.press('Escape');
  out.bench.typed_not_picked = await runBench('who_makes', { date: '' });
  out.bench.event_missing = await runBench('check_against_event', { a: '0942-0641', event: '' });
  // A nonsense search shows "No product matches".
  await page.click('input[name=tool][value=who_makes]');
  await clear('#bench-a');
  await page.type('#bench-a', 'zzqqxx');
  await sleep(1500);
  out.bench.nonsense_search = await text(page, '#bench-a-list');

  mark('bench');
  // ---- 3. Backup list: the sample, a file upload, bad input.
  const runList = async (value) => {
    await page.$eval('#pairs', (e, v) => { e.value = v; }, value);
    await page.$eval('#backup-list-ui > div[aria-live]', (e) => e.replaceChildren());
    await page.click('#backup-list-ui .row-actions .btn');
    const t = await waitText(page, '#backup-list-ui > div[aria-live]', /[0-9a-f]{10}|No pairs|failed/);
    const rows = await page.$$eval('#backup-list-ui table tbody tr', (trs) => trs.map((tr) => [...tr.cells].map((c) => c.innerText.trim())));
    return { text: t?.slice(0, 400), rows, hash: await text(page, '#backup-list-ui .hash-code') };
  };
  out.list = {};
  out.list.sample_text = await page.$eval('#pairs', (e) => e.value);
  out.list.sample = await runList(out.list.sample_text);
  out.list.bad_only = await runList('hello,world\nnot an ndc');
  out.list.mixed = await runList('current_ndc,backup_ndc\n0942-0641,14537-820\n0942-0641\nabc,def\n0942-0641-04,43203-852-01');
  out.list.unknown_ndc = await runList('0942-0641,99999-9999');
  out.list.tsv = await runList('0942-0641\t14537-820');
  const csvPath = path.join(os.tmpdir(), `rxtwin-qa-${process.pid}.csv`);
  fs.writeFileSync(csvPath, 'current_ndc,backup_ndc\r\n0942-0641,14537-820\r\n43203-852,14537-820\r\n');
  const fileInput = await page.$('#pairs-file');
  await fileInput.uploadFile(csvPath);
  await sleep(800);
  out.list.file_loaded = await page.$eval('#pairs', (e) => e.value);
  out.list.file = await runList(out.list.file_loaded);
  fs.rmSync(csvPath);
  // The CSV download: capture the blob the page builds.
  await page.evaluate(() => {
    window.__qaBlobs = [];
    const orig = URL.createObjectURL;
    URL.createObjectURL = (b) => { b.text().then((t) => window.__qaBlobs.push(t)); return orig(b); };
  });
  const dl = await page.$$('#backup-list-ui .btn-quiet');
  if (dl.length) { await dl[0].click(); await sleep(800); }
  out.list.download = await page.evaluate(() => window.__qaBlobs?.[0] ?? null);

  mark('list');
  // ---- 4. What-if outage, then the same tools again after the rollback.
  const runOffline = async (duns) => {
    await clear('#offline-plant');
    await page.type('#offline-plant', duns);
    await page.$eval('#offline-ui > div[aria-live]', (e) => e.replaceChildren());
    await page.click('#offline-ui .offline-form .btn');
    const t = await waitText(page, '#offline-ui > div[aria-live]', /Rolled back|Not rolled back|failed|nine digits/, 90000);
    return {
      lead: t?.split('\n')[0],
      rollback: await page.$$eval('#offline-ui .restored, #offline-ui .broke', (els) => els.map((e) => e.innerText.trim().split('\n').slice(0, 3).join(' | ').slice(0, 300))),
      text: t?.slice(0, 600),
    };
  };
  out.whatif = {};
  out.whatif.north_cove = await runOffline('059140764');
  out.whatif.bad_duns = await runOffline('12345');
  out.whatif.unknown_duns = await runOffline('000000001');
  // After the what-if, the hero's tool gives the same hash as on first load.
  out.whatif.after_check = await runBench('check_against_event', { a: '0942-0641', event: 'helene-2024', date: '2024-09-26' });
  out.after_1440 = { console: log.console.slice(), pageErrors: log.pageErrors.slice(), http: log.http.slice() };

  mark('whatif');
  // ---- 5. Keyboard: Tab through the page, record each stop and whether focus is visible.
  await page.goto(base, { waitUntil: 'domcontentloaded' });
  await waitText(page, '#engine-text', /running in this tab|failed|Sample/, 120000);
  await waitText(page, '#cant-lose-out', /[0-9a-f]{10}/);
  await sleep(1500);
  await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
  const stops = [];
  for (let i = 0; i < 200; i++) {
    await page.keyboard.press('Tab');
    const s = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return null;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      const visible = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || (cs.boxShadow && cs.boxShadow !== 'none');
      const label = (el.getAttribute('aria-label') || el.innerText || el.value || el.id || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 60);
      return { tag: el.tagName.toLowerCase(), type: el.type || '', id: el.id, label, visible, onscreen: r.width > 0 && r.height > 0 };
    });
    if (!s) break;
    const key = `${s.tag}|${s.id}|${s.label}`;
    if (stops.length && stops[0].key === key) break;
    stops.push({ key, ...s });
  }
  out.keyboard = stops;
  // Skip link and keyboard use of a tool.
  out.skip_link = await page.$eval('a[href="#main"]', (a) => a.innerText.trim()).catch(() => null);
  await page.close();
}

mark('keyboard');
// ---- 6. Deep links.
out.deep = {};
for (const q of ['?case=rocky-mount', '?case=nonsense', '#try', '?engine=sample']) {
  const { page, log, ready } = await openPage(base + q);
  await sleep(4000);
  out.deep[q] = {
    ready, title: await text(page, '#case-title'), kicker: await text(page, '#case-kicker'),
    hero: (await text(page, '#hero-result'))?.slice(0, 300), banner: await text(page, '#engine-text'),
    scrollY: await page.evaluate(() => window.scrollY), rm_hidden: await page.$eval('#rocky-mount', (e) => e.hidden).catch(() => null),
    log,
  };
  await page.close();
}

mark('deep');
// ---- 7. Phone width and reduced motion.
{
  const { page, log, ready } = await openPage(base, { width: 390, height: 844, reducedMotion: true });
  await waitText(page, '#cant-lose-out', /[0-9a-f]{10}/);
  await sleep(1500);
  out.phone = {
    ready,
    overflow_x: await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth),
    wide: await page.evaluate(() => [...document.querySelectorAll('body *')].filter((e) => {
      const r = e.getBoundingClientRect(); return r.right > window.innerWidth + 1 && getComputedStyle(e).position !== 'fixed' && r.width > 0;
    }).slice(0, 10).map((e) => `${e.tagName.toLowerCase()}.${e.className} ${Math.round(e.getBoundingClientRect().right)}`)),
    motion: await page.evaluate(() => {
      const moving = [];
      for (const e of document.querySelectorAll('*')) {
        const cs = getComputedStyle(e);
        const dur = (s) => Math.max(0, ...s.split(',').map((x) => parseFloat(x) * (x.includes('ms') ? 1 : 1000)));
        if ((cs.animationName !== 'none' && dur(cs.animationDuration) > 10) || dur(cs.transitionDuration) > 10) moving.push(`${e.tagName.toLowerCase()}.${String(e.className).slice(0, 30)}`);
      }
      return { scrollBehavior: getComputedStyle(document.documentElement).scrollBehavior, moving: moving.slice(0, 15), n: moving.length };
    }),
    log,
  };
  await page.screenshot({ path: path.join(shotDir, 'page-390.png'), fullPage: true });
  await page.close();
}

mark('phone');
await browser.close();
fs.rmSync(profile, { recursive: true, force: true });
console.log(JSON.stringify(out));
