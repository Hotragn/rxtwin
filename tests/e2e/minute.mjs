// The judge's minute (team/briefs/site.md), in a browser with a clean profile.
// Finds everything by the data-qa hooks in tests/e2e/HOOKS.md. Prints one JSON object;
// tests/e2e/test_judge_minute.py makes the assertions and compares hashes with Python.
//
//   node tests/e2e/minute.mjs <base url> <screenshot dir> [chrome|firefox]
//
// Chrome: CHROME=/path or on PATH. Firefox: FIREFOX=/path/to/firefox.

import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const [base, shotDir, which = 'chrome'] = process.argv.slice(2);
fs.mkdirSync(shotDir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// A real click by selector that tries again when the page redraws the element between finding and
// clicking it ("Node is detached from document"): the explorer redraws after each answer.
async function click(page, sel, tries = 4) {
  for (let i = 1; ; i++) {
    try { return await page.click(sel); } catch (err) {
      if (i >= tries || !/detached|not clickable|no node found/i.test(String(err.message))) throw err;
      await sleep(400);
    }
  }
}
const T0 = Date.now();
const out = { base, browser: which, phase_s: {}, errors: [] };
const mark = (n) => { out.phase_s[n] = Math.round((Date.now() - T0) / 100) / 10; };

function chromePath() {
  if (process.env.CHROME) return process.env.CHROME;
  for (const c of ['google-chrome', 'chromium', 'chromium-browser']) {
    try { return execSync(`command -v ${c}`).toString().trim(); } catch { /* next */ }
  }
  throw new Error('no Chrome on PATH');
}

const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'rxtwin-minute-'));
const browser = which === 'firefox'
  ? await puppeteer.launch({ browser: 'firefox', executablePath: process.env.FIREFOX, headless: true, userDataDir: profile })
  : await puppeteer.launch({ executablePath: chromePath(), headless: true, userDataDir: profile, args: ['--no-sandbox', '--no-first-run'] });

async function open(url, { width = 1440, height = 900 } = {}) {
  const page = await browser.newPage();
  await page.setViewport({ width, height });
  const log = { console: [], pageErrors: [], http: [] };
  page.on('console', (m) => { if (m.type() === 'error') log.console.push(m.text()); });
  page.on('pageerror', (e) => log.pageErrors.push(e.message));
  page.on('response', (r) => { if (r.status() >= 400) log.http.push(`${r.status()} ${r.url().replace(base, '/')}`); });
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded' }).catch((e) => ({ status: () => `goto failed: ${e.message}` }));
  return { page, log, status: resp?.status?.() ?? null };
}

// Waits until the engine strip says live or error (or 90 s). Pages without an engine return at once.
async function engineSettled(page, ms = 90000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const mode = await page.$eval('[data-qa="engine"]', (e) => e.dataset.mode).catch(() => 'none');
    if (['live', 'error', 'sample', 'none'].includes(mode)) return { mode, s: (Date.now() - t0) / 1000 };
    await sleep(200);
  }
  return { mode: 'timeout', s: ms / 1000 };
}

// Reads every result card on the page through its hooks.
async function readResults(page) {
  return page.$$eval('[data-qa="result"]', (cards) => cards.map((c) => {
    const q = (sel) => c.querySelector(`[data-qa="${sel}"]`);
    let args = null;
    try { args = JSON.parse(q('tool-call')?.dataset.args ?? 'null'); } catch { args = 'unparsable'; }
    return {
      verdict: q('verdict')?.dataset.verdict ?? null,
      hash: q('rows-sha256')?.dataset.hash ?? null,
      tool: q('tool-call')?.dataset.tool ?? null,
      args,
      how: !!q('how'),
      cypher: q('cypher')?.textContent.trim() ?? null,
      relate_command: q('relate-command')?.textContent.trim() ?? null,
      mcp_call: q('mcp-call')?.textContent.trim() ?? null,
    };
  }));
}

async function waitFor(page, fn, ms = 30000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    const v = await fn().catch(() => null);
    if (v) return v;
    await sleep(200);
  }
  return null;
}

