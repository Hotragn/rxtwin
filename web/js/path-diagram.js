// Draws the paths a tool returned, as connected labelled boxes.
//
// Tools return each path as `nodes` (key, label, name) and `rels` (type, label
// dates) in walk order, for example Product -> Site <- Product for SAME_PLANT.
// Each distinct path is one lane. Arrows point the way the relationship points
// in the graph, so two arrows meeting at one box show what two products share.
// Boxes get a small, seeded wobble so they read as drawn by hand, the same on
// every load. Screen readers get each path as a sentence.

const NS = 'http://www.w3.org/2000/svg';

// Which label each relationship type starts from (CONTRACT section 2).
const START = { LABELS: 'Labeler', IS: 'Product', MADE_AT: 'Product', OTHER_OP: 'Product', REGISTERED_BY: 'Site', HIT: 'Event', SUBSTITUTE: 'Drug', ABOUT: 'Source' };
const KICKER = { Product: 'Product', Site: 'Factory on the label', Registrant: 'FDA registrant', Drug: 'Drug', Event: 'Event', Labeler: 'Labeler', None: 'Factory on the label' };
const SIDE = { current: 'Current product', candidate: 'Backup', both: 'Both', only: '' };


function codeFor(node) {
  if (node.label === 'Product') return `NDC ${node.key}`;
  if ((node.label === 'Site' || node.label === 'Registrant') && /^[SR]\d{9}$/.test(node.key)) return `DUNS ${node.key.slice(1)}`;
  if (node.label === 'Drug') return node.key;
  return '';
}

function labelerMap(rows) {
  const m = new Map();
  for (const r of rows) {
    if (r.ndc && r.labeler) m.set(r.ndc, r.labeler);
    if (r.current_ndc && r.current_labeler) m.set(r.current_ndc, r.current_labeler);
    if (r.candidate_ndc && r.candidate_labeler) m.set(r.candidate_ndc, r.candidate_labeler);
  }
  return m;
}

// A row without nodes/rels (who_makes, plant_exposure) becomes Product -> Site -> Registrant.
function synthesize(r) {
  if (!r.ndc) return null;
  if (!r.site_duns) return null;
  const nodes = [{ key: r.ndc, label: 'Product', name: r.product ?? r.name ?? '' }, { key: `S${r.site_duns}`, label: 'Site', name: r.site_name }];
  const rels = [{ type: 'MADE_AT', from: r.from ?? null, to: r.to ?? null, setid: r.setid ?? null, version: r.version ?? null }];
  if (r.registrant) {
    nodes.push({ key: r.registrant_duns ? `R${r.registrant_duns}` : `R:${r.registrant}`, label: 'Registrant', name: r.registrant });
    rels.push({ type: 'REGISTERED_BY' });
  }
  return { nodes, rels };
}

export function toChains(result, { max = 4 } = {}) {
  const rows = result.rows ?? [];
  const labelers = labelerMap(rows);
  const chains = new Map();
  for (const r of rows) {
    let path = r.nodes?.length ? { nodes: r.nodes, rels: r.rels ?? [] } : synthesize(r);
    let noFactory = false;
    if (!path) {
      // UNKNOWN or LABEL_NAMES_NO_FACTORY: the side whose label names no factory has no path.
      const ndc = r.side === 'candidate' ? r.candidate_ndc : r.side === 'current' ? r.current_ndc : r.ndc;
      if (ndc && (r.fact === 'NO_FACTORY_ON_LABEL' || result.status === 'LABEL_NAMES_NO_FACTORY')) {
        path = { nodes: [{ key: ndc, label: 'Product', name: r.product ?? r.name ?? '' }], rels: [] };
        noFactory = true;
      }
      if (!path) continue;
    }
    const key = `${path.nodes.map((n) => n.key).join('>')}|${r.side ?? ''}`;
    if (!chains.has(key)) {
      const nodes = path.nodes.map((n) => ({ ...n, labeler: n.label === 'Product' ? labelers.get(n.key) : undefined, code: codeFor(n) }));
      const rels = path.rels.map((rel, i) => ({ type: rel.type, dir: nodes[i]?.label === START[rel.type] ? 'fwd' : 'back', spans: [] }));
      if (noFactory) {
        nodes.push({ key: `none:${nodes[0].key}`, label: 'None', name: 'The label names no factory' });
        rels.push({ type: 'NONE', dir: 'fwd', spans: [] });
      }
      chains.set(key, { nodes, rels, side: r.side ?? 'only', verdict: r.verdict ?? result.verdict });
    }
    const c = chains.get(key);
    (path.rels ?? []).forEach((rel, i) => {
      if (rel.from && c.rels[i] && !c.rels[i].spans.some((s) => s.setid === rel.setid && s.version === rel.version)) {
        c.rels[i].spans.push({ from: rel.from, to: rel.to, setid: rel.setid, version: rel.version });
      }
    });
  }
  const all = [...chains.values()];
  // A node where two arrows meet is what the two ends share.
  for (const c of all) {
    c.nodes.forEach((n, i) => {
      const inLeft = i > 0 && c.rels[i - 1]?.dir === 'fwd';
      const inRight = i < c.nodes.length - 1 && c.rels[i]?.dir === 'back';
      n.meet = inLeft && inRight;
      n.shared = n.meet && ['SAME_PLANT', 'SAME_REGISTRANT'].includes(c.verdict);
    });
  }
  return { chains: all.slice(0, max), total: all.length, verdict: result.verdict };
}

