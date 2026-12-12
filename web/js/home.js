// The story page, /: the problem at scale, two real disruptions side by side, one search box,
// then how it works, results and for judges. Every answer is a live call in this tab; the recorded
// Fenwal answer (from the Python command line) shows first so the page never opens empty.
// The long worked example lives on /case/ (main.js).

import { connect, runTool } from './engine.js';
import { h, rowsTable, VERDICTS } from './ui.js';
import { site, siteHref } from './data.js';
import { pathFigure, toChains } from './path-diagram.js';
import { howAnswered } from './answer.js';
import { mountPresets, resultCard, qaVerdict, qaHash, qaCall } from './presets.js';
import { mountEvalSummary } from './eval-results.js';

const $ = (sel) => document.querySelector(sel);
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const fmtDay = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' });

// ---- Engine chip
function progressText(msg) {
  if (typeof msg === 'string') return msg;
  if (msg?.stage === 'build') return `Building the graph in this tab, step ${msg.done} of ${msg.total}`;
  return 'Starting Relate in this tab';
}
function engineChip(info, err) {
  const chip = $('#engine-strip');
  const text = $('#engine-text');
  if (err) {
    chip.dataset.mode = 'error';
    text.textContent = `Relate did not start in this tab (${err.message}). The recorded answer below is from the command line.`;
    return;
  }
  chip.dataset.mode = info.mode;
  text.textContent = info.mode === 'live'
    ? `Relate ${info.relate_version} running in this tab: ${Number(info.nodes).toLocaleString('en-US')} nodes, ${Number(info.relationships).toLocaleString('en-US')} relationships`
    : 'Sample data (?engine=sample), not the real graph';
}

// The hash, the call and "How this was answered" for any result card: the proof, out of the way.
const proof = (r) => [h('span', { hidden: true }, qaHash(r), qaCall(r)), howAnswered(r)];

// ---- 1. The problem at scale: web/data/scale.json (make web-data, kg), from the site template
// shared_plant_scale, then the same call again in this tab with its hash compared.
const titleCase = (t) => (t === t.toUpperCase() ? t.toLowerCase().replace(/\b[a-z]/g, (c) => c.toUpperCase()) : t);
const num = (n) => Number(n).toLocaleString('en-US');

function scaleItems(row) {
  const items = [];
  if (row.products_naming_a_plant) {
    items.push({
      value: `${Math.round((100 * row.products_sharing_a_plant) / row.products_naming_a_plant)}%`,
      label: 'of products share their plant with another labeler',
      def: `${num(row.products_sharing_a_plant)} of the ${num(row.products_naming_a_plant)} products whose label in force names a plant. Another labeler's product names the same plant.`,
    });
  }
  if (row.plants_named) {
    items.push({ value: num(row.plants_two_or_more_labelers), label: 'plants make for two or more labelers', def: `Of the ${num(row.plants_named)} plants named on a label in force.` });
  }
  const top = row.top_plants?.[0];
  if (top) {
    items.push({ value: num(top.labelers), label: `labelers name one plant, ${titleCase(top.name)}`, def: `DUNS ${top.duns}, named on ${num(top.products)} products. The plant named by the most labelers.` });
  }
  if (row.shortage_drugs) {
    items.push({
      value: `${num(row.shortage_drugs_shared_plant)} of ${num(row.shortage_drugs)}`,
      label: 'drugs in shortage have two or more labelers sharing a plant',
      def: `Drugs on FDA's shortage list (openFDA, ${fmtDay(row.shortage_snapshot)}). Another ${num(row.shortage_drugs_one_plant)} name exactly one plant.`,
    });
  }
  return items;
}