// ---- 1. First screen, no clicks.
{
  const { page, log, status } = await open(base);
  const t0 = Date.now();
  const firstVerdict = await waitFor(page, async () => {
    const r = await readResults(page);
    return r.find((x) => x.verdict) ? (Date.now() - t0) / 1000 : null;
  }, 20000);
  const eng = await engineSettled(page);
  await sleep(1500);
  out.first = { status, first_verdict_s: firstVerdict, engine: eng, results: await readResults(page), log };
  await page.screenshot({ path: path.join(shotDir, `minute-first-${which}.png`) });
  mark('first');
  await page.close();
}

// ---- 2. Presets and "Check your own", on / and /app/.
out.presets = {};
for (const where of ['', 'app/']) {
  const { page, log, status } = await open(base + where);
  await engineSettled(page);
  await sleep(1000);
  const ids = await page.$$eval('[data-qa="preset"]', (els) => els.map((e) => e.dataset.preset));
  const runs = {};
  for (const id of ids) {
    const before = JSON.stringify(await readResults(page));
    await click(page, `[data-qa="preset"][data-preset="${id}"]`);
    await waitFor(page, async () => {
      const now = await readResults(page);
      return JSON.stringify(now) !== before && now.some((x) => x.hash) ? true : null;
    }, 30000);
    await sleep(500);
    runs[id] = await readResults(page);
  }
  // Check your own: type, pick the Fenwal option, run.
  let own = null;
  if (await page.$('[data-qa="own-input"]')) {
    await click(page, '[data-qa="own-input"]');
    await page.type('[data-qa="own-input"]', 'fenwal');
    const opt = await waitFor(page, () => page.$('[data-qa="own-option"][data-ndc="0942-0641"]'), 15000);
    if (opt) {
      const before = JSON.stringify(await readResults(page));
      await opt.click();
      if (await page.$('[data-qa="own-run"]')) await click(page, '[data-qa="own-run"]');
      await waitFor(page, async () => (JSON.stringify(await readResults(page)) !== before ? true : null), 20000);
      await sleep(500);
      own = await readResults(page);
    } else own = 'no option for 0942-0641';
  }
  out.presets[where || '/'] = { status, ids, runs, own, log };
  mark(`presets ${where || '/'}`);
  await page.close();
}

