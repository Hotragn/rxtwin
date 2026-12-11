// Panel 5: product lookup. Find a product, then see every label version the store holds for it on a timeline:
// which plant each version named, and the dates it was in force. Events in the graph are marked.

import { tidy, explain, notFoundNote, longDate } from './inputs.js';
import { h, rowsTable } from '../ui.js';
import { runTool } from '../engine.js';
import { howAnswered } from './answered.js';
import { qaHash, qaCall } from './check.js';
import { cypher } from './cypher-door.js';
import { app } from './state.js';

const NS = 'http://www.w3.org/2000/svg';
const svgEl = (name, attrs = {}, text) => {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
const DAY = 86400000;
const t = (iso) => Date.parse(`${iso}T00:00:00Z`);
const todayIso = () => new Date().toISOString().slice(0, 10);
const isOpen = (to) => !to || String(to).startsWith('9999');

// One lane per label (set id); one row per site the label named; one bar per version.
export function timeline(rows, events = []) {
  const today = todayIso();
  const lanes = new Map();
  for (const r of rows) {
    if (!lanes.has(r.setid)) lanes.set(r.setid, new Map());
    const sites = lanes.get(r.setid);
    const sk = `${r.site_duns ?? 'none'}|${r.role}`;
    if (!sites.has(sk)) sites.set(sk, { site: r.site_name ?? 'No site', duns: r.site_duns, role: r.role, bars: [] });
    sites.get(sk).bars.push(r);
  }
  const froms = rows.map((r) => r.from).filter(Boolean).sort();
  const start = new Date(t(froms[0] ?? today));
  start.setUTCMonth(0, 1);
  const x0 = start.getTime() - 120 * DAY;
  const x1 = t(today) + 60 * DAY;
  const W = 900; const left = 236; const right = 20; const rowH = 26; const laneGap = 18; const top = 34;
  const X = (ms) => left + ((ms - x0) / (x1 - x0)) * (W - left - right);
  let height = top;
  for (const sites of lanes.values()) height += sites.size * rowH + laneGap;
  height += 10;
  const svg = svgEl('svg', { viewBox: `0 0 ${W} ${height}`, class: 'tl-svg', role: 'img',
    'aria-label': `Label timeline: ${rows.length} label version rows on ${lanes.size} label${lanes.size === 1 ? '' : 's'}. The same data is in the table below.` });
  // Year ticks
  for (let y = new Date(x0).getUTCFullYear() + 1; t(`${y}-01-01`) < x1; y++) {
    const x = X(t(`${y}-01-01`));
    svg.append(svgEl('line', { x1: x, x2: x, y1: top - 8, y2: height - 6, class: 'tl-year' }), svgEl('text', { x: x + 3, y: top - 14, class: 'tl-year-t' }, String(y)));
  }
  const tx = X(t(today));
  svg.append(svgEl('line', { x1: tx, x2: tx, y1: top - 8, y2: height - 6, class: 'tl-today' }), svgEl('text', { x: tx - 3, y: top - 14, class: 'tl-today-t', 'text-anchor': 'end' }, 'today'));
  for (const ev of events) {
    if (t(ev.date) < x0 || t(ev.date) > x1) continue;
    const x = X(t(ev.date));
    svg.append(svgEl('line', { x1: x, x2: x, y1: top - 4, y2: height - 6, class: 'tl-event' }),
      svgEl('text', { x: x + 4, y: height - 8, class: 'tl-event-t' }, ev.short));
  }
  let y = top;
  for (const [setid, sites] of lanes) {
    svg.append(svgEl('text', { x: 0, y: y + 11, class: 'tl-lane' }, `Label ${String(setid).slice(0, 8)}`));
    for (const s of sites.values()) {
      svg.append(svgEl('text', { x: 0, y: y + 23, class: 'tl-site' }, `${s.role === 'factory' ? '' : 'Other step: '}${String(s.site).slice(0, s.role === 'factory' ? 34 : 22)}`));
      for (const b of s.bars) {
        const a = X(t(b.from)); const z = X(Math.min(t(isOpen(b.to) ? today : b.to), x1));
        const g = svgEl('g', { class: `tl-bar ${s.role === 'factory' ? 'is-factory' : 'is-other'}${isOpen(b.to) ? ' is-current' : ''}` });
        g.append(svgEl('rect', { x: a, y: y + 12, width: Math.max(2, z - a), height: 14, rx: 1.5 }));
        g.append(svgEl('title', {}, `${String(setid).slice(0, 8)} version ${b.version}: ${b.from} to ${isOpen(b.to) ? 'now' : b.to}, ${s.role === 'factory' ? 'names' : 'lists for another step'} ${s.site}${s.duns ? ` (DUNS ${s.duns})` : ''}`));
        if (z - a > 26) g.append(svgEl('text', { x: a + 4, y: y + 23, class: 'tl-v' }, `v${b.version}`));
        svg.append(g);
      }
      y += rowH;
    }
    y += laneGap;
  }
  return h('figure', { class: 'tl' }, h('div', { class: 'tl-scroll', tabindex: '0', role: 'region', 'aria-label': 'Label timeline, scrolls sideways on narrow screens' }, svg),
    h('figcaption', { class: 'small muted' }, 'Each bar is one label version, from the day it took effect to the day the next one did, under the site it named. Dark bars name the plant that makes it (a manufacture step), green when the version is still in force; light bars name a site for another step, such as packing or testing. Red lines are events in the graph.'));
}

// What a query looks like: an NDC goes straight to the product; anything else may be a drug, a plant or a product name.
const looksNdc = (q) => /^\d{4,5}-\d{3,4}(-\d{1,2})?$/.test(q) || /^\d{10,11}$/.test(q);
const looksDuns = (q) => /^\d{1,9}$/.test(q) && !looksNdc(q);
const plural = (n, one, many = `${one}s`) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;
const card = (result, title, ...parts) => h('article', { class: 'ws-result', 'data-qa': 'result' },
  h('div', { class: 'ws-result-head' }, h('h3', { class: 'ws-result-title' }, title), qaHash(result), qaCall(result)),
  ...parts, howAnswered(result));

export function mountLookup(root) {
  const input = h('input', { type: 'search', id: 'lk-q', 'data-qa': 'search-input', autocomplete: 'off', spellcheck: 'false', 'aria-describedby': 'lk-hint', value: '' });
  const go = h('button', { type: 'submit', class: 'btn', 'data-qa': 'search-run' }, 'Check');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  const tries = ['heparin', 'Gland Pharma', '093132819', '0942-0641'].map((q) => {
    const b = h('button', { type: 'button', class: 'preset' }, q);
    b.addEventListener('click', () => { input.value = q; run(); });
    return b;
  });
  const form = h('form', { class: 'search-form', novalidate: true, role: 'search' },
    h('div', { class: 'field search-field' }, h('label', { for: 'lk-q' }, 'A drug, an NDC, a plant name or a DUNS'), input,
      h('span', { class: 'hint', id: 'lk-hint' }, 'For a drug: who sells it and whether their plants overlap. For a plant: every labeler and product whose label names it.')),
    h('div', { class: 'check-go' }, go));
  root.replaceChildren(h('div', { class: 'surface check-surface' }, form,
    h('div', { class: 'presets', role: 'group', 'aria-label': 'Try one' }, h('span', { class: 'presets-label', 'aria-hidden': 'true' }, 'Try'), ...tries)), out);
  let events = null;

  async function run(q = tidy(input.value)) {
    if (!q) { out.replaceChildren(h('p', { class: 'input-note', 'data-qa': 'input-note' }, 'Type a drug name such as heparin, an NDC such as 0942-0641, a plant name or a nine-digit DUNS.')); input.focus(); return; }
    input.value = q;
    go.disabled = true;
    out.replaceChildren(h('p', { class: 'working' }, 'Checking the graph...'));
    try {
      if (looksNdc(q)) { await showProduct(q); return; }
      const [drug, plant, prod] = await Promise.all([
        looksDuns(q) ? null : runTool('drug_labelers', { drug: q }).catch(() => null),
        runTool('plant_exposure', { plant: q }).catch(() => null),
        looksDuns(q) ? null : runTool('lookup_product', { text: q }).catch(() => null),
      ]);
      const parts = [];
      if (drug?.rows?.some((r) => r.labeler)) parts.push(...await drugView({ ...drug, rows: drug.rows.filter((r) => r.labeler) }));
      if (plant?.rows?.some((r) => r.site_duns)) parts.push(plantView({ ...plant, rows: plant.rows.filter((r) => r.site_duns) }));
      if (!parts.length && prod?.rows?.some((r) => r.ndc)) parts.push(productsView({ ...prod, rows: prod.rows.filter((r) => r.ndc) }));
      if (!parts.length) {
        parts.push(h('p', { class: 'input-note', 'data-qa': 'input-note' }, looksDuns(q)
          ? `No plant with DUNS ${q.padStart(9, '0')} is named by a label in force today. Check the number, or type the plant's name.`
          : `Nothing in the store matches "${q}" as a drug, a plant or a product. Try the generic name (heparin, not a brand), an NDC, or part of a plant's name.`));
      }
      out.replaceChildren(...parts);
    } catch (err) {
      out.replaceChildren(h('p', { class: 'input-note', 'data-qa': 'input-note' }, explain(err)));
    } finally {
      go.disabled = false;
    }
  }

  // A drug: who sells it, and the plants their labels name, with the plants more than one labeler depends on.
  async function drugView(drug) {
    const byDrug = new Map();
    for (const r of drug.rows) { if (!byDrug.has(r.drug_id)) byDrug.set(r.drug_id, []); byDrug.get(r.drug_id).push(r); }
    // The drug with the most labelers first; others matching the name are listed under it.
    const ranked = [...byDrug.entries()].sort((a, b) => b[1].length - a[1].length);
    const [drugId, labs] = ranked[0];
    const ndcs = [...new Set(labs.flatMap((r) => r.ndcs ?? []))];
    const lists = [];
    for (let i = 0; i < ndcs.length; i += 50) lists.push(await runTool('check_list', { ndcs: ndcs.slice(i, i + 50), on_date: drug.args.on_date }));
    const plants = new Map(); // duns -> { name, labelers: Set, products: Set }
    let noPlant = 0;
    for (const l of lists) for (const r of l.rows) {
      if (!r.plants?.length) { if (r.status !== 'NOT_FOUND') noPlant += 1; continue; }
      for (const p of r.plants) {
        if (!plants.has(p.duns)) plants.set(p.duns, { duns: p.duns, name: p.name, labelers: new Set(), products: new Set() });
        const e = plants.get(p.duns); e.labelers.add(r.labeler); e.products.add(r.ndc);
      }
    }
    const shared = [...plants.values()].filter((p) => p.labelers.size > 1).sort((a, b) => b.labelers.size - a.labelers.size);
    const name = labs[0].drug;
    const lead = shared.length
      ? `${plural(labs.length, 'labeler')} ${labs.length === 1 ? 'sells' : 'sell'} ${name} with a label in force on ${longDate(drug.args.on_date)}. Their labels name ${plural(plants.size, 'plant')}, and ${plural(shared.length, 'plant')} ${shared.length === 1 ? 'makes' : 'make'} it for more than one labeler. A backup from one of those labelers can go down with the product it backs up.`
      : `${plural(labs.length, 'labeler')} ${labs.length === 1 ? 'sells' : 'sell'} ${name} with a label in force on ${longDate(drug.args.on_date)}. Their labels name ${plural(plants.size, 'plant')}, and no plant is named by more than one of them.`;
    const sharedList = shared.length ? h('ul', { class: 'plain-list' }, ...shared.slice(0, 8).map((p) => h('li', {},
      h('strong', {}, p.name), h('span', { class: 'mono small' }, ` DUNS ${p.duns}`), `: ${plural(p.labelers.size, 'labeler')} (${[...p.labelers].join(', ')}), ${plural(p.products.size, 'product')}.`))) : '';
    const labTable = h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Labelers' },
      h('table', { class: 'rows' }, h('caption', {}, `Who sells ${name}`),
        h('thead', {}, h('tr', {}, ...['Labeler', 'Products', 'Labeler DUNS'].map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, ...labs.map((r) => h('tr', {}, h('td', {}, r.labeler), h('td', { class: 'num-cell' }, String(r.products)), h('td', { class: 'mono' }, r.labeler_duns ?? ''))))));
    const other = ranked.slice(1).map(([id, rs]) => `${rs[0].drug} (${plural(rs.length, 'labeler')})`);
    const parts = [card(drug, name,
      h('p', { class: 'lead-fact' }, lead),
      sharedList,
      labs.some((r) => r.products > (r.ndcs?.length ?? 0)) ? h('p', { class: 'note' }, `drug_labelers lists up to 20 NDCs for each labeler, so for a labeler with more products the plants come from its first 20.`) : '',
      noPlant ? h('p', { class: 'note' }, `${plural(noPlant, 'product')} of theirs ${noPlant === 1 ? 'has a label' : 'have labels'} in force that ${noPlant === 1 ? 'names' : 'name'} no plant, so ${noPlant === 1 ? 'it is' : 'they are'} counted apart.`) : '',
      labTable,
      other.length ? h('p', { class: 'note' }, `Also matching "${drug.args.drug.toLowerCase()}": ${other.join('; ')}.`) : '')];
    // The plant checks behind the overlap, one card per call, so every number has its hash.
    for (const l of lists) parts.push(card(l, `Plants named by ${plural(l.rows.length, 'product')} of ${name}`,
      rowsTable(l.rows.map((r) => ({ ...r, plant_names: (r.plants ?? []).map((p) => `${p.name} (${p.duns})`).join('; ') })), { caption: 'check_list', columns: ['ndc', 'name', 'labeler', 'status', 'plant_names'], limit: 15 })));
    return parts;
  }

  // A plant: every labeler and product whose label in force names it.
  function plantView(res) {
    const bySite = new Map();
    for (const r of res.rows) { if (!bySite.has(r.site_duns)) bySite.set(r.site_duns, { name: r.site_name, rows: [] }); bySite.get(r.site_duns).rows.push(r); }
    const sites = [...bySite.entries()].sort((a, b) => b[1].rows.length - a[1].rows.length);
    const blocks = sites.slice(0, 6).map(([duns, s]) => {
      const labs = new Map();
      for (const r of s.rows) labs.set(r.labeler, (labs.get(r.labeler) ?? 0) + 1);
      const off = h('button', { type: 'button', class: 'btn-secondary' }, 'Take it offline');
      off.addEventListener('click', async () => { const mod = await app.select('offline'); mod?.prefill(duns); });
      return h('div', { class: 'site-block' },
        h('p', { class: 'lead-fact' }, h('strong', {}, s.name), h('span', { class: 'mono small' }, ` DUNS ${duns}`), `: ${plural(s.rows.length, 'product label')} in force from ${plural(labs.size, 'labeler')} name this plant.`),
        h('p', { class: 'note' }, [...labs.entries()].sort((a, b) => b[1] - a[1]).map(([l, n]) => `${l} ${n}`).join(', '), '.'),
        h('div', { class: 'row-actions' }, off));
    });
    return card(res, sites.length > 1 ? `${sites.length} plants match "${res.args.plant}"` : `${sites[0][1].name}`,
      ...blocks,
      sites.length > 6 ? h('p', { class: 'note' }, `And ${sites.length - 6} more plants; type more of the name or the DUNS.`) : '',
      rowsTable(res.rows, { caption: 'Every product label in force that names the plant', columns: ['site_name', 'site_duns', 'ndc', 'product', 'labeler', 'from', 'version'], limit: 25 }));
  }

  // Product names that matched: pick one to see its label history.
  function productsView(res) {
    return card(res, `Products matching "${res.args.text.toLowerCase()}"`,
      h('ul', { class: 'pick-list' }, ...res.rows.map((r) => {
        const b = h('button', { type: 'button', class: 'pick' }, h('span', { class: 'pk-ndc' }, r.ndc), ` ${r.name}, ${r.labeler}`);
        b.addEventListener('click', () => run(r.ndc));
        return h('li', {}, b);
      })));
  }

  async function showProduct(ndc) {
    events ??= (await cypher('MATCH (e:Event) RETURN e.id AS id, e.name AS name, toString(e.date) AS date ORDER BY date').catch(() => ({ rows: [] }))).rows
      .map((e) => ({ ...e, short: e.id === 'helene-2024' ? 'Helene' : e.id === 'rocky-mount-2023' ? 'Rocky Mount tornado' : e.id }));
    const hist = await runTool('label_history', { ndc });
    const who = await runTool('who_makes', { ndc });
    if (!hist.rows.length) {
      const say = who.status === 'NOT_FOUND' || who.verdict === 'NOT_FOUND'
        ? notFoundNote({ ...who, rows: [{ side: 'product' }] })
        : `${hist.args.ndc} is in the store, but no label version for it is on record, so there is no history to draw.`;
      out.replaceChildren(h('p', { class: 'input-note', 'data-qa': 'input-note' }, say), howAnswered(hist));
      return;
    }
    const first = who.rows[0] ?? {};
    const versions = new Set(hist.rows.map((r) => `${r.setid}|${r.version}`)).size;
    const draw = h('button', { type: 'button', class: 'btn-secondary' }, 'Draw it in the explorer');
    draw.addEventListener('click', () => app.openExplorer(who.rows.some((r) => r.site_duns) ? who : hist));
    out.replaceChildren(
      card(hist, `${first.product ?? first.name ?? ''} ${hist.args.ndc}${first.labeler ? ` from ${first.labeler}` : ''}`.trim(),
        h('p', { class: 'lead-fact' }, `${plural(versions, 'label version')} on record. Today: `,
          who.status === 'NAMED' ? `${[...new Set(who.rows.map((r) => `${r.site_name} (DUNS ${r.site_duns})`))].join('; ')}.` : (who.note ?? 'no label in force today names a plant.')),
        timeline(hist.rows, events),
        h('div', { class: 'row-actions' }, draw),
        rowsTable(hist.rows, { caption: 'Every label version and the sites it named', columns: ['setid', 'version', 'from', 'to', 'role', 'site_name', 'site_duns', 'ops'], limit: 100 })),
      card(who, 'Plants named today, with their registrants',
        rowsTable(who.rows, { caption: 'who_makes', columns: ['site_name', 'site_duns', 'registrant', 'setid', 'version', 'from', 'to'] })));
  }

  form.addEventListener('submit', (e) => { e.preventDefault(); run(); });
  const q = new URLSearchParams(location.search).get('q');
  app.ready.then(() => run(q ? tidy(q) : '0942-0641'));
  return { run };
}