// ---------- Drawing helpers

function rng(seed) {
  let s = 0;
  for (const ch of seed) s = (s * 31 + ch.charCodeAt(0)) >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 2 ** 32 - 0.5) * 2; };
}
function wobblyRect(x, y, w, h, seed, amt = 0.9) {
  const r = rng(seed);
  const j = () => r() * amt;
  const p = [[x + j(), y + j()], [x + w + j(), y + j()], [x + w + j(), y + h + j()], [x + j(), y + h + j()]];
  let d = `M${p[0][0].toFixed(1)},${p[0][1].toFixed(1)}`;
  for (let i = 0; i < 4; i++) {
    const a = p[i]; const b = p[(i + 1) % 4];
    const m = [(a[0] + b[0]) / 2 + j() * 1.4, (a[1] + b[1]) / 2 + j() * 1.4];
    d += ` Q${m[0].toFixed(1)},${m[1].toFixed(1)} ${b[0].toFixed(1)},${b[1].toFixed(1)}`;
  }
  return `${d} Z`;
}
function wrap(text, max, lines = 2) {
  const words = String(text ?? '').split(/\s+/).filter(Boolean);
  const out = [];
  let cur = '';
  for (const w of words) {
    if (cur && `${cur} ${w}`.length > max) { out.push(cur); cur = w; } else cur = cur ? `${cur} ${w}` : w;
  }
  if (cur) out.push(cur);
  if (out.length > lines) { out.length = lines; out[lines - 1] = `${out[lines - 1].slice(0, max - 3)}...`; }
  return out;
}
function el(name, attrs = {}, text) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
// Short lines that fit under an edge: "since 2022-02-11", or "2022-02-11" and "to 2025-11-25".
const isOpen = (to) => !to || String(to).startsWith('9999');
function spanLines(spans) {
  if (!spans.length) return [];
  if (spans.length > 1) return [`${spans.length} label versions`];
  const s = spans[0];
  if (!s.from) return [];
  return isOpen(s.to) ? [`since ${s.from}`] : [s.from, ` to ${s.to}`]; // the space keeps copied text readable
}

// ---------- Sentences for screen readers

function nodeName(n) {
  if (n.label === 'None') return 'no factory';
  const who = n.labeler ? `${n.labeler}'s ` : '';
  return `${who}${n.name || n.key}${n.code ? ` (${n.code})` : ''}`;
}
const VERB = {
  MADE_AT: { fwd: 'names as its factory', back: 'is also the factory named by' },
  REGISTERED_BY: { fwd: 'is registered with the FDA by', back: 'also registers' },
  HIT: { fwd: 'hit', back: 'was hit by' },
  IS: { fwd: 'is the drug', back: 'is also sold as' },
  SUBSTITUTE: { fwd: 'can be replaced by', back: 'can replace' },
  LABELS: { fwd: 'sells', back: 'is sold by' },
  NONE: { fwd: 'has a label that names', back: '' },
};
export function describe(graph) {
  return graph.chains.map((c) => {
    let s = nodeName(c.nodes[0]);
    c.rels.forEach((rel, i) => { s += `, which ${VERB[rel.type]?.[rel.dir] ?? rel.type} ${nodeName(c.nodes[i + 1])}`; });
    const shared = c.nodes.find((n) => n.shared);
    return `${SIDE[c.side] ? `${SIDE[c.side]}: ` : ''}${s}.${shared ? ` Shared: ${shared.name}.` : ''}`;
  });
}

// ---------- Layout and rendering