// ---- 3. Explorer, date slider, console (/app/).
{
  const { page, log } = await open(base + 'app/');
  await engineSettled(page);
  await sleep(1000);
  const checkTab = await page.$('[data-qa="tab"][data-tab="check"]');
  if (checkTab) { await checkTab.click(); await sleep(600); }
  if (await page.$('[data-qa="preset"][data-preset="fenwal-helene"]')) {
    await click(page, '[data-qa="preset"][data-preset="fenwal-helene"]');
    await waitFor(page, () => page.$('[data-qa="explorer"] [data-qa="node"]'), 30000);
  }
  const nodes = () => page.$$eval('[data-qa="explorer"] [data-qa="node"]', (els) => els.map((e) => ({ key: e.dataset.key, label: e.dataset.label })));
  const edges = () => page.$$eval('[data-qa="explorer"] [data-qa="edge"]', (els) => els.map((e) => ({ ...e.dataset })));
  const ex = { present: !!(await page.$('[data-qa="explorer"]')) };
  ex.nodes_before = await nodes().catch(() => []);
  if (ex.nodes_before.length) {
    const key = (ex.nodes_before.find((n) => n.key === 'P0942-0641') ?? ex.nodes_before[0]).key;
    ex.clicked = key;
    await click(page, `[data-qa="explorer"] [data-qa="node"][data-key="${key}"]`);
    ex.props = await waitFor(page, async () => (await page.$eval('[data-qa="node-props"]', (e) => e.innerText.trim())) || null, 10000);
    if (await page.$('[data-qa="expand"]')) {
      await click(page, '[data-qa="expand"]');
      await waitFor(page, async () => ((await nodes()).length > ex.nodes_before.length ? true : null), 15000);
    }
    ex.nodes_after = await nodes();
  }
  const setDate = async (d) => {
    await page.$eval('[data-qa="as-of"]', (e, v) => {
      if (e.type === 'range' && e.dataset.dates) { const list = JSON.parse(e.dataset.dates); e.value = String(list.indexOf(v)); }
      else e.value = v;
      e.dispatchEvent(new Event('input', { bubbles: true }));
      e.dispatchEvent(new Event('change', { bubbles: true }));
    }, d);
    await sleep(2500);
    return edges();
  };
  if (await page.$('[data-qa="as-of"]')) {
    ex.as_of_type = await page.$eval('[data-qa="as-of"]', (e) => e.type);
    ex.edges_2025_11_25 = await setDate('2025-11-25');
    ex.edges_2025_11_26 = await setDate('2025-11-26');
  }
  out.explorer = ex;
  await page.screenshot({ path: path.join(shotDir, `minute-explorer-${which}.png`), fullPage: true });
  mark('explorer');

  // The console lives in its own rail tab in /app/ (app, 93c0d84): open it first if tabs exist.
  const openTab = async (name) => {
    const tab = await page.$(`[data-qa="tab"][data-tab="${name}"]`);
    if (tab) { await tab.click(); await sleep(600); }
    return !!tab;
  };
  await openTab('cypher');
  const con = { present: !!(await page.$('[data-qa="cypher-input"]')) };
  if (con.present) {
    // A run first shows a working note, then the result; Relate's classifier can take a few seconds.
    // Wait for the result (or 30 s) instead of reading at a fixed time.
    const waitConsole = async () => {
      await sleep(200);
      await page.waitForFunction(() => {
        const o = document.querySelector('[data-qa="cypher-out"]');
        const b = document.querySelector('[data-qa="cypher-run"]');
        return o && !b.disabled && o.innerText.trim() !== '' && !o.querySelector('.working');
      }, { timeout: 30000 }).catch(() => {});
    };
    const run = async (stmt) => {
      await page.$eval('[data-qa="cypher-input"]', (e, v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }, stmt);
      await page.$eval('[data-qa="cypher-out"]', (e) => { e.removeAttribute('data-refused'); e.removeAttribute('data-query-type'); e.dataset.qaStamp = String(Date.now()); }).catch(() => {});
      await page.waitForFunction(() => !document.querySelector('[data-qa="cypher-run"]').disabled, { timeout: 30000 }).catch(() => {});
      // What sits at the centre of the Run button: a real click lands there (a sticky bar once covered it).
      const at = await page.$eval('[data-qa="cypher-run"]', (e) => {
        const r = e.getBoundingClientRect();
        const hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        return hit === e || e.contains(hit) ? 'run button' : `${hit?.tagName.toLowerCase()} ${hit?.className ?? ''}`.trim();
      });
      await page.click('[data-qa="cypher-run"]');
      await waitConsole();
      return { ...(await page.$eval('[data-qa="cypher-out"]', (e) => ({ refused: e.dataset.refused ?? null, query_type: e.dataset.queryType ?? null, text: e.innerText.trim().slice(0, 400) }))), click_landed_on: at };
    };
    con.create = await run('CREATE (:X {qa: 1})');
    con.detach = await run('MATCH (n) DETACH DELETE n');
    con.read = await run("MATCH (s:Site {duns: '059140764'}) RETURN s.name AS name");
    con.examples = await page.$$eval('[data-qa="cypher-example"]', (els) => els.map((e) => e.innerText.trim().slice(0, 80)));
    con.example_runs = [];
    const n = con.examples.length;
    for (let i = 0; i < n; i++) {
      await (await page.$$('[data-qa="cypher-example"]'))[i].click();
      await sleep(300);
      await page.click('[data-qa="cypher-run"]');
      await waitConsole();
      con.example_runs.push(await page.$eval('[data-qa="cypher-out"]', (e) => ({ refused: e.dataset.refused ?? null, text: e.innerText.trim().slice(0, 200) })));
    }
  }
  out.console = con;
  out.app_log = log;
  mark('console');
  await page.close();
}