async function mountScale(engineP) {
  const data = await fetch(site('data/scale.json'), { cache: 'no-cache' }).then((res) => (res.ok ? res.json() : null)).catch(() => null);
  const today = data?.today;
  const items = today?.row ? scaleItems(today.row) : [];
  if (!items.length) return;
  $('#scale-out').replaceChildren(...items.map((n) => h('div', { class: 'scale-item' },
    h('dt', {}, n.label), h('dd', { class: 'scale-value' }, n.value), h('dd', { class: 'scale-def' }, n.def))));
  const note = $('#scale-note');
  note.textContent = `Labels in force on ${fmtDay(today.row.on_date)}, in FDA labels and FDA's registration list. A product's plant is a plant its label names. A different company means a different labeler.`;
  $('#scale').hidden = false;
  try {
    await engineP;
    const r = await runTool(data.tool ?? 'shared_plant_scale', today.args ?? {});
    note.append(' ', r.rows_sha256 === today.rows_sha256
      ? 'Computed again in this tab just now: the same rows and the same hash.'
      : 'Computed again in this tab just now, with a different hash from the build. See How this was answered.');
    note.after(h('div', { class: 'scale-how' }, howAnswered(r))); // not a qa result card: a site template, not one of the Python tools
  } catch { /* the template is not in this engine build: the file's numbers stand */ }
}

// ---- 2. Two disruptions, the same parts on each card: the labels naming the plant that day, and one
// buyer's backup check with its verdict and path. Each part paints at once from a recorded answer
// (web/data/recorded/, from the Python command line), then runs again live and compares the hash.
const getRecorded = (path) => fetch(site(path), { cache: 'no-cache' }).then((res) => (res.ok ? res.json() : null)).catch(() => null);

const EVENTS = [
  {
    exposure: { args: { plant: '059140764', on_date: '2024-09-26' }, recorded: 'data/recorded/north-cove-exposure.json', out: '#ev-nc-exposure', plantLine: '#ev-nc-plant' },
    check: { tool: 'check_against_event', args: { ndc: '0942-0641', event: 'helene-2024', on_date: '2024-09-26' }, recorded: 'data/recorded/north-cove.json', out: '#hero-result', plant: '059140764' },
  },
  {
    exposure: { args: { plant: '093132819', on_date: '2023-07-19' }, recorded: 'data/recorded/rocky-mount-exposure.json', out: '#ev-rm-exposure', plantLine: '#ev-rm-plant' },
    check: { tool: 'check_backup', args: { current_ndc: '62225-600', candidate_ndc: '82604-600', on_date: '2023-07-19' }, recorded: 'data/recorded/rocky-mount-check.json', out: '#rm-result', plant: '093132819' },
  },
];

// One line under each part: recorded, then confirmed live (or not).
function liveLine(r, recorded) {
  if (r._page?.mode === 'recorded') return h('p', { class: 'event-recorded', 'data-state': 'recorded' }, 'Recorded from the command line. Relate is starting in this tab to run it again.');
  if (!recorded) return '';
  const same = recorded.rows_sha256 === r.rows_sha256;
  return h('p', { class: 'event-recorded', 'data-state': same ? 'match' : 'differs' },
    same ? 'Run again live in this tab: the same rows and the same hash.' : 'Run again live in this tab with a different hash from the recording. See How this was answered.');
}

function renderExposure(ev, r, recorded) {
  const labelers = new Map();
  for (const row of r.rows) labelers.set(row.labeler, (labelers.get(row.labeler) ?? 0) + 1);
  const site0 = r.rows[0];
  if (site0) $(ev.plantLine).replaceChildren(`${String(site0.site_name).replace(/\.$/, '')}. DUNS `, h('code', {}, site0.site_duns));
  const top = [...labelers].sort((x, y) => y[1] - x[1]);
  const slot = $(ev.out);
  slot.replaceChildren(
    h('dl', { class: 'event-stats' },
      h('div', {}, h('dt', {}, 'labels named this plant that day'), h('dd', {}, String(r.rows.length))),
      h('div', {}, h('dt', {}, labelers.size === 1 ? 'labeler sold them' : 'labelers sold them'), h('dd', {}, String(labelers.size)))),
    h('p', { class: 'event-labelers' }, top.map(([name, n]) => `${name} ${n}`).join(', '), '.'),
    liveLine(r, recorded),
    h('div', { class: 'event-proof', 'data-qa': 'result' }, ...proof(r)));
  if (r._page?.mode !== 'recorded') slot.dataset.state = 'live';
}

