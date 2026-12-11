// Panel 2: the graph explorer.
//
// It starts from the path behind the last answer and grows one node at a time through relate's
// `neighbours` template (rxtwin/templates_site.json), which returns every edge of a node with its label
// dates and whether it is in force on a date. Dated edges carry their label versions; the date slider
// reruns the answer as of that day and redraws which label versions are in force, so a label change
// (Fenwal's 1000 mL bag, v6 to v7 on 2025-11-26) shows up as an edge changing under your eyes.
//
// Drawn by hand in the RxTwin look: boxes with a small seeded wobble, relationship names on the lines,
// out-of-force label versions dashed. Every box is a keyboard stop, and the graph is also given as text.

import { badDate, longDate, labelSpan } from './inputs.js';
import { h, verdictChip, VERDICTS } from '../ui.js';
import { runTool } from '../engine.js';
import { howAnswered } from './answered.js';
import { app } from './state.js';
import { EVENT_SAYS } from './check.js';

const NS = 'http://www.w3.org/2000/svg';
const W = 156;
const H = 70;
const MAX_NODES = 220;
const KICKER = { Product: 'Product', Site: 'Plant', Registrant: 'FDA registrant', Labeler: 'Labeler', Drug: 'Drug', Event: 'Event', Source: 'Outside record' };
const START = { LABELS: 'Labeler', IS: 'Product', MADE_AT: 'Product', OTHER_OP: 'Product', REGISTERED_BY: 'Site', HIT: 'Event', SUBSTITUTE: 'Drug', ABOUT: 'Source' };
const DATED_TOOLS = new Set(['check_backup', 'check_against_event', 'who_makes', 'plant_exposure', 'nearest_independent_source', 'check_backup_list', 'plants_you_cant_lose', 'outage_impact']);
const REL_SAYS = {
  LABELS: ['sells', 'is sold by'], IS: ['is the drug', 'is sold as'], MADE_AT: ['names as the plant that makes it', 'is named as the plant by'],
  OTHER_OP: ['names for another step (pack, label, test)', 'does another step for'], REGISTERED_BY: ['is registered with the FDA by', 'registers'],
  HIT: ['hit', 'was hit by'], SUBSTITUTE: ['has as a substitute', 'is a substitute for'], ABOUT: ['is about', 'is the subject of'],
};

const svgEl = (name, attrs = {}, text) => {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
const today = () => { const d = new Date(); const p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
const isOpen = (to) => !to || String(to).startsWith('9999');
const inForce = (s, d) => (s.from ? s.from <= d && (isOpen(s.to) || s.to > d) : null);
const codeOf = (n) => (n.label === 'Product' ? `NDC ${n.key}` : /^[SR]\d{9}$/.test(n.key) ? `DUNS ${n.key.slice(1)}` : n.label === 'Event' ? n.key : '');
const spanKey = (s) => `${s.setid ?? ''}|${s.version ?? ''}|${s.from ?? ''}`;
const DAY = 86400000;
const toDay = (iso) => Math.round(Date.parse(`${iso}T00:00:00Z`) / DAY);
const fromDay = (n) => new Date(n * DAY).toISOString().slice(0, 10);
// qa hook key: business key with a label letter for products (tests/e2e/HOOKS.md: P0942-0641, S059140764).
const qaKey = (n) => (n.label === 'Product' ? `P${n.key}` : n.key);
const shortSet = (s) => (s.setid ? `${String(s.setid).slice(0, 8)} v${s.version}` : '');

function rng(seed) {
  let s = 0;
  for (const ch of seed) s = (s * 31 + ch.charCodeAt(0)) >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 2 ** 32 - 0.5) * 2; };
}
// A box with soft corners.
function wobblyRect(x, y, w, hh, _seed, r = 10) {
  return `M${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + hh - r} Q${x + w},${y + hh} ${x + w - r},${y + hh} H${x + r} Q${x},${y + hh} ${x},${y + hh - r} V${y + r} Q${x},${y} ${x + r},${y} Z`;
}
// The name on up to `lines` lines; the last line is cut at a word if the name is longer.
function wrapName(text, max, lines) {
  const words = String(text ?? '').split(/\s+/).filter(Boolean);
  const out = [];
  let cur = '';
  for (const w of words) {
    if (cur && `${cur} ${w}`.length > max) { out.push(cur); cur = w; } else cur = cur ? `${cur} ${w}` : w;
  }
  if (cur) out.push(cur);
  if (out.length > lines) out.length = lines;
  return out.map((l) => (l.length > max ? l.slice(0, max) : l));
}

// ---------- The graph model