// Keyboard only: Tab through the page from the top. Records each stop, whether focus is visible,
// and whether Tab ever gets stuck (the same element twice in a row before the end).
async function keyboardPass(page) {
  await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
  const stops = [];
  let stuck = false;
  for (let i = 0; i < 250; i++) {
    await page.keyboard.press('Tab');
    const s = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body || el === document.documentElement) return null;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || (cs.boxShadow && cs.boxShadow !== 'none');
      const label = (el.getAttribute('aria-label') || el.innerText || el.value || el.id || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 50);
      const path = [];
      for (let n = el; n && n !== document.body; n = n.parentElement) path.unshift(n.tagName + ([...(n.parentElement?.children ?? [])].indexOf(n)));
      return { tag: el.tagName.toLowerCase(), type: el.type || '', qa: el.dataset?.qa || '', label, ring, onscreen: r.width > 0 && r.height > 0, key: path.join('>') };
    });
    if (!s) break;
    // A date input takes Tab inside its own fields (month, day, year) before moving on: not a trap.
    if (stops.length && stops[stops.length - 1].key === s.key) {
      if (s.type === 'date' && (stops[stops.length - 1].repeats ?? 0) < 4) { stops[stops.length - 1].repeats = (stops[stops.length - 1].repeats ?? 0) + 1; continue; }
      stuck = `${s.tag} ${s.label || s.key}`; break;
    }
    if (stops.length && stops[0].key === s.key) break;
    stops.push(s);
  }
  return {
    n: stops.length, stuck,
    no_ring: stops.filter((x) => !x.ring && x.type !== 'date').map((x) => `${x.tag} ${x.label}`).slice(0, 12),
    offscreen: stops.filter((x) => !x.onscreen).map((x) => `${x.tag} ${x.label}`).slice(0, 12),
    presets_reached: stops.filter((x) => x.qa === 'preset').length,
    first: stops.slice(0, 3).map((x) => x.label),
  };
}

// Runs the Fenwal preset with the keyboard alone: focus it by Tab, press Enter, wait for a verdict.
async function presetByKeyboard(url) {
  const { page } = await open(url);
  await engineSettled(page);
  await sleep(800);
  await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
  const before = JSON.stringify(await readResults(page));
  let found = false;
  for (let i = 0; i < 120; i++) {
    await page.keyboard.press('Tab');
    const hit = await page.evaluate(() => document.activeElement?.dataset?.preset === 'arteriocyte-terumo');
    if (hit) { found = true; break; }
  }
  let result = null;
  if (found) {
    await page.keyboard.press('Enter');
    result = await waitFor(page, async () => {
      const now = await readResults(page);
      return JSON.stringify(now) !== before && now.some((x) => x.tool === 'check_backup' && x.hash) ? now.find((x) => x.tool === 'check_backup') : null;
    }, 30000);
  }
  await page.close();
  return { found, result };
}
out.keyboard_preset = {};
for (const where of ['', 'app/']) out.keyboard_preset[where || '/'] = await presetByKeyboard(base + where);
mark('keyboard presets');

// ---- 4. Every page: status, console, axe, 390 px.
out.pages = {};
for (const p of ['', 'case/', 'app/', 'eval/', 'docs/', 'judges/']) {
  const rec = {};
  for (const w of [1440, 390]) {
    const { page, log, status } = await open(base + p, { width: w, height: w === 390 ? 844 : 900 });
    const eng = await engineSettled(page);
    await sleep(2000);
    const r = { status, engine: eng.mode, overflow_x: await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth) };
    if (w === 1440) {
      await page.addScriptTag({ content: AXE });
      r.axe = await page.evaluate(async () => (await window.axe.run(document, { resultTypes: ['violations'] })).violations
        .map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, targets: v.nodes.slice(0, 4).map((x) => x.target.join(' ')) })));
    }
    if (w === 1440) r.keyboard = await keyboardPass(page);
    await page.screenshot({ path: path.join(shotDir, `minute-${(p || 'home').replace('/', '')}-${w}-${which}.png`), fullPage: true });
    r.log = log;
    rec[w] = r;
    await page.close();
  }
  out.pages[p || '/'] = rec;
  mark(`page ${p || '/'}`);
}

await browser.close();
fs.rmSync(profile, { recursive: true, force: true });
console.log(JSON.stringify(out));