// The buyer's check on each card: verdict, one sentence, the path.
function sentence(r) {
  const row = r.rows?.[0];
  if (r.tool === 'check_against_event' && r.verdict === 'SAME_PLANT') {
    const site0 = r.rows.flatMap((x) => x.nodes ?? []).find((n) => n.label === 'Site');
    return `Fenwal's label names ${site0?.name ?? 'the plant'} at DUNS ${site0?.key?.slice(1) ?? r.rows[0]?.site_duns ?? ''}, the plant the hurricane hit. The backup goes down with it.`;
  }
  if (r.tool === 'check_backup' && r.verdict === 'SAME_PLANT' && row) {
    return `${row.current_labeler} and ${row.candidate_labeler} are different labelers, and both labels in force that day name the same plant. The backup goes down with it.`;
  }
  return r.note ?? VERDICTS[r.verdict]?.says ?? '';
}
function verdictBlock(slot, r, { plant, recorded } = {}) {
  const g = toChains(r);
  // One path per card: the one through the plant that went down, so the two cards weigh the same.
  const through = plant ? g.chains.filter((c) => c.nodes.some((n) => n.key === `S${plant}`)) : [];
  if (through.length) { g.chains = through.slice(0, 1); g.total = 1; } // every row stays in How this was answered
  slot.replaceChildren(
    h('div', { class: 'verdict-line' }, qaVerdict(r.verdict, { big: true }), h('p', { class: 'event-says' }, sentence(r))),
    g.chains.length ? pathFigure(g, { label: `Path: ${sentence(r)}` }) : '',
    liveLine(r, recorded),
    ...proof(r));
  if (r._page?.mode !== 'recorded') slot.dataset.state = 'live';
}

async function mountEvents(engineP) {
  const parts = EVENTS.flatMap((ev) => [
    { kind: 'exposure', ev: ev.exposure, draw: (r, rec) => renderExposure(ev.exposure, r, rec), tool: 'plant_exposure', args: ev.exposure.args },
    { kind: 'check', ev: ev.check, draw: (r, rec) => verdictBlock($(ev.check.out), r, { plant: ev.check.plant, recorded: rec }), tool: ev.check.tool, args: ev.check.args },
  ]);
  $('#rm-result').dataset.qa = 'result';
  // Recorded first, all four at once.
  const recs = await Promise.all(parts.map(async (p) => {
    const rec = await getRecorded(p.ev.recorded);
    if (rec?.rows && $(p.ev.out).dataset.state !== 'live') p.draw({ ...rec, _page: { mode: 'recorded' } });
    return rec;
  }));
  try { await engineP; } catch {
    for (const el of document.querySelectorAll('.event-recorded[data-state="recorded"]')) el.textContent = 'Recorded from the command line. Relate did not start in this tab, so it could not be run again here.';
    return;
  }
  // Fenwal first (the first screen's answer), then the rest.
  for (const i of [1, 3, 0, 2]) {
    const p = parts[i];
    try { p.draw(await runTool(p.tool, p.args), recs[i]); } catch (err) {
      $(p.ev.out).append(h('p', { class: 'unknown-note' }, `It did not run again in this tab: ${err.message}`));
    }
  }
}