export function renderPath(graph, { vertical = false, label = 'Path' } = {}) {
  const W = vertical ? 260 : 188;
  const H = 86;
  const gap = vertical ? 56 : 112;
  const laneGap = 30;
  const cap = 22; // room for the lane caption
  const id = `p${Math.random().toString(36).slice(2, 8)}`;
  const longest = Math.max(...graph.chains.map((c) => c.nodes.length));
  const laneLen = (c) => (vertical ? (H + gap) * c.nodes.length - gap : H);
  const width = vertical ? W + 120 : longest * (W + gap) - gap;
  const height = graph.chains.reduce((acc, c) => acc + cap + laneLen(c) + laneGap, -laneGap);

  const svg = el('svg', { viewBox: `-4 -4 ${width + 8} ${height + 8}`, class: 'path-svg', role: 'img', 'aria-label': label, focusable: 'false' });
  svg.style.setProperty('--path-w', `${width + 8}px`);
  const defs = el('defs');
  const marker = el('marker', { id: `${id}-a`, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' });
  marker.append(el('path', { d: 'M0,1 L9,5 L0,9', class: 'path-arrowhead' }));
  defs.append(marker);
  svg.append(defs);

  let y0 = 0;
  for (const c of graph.chains) {
    if (SIDE[c.side] && graph.chains.length > 1) svg.append(el('text', { x: 0, y: y0 + 12, class: 'path-lane' }, SIDE[c.side].toUpperCase()));
    const top = y0 + cap;
    const pos = (i) => (vertical ? { x: 0, y: top + i * (H + gap) } : { x: i * (W + gap), y: top });

    c.rels.forEach((rel, i) => {
      const a = pos(i); const b = pos(i + 1);
      let d; let lx; let ly; let anchor = 'middle';
      if (vertical) {
        const x = a.x + 30;
        d = `M${x},${a.y + H} V${b.y}`;
        lx = x + 12; ly = a.y + H + gap / 2 - 2; anchor = 'start';
      } else {
        const yy = a.y + H / 2;
        d = `M${a.x + W},${yy} H${b.x}`;
        lx = a.x + W + gap / 2; ly = yy - 8;
      }
      const g = el('g', { class: `path-edge edge-${rel.type.toLowerCase()}` });
      const attrs = { d };
      attrs[rel.dir === 'fwd' ? 'marker-end' : 'marker-start'] = `url(#${id}-a)`;
      g.append(el('path', attrs));
      const ver = rel.spans.length === 1 && rel.spans[0].version ? ` v${rel.spans[0].version}` : '';
      g.append(el('text', { x: lx, y: ly, 'text-anchor': anchor, class: 'path-edge-label' }, rel.type === 'NONE' ? 'no MADE_AT' : `${rel.type}${ver}`));
      const lines = spanLines(rel.spans);
      if (lines.length) {
        const t = el('text', { x: lx, y: ly + (vertical ? 14 : 24), 'text-anchor': anchor, class: 'path-edge-date' });
        lines.forEach((line, i) => t.append(el('tspan', { x: lx, dy: i ? 12 : 0 }, line)));
        g.append(t);
      }
      svg.append(g);
    });

    c.nodes.forEach((n, i) => {
      const { x, y } = pos(i);
      const g = el('g', { class: `path-node node-${n.label.toLowerCase()}${n.shared ? ' is-shared' : ''}${n.meet ? ' is-meet' : ''}` });
      g.append(el('path', { d: wobblyRect(x, y, W, H, n.key + c.side), class: 'path-box' }));
      g.append(el('text', { x: x + 10, y: y + 16, class: 'path-kicker' }, (KICKER[n.label] ?? n.label).toUpperCase()));
      const title = n.label === 'Product' ? (n.name || n.labeler || n.key) : n.name;
      const lines = wrap(title, vertical ? 32 : 23, n.labeler ? 1 : 2);
      lines.forEach((t, k) => g.append(el('text', { x: x + 10, y: y + 35 + k * 15, class: 'path-title' }, t)));
      if (n.labeler && n.name) g.append(el('text', { x: x + 10, y: y + 52, class: 'path-sub' }, wrap(n.labeler, vertical ? 36 : 27, 1)[0]));
      if (n.code) g.append(el('text', { x: x + 10, y: y + H - 10, class: 'path-code' }, n.code));
      svg.append(g);
    });
    y0 = top + laneLen(c) + laneGap;
  }
  return svg;
}

// A figure with the drawing, re-laid out when its box gets narrow, and a list
// of sentences for screen readers.
export function pathFigure(graph, { label = 'The path that proves the verdict' } = {}) {
  const fig = document.createElement('figure');
  fig.className = 'path-figure';
  if (!graph.chains.length) return fig;
  const box = document.createElement('div');
  box.className = 'path-canvas';
  const list = document.createElement('ol');
  list.className = 'sr-only';
  for (const s of describe(graph)) {
    const li = document.createElement('li');
    li.textContent = s;
    list.append(li);
  }
  fig.append(box, list);
  if (graph.total > graph.chains.length) {
    const more = document.createElement('figcaption');
    more.className = 'small muted';
    more.textContent = `Showing ${graph.chains.length} of ${graph.total} paths. Every row is in the table below.`;
    fig.append(more);
  }
  const longest = Math.max(...graph.chains.map((c) => c.nodes.length));
  let vertical = null;
  const draw = (w) => {
    const v = w < longest * 190;
    if (v === vertical) return;
    vertical = v;
    box.replaceChildren(renderPath(graph, { vertical: v, label }));
  };
  draw(fig.clientWidth || 1000);
  new ResizeObserver((entries) => draw(entries[0].contentRect.width)).observe(fig);
  return fig;
}