class Graph {
  constructor() { this.nodes = new Map(); this.edges = new Map(); }
  addNode(n, near) {
    if (!n?.key) return null;
    let node = this.nodes.get(n.key);
    if (!node) {
      if (this.nodes.size >= MAX_NODES) return null;
      node = { key: n.key, label: n.label, name: n.name ?? n.key, props: n.properties ?? null, x: near?.x ?? 0, y: near?.y ?? 0, placed: false, expanded: false, groups: [] };
      this.nodes.set(n.key, node);
    } else {
      if (n.properties && !node.props) node.props = n.properties;
      if (n.name && node.name === node.key) node.name = n.name;
    }
    return node;
  }
  addEdge(src, type, dst, span) {
    if (!this.nodes.has(src) || !this.nodes.has(dst)) return null;
    const id = `${src}|${type}|${dst}`;
    let e = this.edges.get(id);
    if (!e) { e = { id, src, dst, type, spans: new Map(), path: false }; this.edges.set(id, e); }
    if (span && (span.from || span.setid)) e.spans.set(spanKey(span), { from: span.from ?? null, to: span.to ?? null, setid: span.setid ?? null, version: span.version ?? null, ops: span.ops ?? null });
    return e;
  }
  degree(key) { let n = 0; for (const e of this.edges.values()) if (e.src === key || e.dst === key) n++; return n; }
}

// Paths from a tool result: rows with nodes/rels, or rows that name a product and its plant.
function pathsOf(result) {
  const out = [];
  const rows = (result?.rows ?? []).slice(0, 40);
  for (const r of rows) {
    if (r.nodes?.length) { out.push({ nodes: r.nodes, rels: r.rels ?? [] }); continue; }
    if (r.ndc && r.site_duns) {
      out.push({
        nodes: [{ key: r.ndc, label: 'Product', name: r.product ?? r.name ?? r.ndc }, { key: `S${r.site_duns}`, label: 'Site', name: r.site_name }],
        rels: [{ type: r.role === 'other' ? 'OTHER_OP' : 'MADE_AT', from: r.from, to: r.to, setid: r.setid, version: r.version, ops: r.ops }],
      });
    }
  }
  return out;
}

function seedKeys(result) {
  const a = result?.args ?? {};
  const keys = [a.current_ndc, a.candidate_ndc, a.ndc].filter(Boolean);
  if (a.plant && /^\d{9}$/.test(a.plant)) keys.push(`S${a.plant}`);
  if (a.event) keys.push(a.event);
  return keys;
}

// ---------- Layout: lanes for the answer's paths, rings for neighbours, then a short relaxation.

function layoutSeed(g, paths, vertical = false) {
  const placedRow = new Map();
  let lane = 0;
  for (const p of paths) {
    let laneUsed = false;
    p.nodes.forEach((n, i) => {
      const node = g.nodes.get(n.key);
      if (!node || node.placed) return;
      // Left to right on a wide canvas; top to bottom on a phone, where a row of boxes would not fit.
      node.x = vertical ? lane * (W + 40) : i * (W + 118);
      node.y = vertical ? i * (H + 64) : lane * (H + 70);
      node.placed = true; node.pinned = true; laneUsed = true;
      placedRow.set(n.key, lane);
    });
    if (laneUsed) lane++;
  }
  // A node shared by two lanes sits between them.
  for (const node of g.nodes.values()) {
    if (!node.placed) { node.x = 0; node.y = lane * (H + 70); node.placed = true; node.pinned = true; lane++; }
  }
}

function placeAround(g, parent, kids) {
  if (!kids.length) return;
  let cx = 0; let cy = 0; let n = 0;
  for (const node of g.nodes.values()) if (node.placed && node !== parent) { cx += node.x; cy += node.y; n++; }
  const away = n ? Math.atan2(parent.y - cy / n, parent.x - cx / n) : 0;
  const spread = Math.min(Math.PI * 1.6, 0.42 * kids.length + 0.6);
  const radius = 210 + Math.max(0, kids.length - 6) * 14;
  kids.forEach((k, i) => {
    const t = kids.length === 1 ? 0 : i / (kids.length - 1) - 0.5;
    const ang = away + t * spread;
    k.x = parent.x + Math.cos(ang) * radius * 1.25;
    k.y = parent.y + Math.sin(ang) * radius * 0.8;
    k.placed = true;
  });
}

// Push overlapping boxes apart and pull linked boxes together. Pinned boxes do not move.
function relax(g, steps = 120) {
  const nodes = [...g.nodes.values()];
  const edges = [...g.edges.values()].map((e) => [g.nodes.get(e.src), g.nodes.get(e.dst)]);
  for (let s = 0; s < steps; s++) {
    const cool = 1 - s / steps;
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i]; const b = nodes[j];
        const dx = b.x - a.x; const dy = b.y - a.y;
        const ox = W + 34 - Math.abs(dx); const oy = H + 30 - Math.abs(dy);
        if (ox > 0 && oy > 0) {
          const push = (ox < oy ? [Math.sign(dx || 1) * ox, 0] : [0, Math.sign(dy || 1) * oy]).map((v) => v * 0.5);
          if (!a.pinned && !b.pinned) { a.x -= push[0] / 2; a.y -= push[1] / 2; b.x += push[0] / 2; b.y += push[1] / 2; }
          else if (!a.pinned) { a.x -= push[0]; a.y -= push[1]; }
          else if (!b.pinned) { b.x += push[0]; b.y += push[1]; }
        }
      }
    }
    for (const [a, b] of edges) {
      if (!a || !b) continue;
      const dx = b.x - a.x; const dy = b.y - a.y;
      const d = Math.hypot(dx, dy) || 1;
      const f = ((d - 300) / d) * 0.02 * cool;
      if (!a.pinned) { a.x += dx * f; a.y += dy * f; }
      if (!b.pinned) { b.x -= dx * f; b.y -= dy * f; }
    }
  }
}