// ---- 3. One search box: products by name, labeler or NDC; plants by DUNS.
function mountSearch(engineP) {
  const form = $('#search-form');
  const input = $('#q');
  const list = $('#q-list');
  const out = $('#preset-out');
  let timer = null;
  let seq = 0;
  const close = () => { list.hidden = true; input.setAttribute('aria-expanded', 'false'); };
  const show = (r, title) => out.replaceChildren(resultCard(r, { title }));
  const working = (what) => out.replaceChildren(h('p', { class: 'muted working' }, `Running ${what} in this tab...`));
  const fail = (err) => out.replaceChildren(h('p', { class: 'unknown-note' }, err.message));

  const plant = async (duns) => {
    working('plant_exposure'); close();
    try {
      await engineP;
      const r = await runTool('plant_exposure', { plant: duns });
      show(r, `Labels in force today that name DUNS ${duns}`);
      out.querySelector('.preset-result')?.append(h('p', { class: 'preset-next' },
        h('a', { href: siteHref(`app/?q=${encodeURIComponent(duns)}`) }, 'Open this plant in the workspace'), '.'));
    } catch (e) { fail(e); }
  };
  const product = async (ndc, name) => {
    working('who_makes'); close();
    try {
      await engineP;
      const r = await runTool('who_makes', { ndc });
      show(r, `${name ?? `NDC ${ndc}`}: the plants its label names today`);
      out.querySelector('.preset-result')?.append(h('p', { class: 'preset-next' },
        h('a', { href: siteHref(`app/?q=${encodeURIComponent(ndc)}`) }, 'See its drug\'s labelers and shared plants in the workspace'), '.'));
    } catch (e) { fail(e); }
  };
  const suggest = async () => {
    const q = input.value.trim();
    const mine = ++seq;
    if (q.length < 2 || /^\d{9}$/.test(q)) { close(); return; }
    try {
      await engineP;
      const r = await runTool('find_product', { text: q, limit: 8 });
      if (mine !== seq) return;
      list.replaceChildren(...r.rows.map((row, i) => {
        const li = h('li', { role: 'option', id: `q-opt-${i}`, tabindex: '-1', 'data-ndc': row.ndc },
          h('span', { class: 'opt-name' }, row.name), h('span', { class: 'opt-meta' }, `${row.labeler}, NDC `, h('code', {}, row.ndc)));
        li.addEventListener('click', () => { input.value = row.ndc; product(row.ndc, `${row.labeler}'s ${row.name}`); });
        li.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); li.click(); }
          if (e.key === 'ArrowDown') { e.preventDefault(); li.nextElementSibling?.focus(); }
          if (e.key === 'ArrowUp') { e.preventDefault(); (li.previousElementSibling ?? input).focus(); }
          if (e.key === 'Escape') { close(); input.focus(); }
        });
        return li;
      }));
      if (!r.rows.length) list.replaceChildren(h('li', { class: 'opt-none' }, 'No product matches. Try a shorter name, an NDC, or a 9-digit DUNS.'));
      list.hidden = false;
      input.setAttribute('aria-expanded', 'true');
    } catch { close(); }
  };
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(suggest, 180); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' && !list.hidden) { e.preventDefault(); list.querySelector('[role="option"]')?.focus(); }
    if (e.key === 'Escape') close();
  });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const q = input.value.trim();
    const digits = q.replace(/\D/g, '');
    if (/^\d{9}$/.test(q.replace(/[\s-]/g, ''))) return plant(digits);
    if (/^[\d\s-]+$/.test(q) && digits.length >= 8) return product(q.replace(/\s/g, ''));
    const first = list.querySelector('[role="option"]');
    if (first) first.click();
    else if (q) suggest();
  });
}

async function boot() {
  const engineP = connect({ onProgress: (msg) => { $('#engine-text').textContent = progressText(msg); } });
  engineP.then((info) => engineChip(info), (err) => engineChip(null, err));
  mountScale(engineP);
  mountEvents(engineP);
  mountSearch(engineP);
  mountPresets($('#presets'), $('#preset-out'), { ready: engineP });
  mountEvalSummary($('#results-out'));
}

boot();
