// Panel 5: product lookup. Find a product, then see every label version we hold for it on a timeline:
// which plant each version named, and the dates it was in force. Events in the graph are marked.

import { tidy, explain, notFoundNote } from './inputs.js';
import { h, rowsTable } from '../ui.js';
import { runTool } from '../engine.js';
import { productCombo } from './combo.js';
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

export function mountLookup(root) {
  const combo = productCombo({ id: 'lk-ndc', label: 'Product', hint: 'A drug name, a labeler or an NDC. Try fenwal, or 0409-0155.', value: '0942-0641' });
  const go = h('button', { type: 'submit', class: 'btn' }, 'Look it up');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  const form = h('form', { class: 'inline-form', novalidate: true }, combo.el, go);
  root.replaceChildren(form, out);
  let events = null;

  async function run() {
    const ndc = tidy(combo.value);
    if (!ndc) { out.replaceChildren(h('p', { class: 'input-note', 'data-qa': 'input-note' }, 'Type a drug name, a labeler or an NDC, then pick a product from the list.')); combo.input.focus(); return; }
    go.disabled = true;
    out.replaceChildren(h('p', { class: 'muted working' }, 'Running label_history and who_makes in your browser...'));
    try {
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
      const draw = h('button', { type: 'button', class: 'btn-quiet' }, 'Draw it in the explorer');
      draw.addEventListener('click', () => app.openExplorer(who.rows.some((r) => r.site_duns) ? who : hist));
      out.replaceChildren(
        h('article', { class: 'ws-result', 'data-qa': 'result' },
          h('div', { class: 'ws-result-head' }, h('h3', { class: 'ws-result-title' }, `${first.product ?? first.name ?? ''} ${hist.args.ndc}`.trim(), first.labeler ? ` from ${first.labeler}` : ''), qaHash(hist), qaCall(hist)),
          h('p', { class: 'lead-fact' }, `${versions} label version${versions === 1 ? '' : 's'} on record. Today: `,
            who.status === 'NAMED' ? `${[...new Set(who.rows.map((r) => `${r.site_name} (DUNS ${r.site_duns})`))].join('; ')}.` : (who.note ?? 'no label in force today names a plant.')),
          timeline(hist.rows, events),
          h('div', { class: 'row-actions' }, draw),
          rowsTable(hist.rows, { caption: 'Every label version and the sites it named', columns: ['setid', 'version', 'from', 'to', 'role', 'site_name', 'site_duns', 'ops'], limit: 100 }),
          howAnswered(hist)),
        h('article', { class: 'ws-result', 'data-qa': 'result' },
          h('div', { class: 'ws-result-head' }, h('h3', { class: 'ws-result-title' }, 'Plants named today, with their registrants'), qaHash(who), qaCall(who)),
          rowsTable(who.rows, { caption: 'who_makes', columns: ['site_name', 'site_duns', 'registrant', 'setid', 'version', 'from', 'to'] }),
          howAnswered(who)));
    } catch (err) {
      out.replaceChildren(h('p', { class: 'input-note', 'data-qa': 'input-note' }, explain(err)));
    } finally {
      go.disabled = false;
    }
  }
  form.addEventListener('submit', (e) => { e.preventDefault(); run(); });
  app.ready.then(run);
}