// Where the line from a box's centre towards (tx, ty) leaves the box.
function border(n, tx, ty) {
  const cx = n.x + W / 2; const cy = n.y + H / 2;
  const dx = tx - cx; const dy = ty - cy;
  if (!dx && !dy) return [cx, cy];
  const s = Math.min(Math.abs((W / 2 + 4) / (dx || 1e-9)), Math.abs((H / 2 + 4) / (dy || 1e-9)));
  return [cx + dx * s, cy + dy * s];
}

// ---------- The panel

// The neighbours record behind a box. It sits inside the answer's card, so it carries no data-qa hooks:
// the card's hooks (tests/e2e/HOOKS.md) must point at the answer, not at this lookup.
function quietHow(rec) {
  const how = howAnswered(rec, { rowsLimit: 30 });
  for (const el of [how, ...how.querySelectorAll('[data-qa]')]) el.removeAttribute('data-qa');
  return how;
}

export function mountExplorer(root) {
  const g = new Graph();
  let date = today();
  let seedResult = null;
  let selected = null;
  let view = { x: 0, y: 0, k: 1 };
  const records = new Map(); // key -> last neighbours result, for "How this was answered"
  let lastChange = '';

  // Controls
  const slider = h('input', { type: 'range', id: 'ex-date-range', min: toDay('2015-01-01'), max: toDay(today()), step: 1, 'aria-describedby': 'ex-date-said', list: 'ex-ticks' });
  const ticks = h('datalist', { id: 'ex-ticks' });
  const dateBox = h('input', { type: 'date', id: 'ex-date', min: '2015-01-01', max: today(), 'data-qa': 'as-of' });
  const prevBtn = h('button', { type: 'button', class: 'btn-quiet' }, 'Previous label change');
  const nextBtn = h('button', { type: 'button', class: 'btn-quiet' }, 'Next label change');
  const dateSaid = h('p', { class: 'ex-date-said', id: 'ex-date-said', 'aria-live': 'polite' });
  const verdictSlot = h('div', { class: 'ex-verdict', 'aria-live': 'polite' });
  const changeNote = h('p', { class: 'ex-change', 'aria-live': 'polite' });

  const svg = svgEl('svg', { class: 'ex-svg', role: 'group', 'aria-label': 'Graph explorer. Each box is a node; Tab moves between them, Enter shows its details.' });
  const defs = svgEl('defs');
  const mk = (id, cls) => {
    const m = svgEl('marker', { id, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' });
    m.append(svgEl('path', { d: 'M0,1 L9,5 L0,9', class: cls }));
    return m;
  };
  defs.append(mk('ex-arrow', 'ex-arrowhead'), mk('ex-arrow-path', 'ex-arrowhead path'), mk('ex-arrow-off', 'ex-arrowhead off'));
  const world = svgEl('g', { class: 'ex-world' });
  const edgeLayer = svgEl('g', { class: 'ex-edges' });
  const nodeLayer = svgEl('g', { class: 'ex-nodes' });
  world.append(edgeLayer, nodeLayer);
  svg.append(defs, world);

  const zoomIn = h('button', { type: 'button', class: 'btn-quiet ex-tool', 'aria-label': 'Zoom in' }, '+');
  const zoomOut = h('button', { type: 'button', class: 'btn-quiet ex-tool', 'aria-label': 'Zoom out' }, '−');
  const fitBtn = h('button', { type: 'button', class: 'btn-quiet ex-tool' }, 'Fit');
  const resetBtn = h('button', { type: 'button', class: 'btn-quiet ex-tool' }, 'Start again from the answer');
  const canvas = h('div', { class: 'ex-canvas' }, svg,
    h('div', { class: 'ex-tools', role: 'toolbar', 'aria-label': 'View' }, zoomIn, zoomOut, fitBtn),
    h('p', { class: 'ex-help' }, 'Drag to move the view or a box. Ctrl and the wheel zoom.'));
  const legend = h('ul', { class: 'ex-legend', 'aria-label': 'Legend' },
    h('li', {}, h('span', { class: 'lg lg-path' }), 'On the answer\'s path'),
    h('li', {}, h('span', { class: 'lg lg-edge' }), 'Other edge'),
    h('li', {}, h('span', { class: 'lg lg-off' }), 'Label version not in force on the date'),
    h('li', {}, h('span', { class: 'lg lg-shared' }), 'Shared plant'));
  const details = h('aside', { class: 'ex-details', 'aria-label': 'Selected node', 'aria-live': 'polite' }, h('p', { class: 'muted' }, 'Select a box to see its properties and open its neighbours.'));
  const asText = h('ol', { class: 'ex-text' });
  const status = h('p', { class: 'small muted ex-status', 'aria-live': 'polite' });

  root.dataset.qa = 'explorer';
  root.classList.add('explorer');
  // Closed, the explorer is just the answer's path. Open, it adds the date, the details and the legend.
  root.replaceChildren(
    h('div', { class: 'ex-stage' }, canvas, details),
    h('div', { class: 'ex-more' },
      h('div', { class: 'ex-date' },
        h('label', { for: 'ex-date-range' }, 'Labels in force on'),
        h('div', { class: 'ex-date-row' }, slider, ticks, h('label', { class: 'sr-only', for: 'ex-date' }, 'Date, typed'), dateBox),
        dateSaid,
        h('div', { class: 'row-actions ex-date-btns' }, prevBtn, nextBtn, resetBtn)),
      changeNote,
      h('div', { class: 'ex-foot' }, legend, status),
      h('details', { class: 'ex-astext' }, h('summary', {}, 'The graph in view, as text'), asText)));

  let opened = false;
  function setOpen(on) {
    opened = on;
    root.classList.toggle('is-open', on);
    root.dispatchEvent(new CustomEvent('ex-open', { detail: on }));
    requestAnimationFrame(() => fit());
  }

  // ---------- Drawing

  function draw() {
    world.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
    edgeLayer.replaceChildren();
    nodeLayer.replaceChildren();
    const shared = new Set();
    if (['SAME_PLANT', 'SAME_REGISTRANT'].includes(seedResult?.verdict)) {
      for (const r of seedResult.rows ?? []) {
        if (r.side === 'both' && r.nodes?.length) shared.add(r.nodes[Math.floor(r.nodes.length / 2)].key);
        if (r.fact === 'SHARED_SITE' && r.nodes) for (const n of r.nodes) if (n.label === 'Site') shared.add(n.key);
      }
    }
    // Pairs drawn more than once (two relationship types) get a small offset each.
    const pairCount = new Map();
    for (const e of g.edges.values()) {
      const a = g.nodes.get(e.src); const b = g.nodes.get(e.dst);
      if (!a || !b) continue;
      const pk = [e.src, e.dst].sort().join('~');
      const nth = pairCount.get(pk) ?? 0; pairCount.set(pk, nth + 1);
      const spans = [...e.spans.values()];
      const live = spans.filter((s) => inForce(s, date) !== false);
      const off = spans.length > 0 && live.length === 0;
      const [x1, y1] = border(a, b.x + W / 2, b.y + H / 2);
      const [x2, y2] = border(b, a.x + W / 2, a.y + H / 2);
      const nx = -(y2 - y1); const ny = x2 - x1; const nl = Math.hypot(nx, ny) || 1;
      const bend = nth * 26;
      const mx = (x1 + x2) / 2 + (nx / nl) * bend; const my = (y1 + y2) / 2 + (ny / nl) * bend;
      const cls = `ex-edge t-${e.type.toLowerCase()}${e.path ? ' is-path' : ''}${off ? ' is-off' : ''}`;
      const ge = svgEl('g', { class: cls });
      ge.append(svgEl('path', { d: `M${x1.toFixed(1)},${y1.toFixed(1)} Q${mx.toFixed(1)},${my.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`, 'marker-end': `url(#${off ? 'ex-arrow-off' : e.path ? 'ex-arrow-path' : 'ex-arrow'})` }));
      const lx = (x1 + 2 * mx + x2) / 4; const ly = (y1 + 2 * my + y2) / 4;
      const line2 = spans.length === 0 ? '' : off ? 'not in force'
        : live.length === 1 ? (live[0].setid ? `v${live[0].version} since ${live[0].from}` : `since ${live[0].from}`)
          : `${live.length} labels in force`;
      const hooks = spans.length ? live : [{}];
      for (const sp of hooks) {
        ge.append(svgEl('g', { 'data-qa': 'edge', 'data-type': e.type, 'data-src': e.src, 'data-dst': e.dst, 'data-setid': sp.setid ?? '', 'data-version': sp.version ?? '', 'data-from': sp.from ?? '', 'data-to': sp.to ?? '' }));
      }
      const t1 = svgEl('text', { x: lx, y: ly - 3, class: 'ex-edge-type', 'text-anchor': 'middle' }, e.type);
      ge.append(t1);
      if (line2) ge.append(svgEl('text', { x: lx, y: ly + 10, class: 'ex-edge-date', 'text-anchor': 'middle' }, line2));
      edgeLayer.append(ge);
    }
    for (const n of g.nodes.values()) {
      // One <text> with spaced tspans, so the accessible name is exactly the words on the box
      // (separate <text> elements read as one run-on word to assistive tech and to axe).
      const kicker = KICKER[n.label] ?? n.label;
      const lines = wrapName(n.name, 21, 2);
      const code = codeOf(n);
      const words = [kicker, n.expanded ? 'open' : null, ...lines, code || null].filter(Boolean);
      const gn = svgEl('g', {
        class: `ex-node n-${n.label.toLowerCase()}${n.key === selected ? ' is-selected' : ''}${shared.has(n.key) ? ' is-shared' : ''}${n.expanded ? ' is-open' : ''}`,
        transform: `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`, tabindex: '0', role: 'button',
        'aria-label': words.join(' '),
        'aria-pressed': String(n.key === selected), 'data-node': n.key, 'data-qa': 'node', 'data-key': qaKey(n), 'data-label': n.label,
      });
      if (n.key === selected) gn.append(svgEl('rect', { x: -5, y: -5, width: W + 10, height: H + 10, rx: 14, class: 'ex-sel' }));
      gn.append(svgEl('path', { d: wobblyRect(0, 0, W, H, n.key), class: 'ex-box' }));
      const t = svgEl('text', {});
      const span = (x, y, cls, text, anchor) => svgEl('tspan', { x, y, class: cls, 'text-anchor': anchor }, text);
      t.append(span(9, 15, 'ex-kicker', kicker));
      if (n.expanded) t.append(' ', span(W - 9, 15, 'ex-open', 'open', 'end'));
      lines.forEach((line, i) => t.append(' ', span(9, 32 + i * 15, 'ex-name', line)));
      if (code) t.append(' ', span(9, H - 9, 'ex-code', code));
      gn.append(t);
      nodeLayer.append(gn);
    }
    // As text, for screen readers and for copying.
    asText.replaceChildren(...[...g.edges.values()].map((e) => {
      const a = g.nodes.get(e.src); const b = g.nodes.get(e.dst);
      const spans = [...e.spans.values()];
      const when = spans.length ? ` (${spans.map((s) => `${shortSet(s) || 'label'} ${s.from} to ${isOpen(s.to) ? 'now' : s.to}${inForce(s, date) ? ', in force' : ', not in force'}`).join('; ')})` : '';
      return h('li', {}, `${a.name} ${REL_SAYS[e.type]?.[0] ?? e.type} ${b.name}${when}.`);
    }));
    status.textContent = `${g.nodes.size} boxes and ${g.edges.size} lines in view${g.nodes.size >= MAX_NODES ? `, the most this view shows (${MAX_NODES})` : ''}.`;
    updateTicks();
  }

  function fit() {
    const box = svg.getBoundingClientRect();
    const ns = [...g.nodes.values()];
    if (!ns.length || !box.width) return;
    const minX = Math.min(...ns.map((n) => n.x)) - 40; const maxX = Math.max(...ns.map((n) => n.x + W)) + 40;
    const minY = Math.min(...ns.map((n) => n.y)) - 40; const maxY = Math.max(...ns.map((n) => n.y + H)) + 40;
    const k = Math.min(1.15, box.width / (maxX - minX), box.height / (maxY - minY));
    if (k >= 0.6) {
      view = { k, x: (box.width - (maxX - minX) * k) / 2 - minX * k, y: (box.height - (maxY - minY) * k) / 2 - minY * k };
    } else {
      // Too much to fit and stay readable: keep the text legible and centre on the selected box.
      const c = g.nodes.get(selected) ?? ns[0];
      view = { k: 0.72, x: box.width / 2 - (c.x + W / 2) * 0.72, y: box.height / 2 - (c.y + H / 2) * 0.72 };
    }
    world.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
  }

  // New boxes slide out from their parent, unless the reader asked for less motion.
  function animateFrom(moves, done) {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce || !moves.length) { done(); return; }
    const t0 = performance.now();
    const step = (t) => {
      const p = Math.min(1, (t - t0) / 380);
      const e = 1 - (1 - p) ** 3;
      for (const m of moves) { m.node.x = m.x0 + (m.x1 - m.x0) * e; m.node.y = m.y0 + (m.y1 - m.y0) * e; }
      draw();
      if (p < 1) requestAnimationFrame(step); else done();
    };
    requestAnimationFrame(step);
  }

  // ---------- Details of the selected node

  function showDetails(key) {
    const n = g.nodes.get(key);
    if (!n) { details.replaceChildren(h('p', { class: 'muted' }, 'Select a box to see its properties and open its neighbours.')); return; }
    const props = n.props ?? {};
    const dl = h('dl', { class: 'ex-props', 'data-qa': 'node-props' }, ...Object.keys(props).sort().flatMap((k) => {
      const v = props[k];
      return [h('dt', {}, k), h('dd', { class: 'mono' }, v === null || v === undefined ? '' : Array.isArray(v) ? v.join(', ') : String(v))];
    }));
    const open = h('button', { type: 'button', class: 'btn', 'data-qa': 'expand' }, n.expanded ? 'Open neighbours again' : 'Open neighbours');
    open.addEventListener('click', () => expand(key));
    const lines = [...g.edges.values()].filter((e) => e.src === key || e.dst === key);
    const edgesList = h('ul', { class: 'ex-lines' }, ...lines.map((e) => {
      const other = g.nodes.get(e.src === key ? e.dst : e.src);
      const dir = e.src === key ? 0 : 1;
      const spans = [...e.spans.values()].sort((x, y) => String(y.from).localeCompare(String(x.from)));
      return h('li', {},
        h('span', {}, `${REL_SAYS[e.type]?.[dir] ?? e.type} `, h('b', {}, other?.name ?? ''), ` (${e.type})`),
        spans.length ? h('ul', { class: 'ex-spans' }, ...spans.map((s) => h('li', { class: inForce(s, date) ? 'on' : 'off' },
          h('span', { class: 'mono' }, shortSet(s) || 'dated'), ` ${s.from} to ${isOpen(s.to) ? 'now' : s.to}`,
          h('span', { class: 'ex-inforce' }, inForce(s, date) ? ' in force' : ' not in force')))) : '');
    }));
    const groups = n.groups.length ? h('ul', { class: 'ex-groups' }, ...n.groups.map((gr) => h('li', {},
      h('code', {}, gr.type), ` ${gr.dir === 'out' ? 'out' : 'in'}: ${gr.total} edge${gr.total === 1 ? '' : 's'}${n.expanded && gr.total > gr.shown ? `, ${gr.shown} shown` : ''}`))) : '';
    const more = n.expanded && n.groups.some((gr) => gr.total > gr.shown) && (n.limit ?? 25) < 100
      ? h('button', { type: 'button', class: 'btn-quiet' }, 'Show up to 100 per group') : null;
    more?.addEventListener('click', () => expand(key, 100));
    const rec = records.get(key);
    details.replaceChildren(
      h('p', { class: 'ex-d-kicker' }, KICKER[n.label] ?? n.label),
      h('h3', { class: 'ex-d-name' }, n.name),
      codeOf(n) ? h('p', { class: 'mono ex-d-code' }, codeOf(n)) : '',
      h('div', { class: 'row-actions' }, open, more),
      groups,
      lines.length ? h('h4', { class: 'mini-head' }, 'Lines in view') : '', lines.length ? edgesList : '',
      Object.keys(props).length ? h('h4', { class: 'mini-head' }, 'Properties') : '', dl,
      rec ? quietHow(rec) : '');
  }

  // A box drawn from an answer's path has no properties yet: one small neighbours call brings them,
  // with how many edges of each type the node has, without drawing any.
  async function loadProps(key) {
    const n = g.nodes.get(key);
    if (!n || n.props) return;
    try {
      const r = await runTool('neighbours', { key, on_date: date, limit: 1 });
      n.props = r.rows[0]?.properties ?? {};
      if (!n.expanded) n.groups = r.rows.filter((x) => x.rel_type).map((x) => ({ type: x.rel_type, dir: x.direction, total: x.group_total, shown: 0 }));
      if (!records.has(key)) records.set(key, r);
      if (selected === key) showDetails(key);
    } catch { /* the details just show no properties */ }
  }

  function select(key, { focus = false, open = true } = {}) {
    if (open && !opened) setOpen(true);
    selected = key;
    draw();
    showDetails(key);
    loadProps(key);
    if (focus) nodeLayer.querySelector(`[data-node="${CSS.escape(key)}"]`)?.focus();
  }

  // ---------- Queries

  async function expand(key, limit = 25) {
    const parent = g.nodes.get(key);
    if (!parent) return;
    status.textContent = `Running neighbours for ${parent.name}...`;
    let r;
    try {
      r = await runTool('neighbours', { key, on_date: date, limit });
    } catch (err) {
      status.textContent = `neighbours did not run: ${err.message}`;
      return;
    }
    records.set(key, r);
    if (r.rows[0]?.properties) parent.props = r.rows[0].properties;
    const groups = new Map();
    const kids = [];
    let refused = 0;
    for (const row of r.rows) {
      if (!row.neighbour) continue;
      groups.set(`${row.rel_type}|${row.direction}`, { type: row.rel_type, dir: row.direction, total: row.group_total, shown: (groups.get(`${row.rel_type}|${row.direction}`)?.shown ?? 0) + 1 });
      const existed = g.nodes.has(row.neighbour.key);
      const m = g.addNode(row.neighbour, parent);
      if (!m) { refused++; continue; }
      if (!existed) kids.push(m);
      const [src, dst] = row.direction === 'out' ? [key, m.key] : [m.key, key];
      g.addEdge(src, row.rel_type, dst, row.rel);
    }
    parent.expanded = true;
    parent.groups = [...groups.values()];
    parent.limit = limit;
    placeAround(g, parent, kids);
    const targets = kids.map((k) => ({ node: k, x1: k.x, y1: k.y }));
    relax(g);
    const moves = targets.map((t) => ({ node: t.node, x0: parent.x, y0: parent.y, x1: t.node.x, y1: t.node.y }));
    for (const m of moves) { m.node.x = m.x0; m.node.y = m.y0; }
    animateFrom(moves, () => { selected = key; fit(); select(key, { focus: true }); });
    if (refused) status.textContent = `${refused} neighbours not drawn: the view holds at most ${MAX_NODES} boxes. Start again from the answer to clear it.`;
  }

  async function seed(result, { keepDate = false } = {}) {
    seedResult = result;
    if (!keepDate) {
      date = result?.rows?.[0]?.on_date ?? result?.args?.on_date ?? today();
      setDate(date, { rerun: false });
    }
    g.nodes.clear(); g.edges.clear(); records.clear(); selected = null;
    const paths = pathsOf(result);
    for (const p of paths) {
      for (const n of p.nodes) g.addNode(n);
      p.rels.forEach((rel, i) => {
        const a = p.nodes[i]; const b = p.nodes[i + 1];
        if (!a || !b) return;
        const fwd = a.label === START[rel.type];
        const e = g.addEdge(fwd ? a.key : b.key, rel.type, fwd ? b.key : a.key, rel);
        if (e) e.path = true;
      });
    }
    layoutSeed(g, paths, svg.getBoundingClientRect().width < 560);
    showVerdict();
    draw();
    fit();
    // An answer with no path (UNKNOWN, or a tool that returns no plant) still opens its products.
    if (!g.nodes.size) {
      for (const k of seedKeys(result)) { g.addNode({ key: k, label: /^S\d{9}$/.test(k) ? 'Site' : /^\d{4,5}-\d{3,4}$/.test(k) ? 'Product' : 'Event', name: k }); }
      layoutSeed(g, []);
      draw(); fit();
      const first = [...g.nodes.keys()];
      for (const k of first) await expand(k);
    } else {
      const firstProduct = [...g.nodes.values()].find((n) => n.label === 'Product') ?? [...g.nodes.values()][0];
      select(firstProduct.key, { open: false });
    }
  }

  function showVerdict() {
    const r = seedResult;
    if (!r) { verdictSlot.replaceChildren(); return; }
    const head = h('p', { class: 'ex-q' }, h('span', { class: 'panel-label' }, 'The answer drawn here'), ' ', h('code', {}, r.tool),
      ` on ${r.rows?.[0]?.on_date ?? r.args?.on_date ?? 'its default date'}`);
    const v = r.verdict;
    verdictSlot.replaceChildren(head, v
      ? h('div', { class: 'ex-v' }, verdictChip(v), h('span', {}, (r.tool === 'check_against_event' && EVENT_SAYS[v]) || r.note || VERDICTS[v]?.says || ''))
      : h('p', { class: 'small' }, `${r.rows?.length ?? 0} rows.`));
  }

  // ---------- Date

  function boundaries() {
    const set = new Set();
    for (const e of g.edges.values()) for (const s of e.spans.values()) {
      if (s.from) set.add(s.from);
      if (s.to && !isOpen(s.to)) set.add(s.to);
    }
    return [...set].sort();
  }
  function updateTicks() {
    ticks.replaceChildren(...boundaries().filter((d) => d >= '2015-01-01').map((d) => h('option', { value: toDay(d) })));
    const b = boundaries();
    prevBtn.disabled = !b.some((d) => d < date);
    nextBtn.disabled = !b.some((d) => d > date && d <= today());
  }

  // What changed between two dates, edge by edge.
  function diff(before, after) {
    const out = [];
    for (const e of g.edges.values()) {
      for (const s of e.spans.values()) {
        const a = inForce(s, before); const b = inForce(s, after);
        if (a === b || a === null) continue;
        out.push(`${shortSet(s) || e.type} ${b ? 'is in force' : 'is not in force'} (${g.nodes.get(e.src)?.name} ${e.type} ${g.nodes.get(e.dst)?.name})`);
      }
    }
    return out;
  }

  let rerunTimer = null;
  let rerunSeq = 0;
  function setDate(d, { rerun = true } = {}) {
    const before = date;
    date = d;
    slider.value = String(toDay(d));
    dateBox.value = d;
    dateSaid.textContent = `Showing the labels in force on ${d}.`;
    const changes = rerun ? diff(before, d) : [];
    if (changes.length) {
      lastChange = `From ${before} to ${d}, ${changes.length} edge${changes.length === 1 ? '' : 's'} changed. On ${d}: ${changes.slice(0, 4).join('; ')}${changes.length > 4 ? '; and more' : ''}.`;
      changeNote.textContent = lastChange;
    }
    if (!rerun) return;
    draw();
    if (selected) showDetails(selected);
    clearTimeout(rerunTimer);
    rerunTimer = setTimeout(rerunSeed, 220);
  }

  // The answer itself is rerun as of the new date, so the verdict and its path can change too.
  async function rerunSeed() {
    if (!seedResult || !DATED_TOOLS.has(seedResult.tool)) return;
    const mine = ++rerunSeq;
    const args = { ...seedResult.args, on_date: date };
    if (seedResult.tool === 'check_backup_list') args.pairs = (seedResult.args.pairs ?? []).map((p) => [p.current, p.candidate]);
    let r;
    try { r = await runTool(seedResult.tool, args); } catch (err) { status.textContent = `The answer did not rerun: ${err.message}`; return; }
    if (mine !== rerunSeq) return;
    const was = seedResult.verdict;
    seedResult = r;
    app.setLast(r);
    for (const e of g.edges.values()) e.path = false;
    const paths = pathsOf(r);
    const fresh = [];
    for (const p of paths) {
      p.nodes.forEach((n, i) => {
        if (g.nodes.has(n.key)) return;
        const m = g.addNode(n);
        if (!m) return;
        // Place it next to the box it is linked to on the path.
        const near = [p.nodes[i - 1], p.nodes[i + 1]].map((x) => x && g.nodes.get(x.key)).find((x) => x && x.placed);
        if (near) placeAround(g, near, [m]);
        fresh.push(m);
      });
      p.rels.forEach((rel, i) => {
        const a = p.nodes[i]; const b = p.nodes[i + 1];
        if (!a || !b) return;
        const fwd = a.label === START[rel.type];
        const e = g.addEdge(fwd ? a.key : b.key, rel.type, fwd ? b.key : a.key, rel);
        if (e) e.path = true;
      });
    }
    if (fresh.length) { const loose = fresh.filter((m) => !m.placed); if (loose.length) placeAround(g, [...g.nodes.values()][0], loose); relax(g); }
    showVerdict();
    if (was !== r.verdict && r.verdict) changeNote.textContent = `${lastChange ? `${lastChange} ` : ''}On ${date} the answer is ${r.verdict}, where it was ${was ?? 'something else'}.`;
    draw();
    if (fresh.length) fit();
  }

  slider.addEventListener('input', () => setDate(fromDay(Number(slider.value))));
  dateBox.addEventListener('change', async () => {
    const v = dateBox.value;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) { dateSaid.textContent = badDate(dateBox) ?? 'Type a date as YYYY-MM-DD, or move the slider.'; return; }
    if (v > today()) { dateSaid.textContent = `${longDate(v)} is in the future. The graph holds labels up to today, so the explorer stops at today.`; return; }
    if (v < dateBox.min) {
      const s = await labelSpan();
      dateSaid.textContent = `The explorer starts on ${longDate(dateBox.min)}.${s?.first ? ` The earliest label version in the store took effect on ${longDate(s.first)}.` : ''}`;
      return;
    }
    setDate(v);
  });
  prevBtn.addEventListener('click', () => { const b = boundaries().filter((d) => d < date); if (b.length) setDate(b[b.length - 1]); });
  nextBtn.addEventListener('click', () => { const b = boundaries().filter((d) => d > date && d <= today()); if (b.length) setDate(b[0]); });
  resetBtn.addEventListener('click', () => seedResult && seed(app.last ?? seedResult, { keepDate: true }));

  // ---------- Pointer and keyboard

  let drag = null;
  svg.addEventListener('pointerdown', (e) => {
    const nodeEl = e.target.closest('.ex-node');
    drag = { x: e.clientX, y: e.clientY, key: nodeEl?.dataset.node ?? null, moved: false, vx: view.x, vy: view.y };
    if (drag.key) { const n = g.nodes.get(drag.key); drag.nx = n.x; drag.ny = n.y; }
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x; const dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    drag.moved = true;
    if (drag.key) {
      const n = g.nodes.get(drag.key);
      n.x = drag.nx + dx / view.k; n.y = drag.ny + dy / view.k; n.pinned = true;
      draw();
    } else {
      view.x = drag.vx + dx; view.y = drag.vy + dy;
      world.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
    }
  });
  svg.addEventListener('pointerup', () => {
    if (drag && !drag.moved && drag.key) select(drag.key, { focus: true });
    drag = null;
  });
  svg.addEventListener('wheel', (e) => {
    if (!e.ctrlKey && !e.metaKey) return; // plain wheel scrolls the page
    e.preventDefault();
    zoomAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.offsetX, e.offsetY);
  }, { passive: false });
  svg.addEventListener('keydown', (e) => {
    const nodeEl = e.target.closest?.('.ex-node');
    if (!nodeEl) return;
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(nodeEl.dataset.node, { focus: true }); }
  });
  function zoomAt(f, cx, cy) {
    const k = Math.max(0.25, Math.min(2.5, view.k * f));
    view.x = cx - ((cx - view.x) * k) / view.k;
    view.y = cy - ((cy - view.y) * k) / view.k;
    view.k = k;
    world.setAttribute('transform', `translate(${view.x},${view.y}) scale(${view.k})`);
  }
  const centre = () => { const b = svg.getBoundingClientRect(); return [b.width / 2, b.height / 2]; };
  zoomIn.addEventListener('click', () => zoomAt(1.2, ...centre()));
  zoomOut.addEventListener('click', () => zoomAt(1 / 1.2, ...centre()));
  fitBtn.addEventListener('click', fit);

  return { el: root, seed: (r) => seed(r), setDate, open: setOpen, get isOpen() { return opened; }, fit, get date() { return date; }, graph: g };
}
