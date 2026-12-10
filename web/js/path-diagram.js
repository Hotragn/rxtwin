// Draws the path a tool returned: labeler, product, factory, registrant.
// Boxes and connectors are drawn by hand in SVG with a small, seeded wobble,
// so they read like a diagram someone drew in draw.io and then traced.
// Screen readers get the same path as an ordered list of sentences.

const NS = 'http://www.w3.org/2000/svg';
const STAGES = ['labeler', 'product', 'site', 'registrant'];
const STAGE_TITLE = { labeler: 'Labeler', product: 'Product', site: 'Factory on the label', registrant: 'FDA registrant', none: 'Factory on the label' };

// Turn tool rows into nodes and edges. Rows look like
// {side?, ndc, product, labeler, site_duns, site_name, registrant, from?, to?}.
export function toGraph(result, { event } = {}) {
  const nodes = new Map();
  const edges = new Map();
  const add = (id, n) => { if (!nodes.has(id)) nodes.set(id, { id, sides: new Set(), ...n }); return nodes.get(id); };
  const link = (a, b, type, label) => { const k = `${a}>${b}`; if (!edges.has(k)) edges.set(k, { from: a, to: b, type, label }); };
  for (const r of result.rows ?? []) {
    if (!r.ndc) continue;
    const side = r.side ?? 'only';
    const L = add(`L:${r.labeler}`, { stage: 'labeler', title: r.labeler });
    const P = add(`P:${r.ndc}`, { stage: 'product', title: r.product ?? r.name ?? '', code: `NDC ${r.ndc}` });
    L.sides.add(side); P.sides.add(side);
    link(L.id, P.id, 'LABELS', 'LABELS');
    if (r.site_duns) {
      const S = add(`S:${r.site_duns}`, { stage: 'site', title: r.site_name, code: `DUNS ${r.site_duns}`, duns: r.site_duns });
      S.sides.add(side);
      const dates = r.from ? `${r.from} to ${r.to === '9999-12-31' ? 'now' : r.to}` : '';
      link(P.id, S.id, 'MADE_AT', dates ? `MADE_AT ${dates}` : 'MADE_AT');
      if (r.registrant) {
        const R = add(`R:${r.registrant}`, { stage: 'registrant', title: r.registrant });
        R.sides.add(side);
        link(S.id, R.id, 'REGISTERED_BY', 'REGISTERED_BY');
      }
    } else {
      const N = add(`N:${r.ndc}`, { stage: 'site', title: 'The label names no factory', none: true });
      N.sides.add(side);
      link(P.id, N.id, 'NONE', 'no MADE_AT');
    }
  }
  const verdict = result.verdict;
  for (const n of nodes.values()) {
    const shared = n.sides.has('current') && n.sides.has('candidate');
    n.shared = shared && ((verdict === 'SAME_PLANT' && n.stage === 'site') || (verdict === 'SAME_REGISTRANT' && n.stage === 'registrant'));
    if (event && n.duns === event.site_duns) n.event = event;
  }
  return { nodes: [...nodes.values()], edges: [...edges.values()], verdict };
}

function layout(graph) {
  // Each product gets a lane. Other nodes sit at the mean lane of their neighbours.
  const lanes = new Map();
  let lane = 0;
  for (const n of graph.nodes) if (n.stage === 'product') lanes.set(n.id, lane++);
  const pass = (stage, dir) => {
    for (const n of graph.nodes.filter((x) => x.stage === stage || (stage === 'site' && x.none))) {
      const nb = graph.edges
        .filter((e) => (dir === 'in' ? e.to === n.id : e.from === n.id))
        .map((e) => lanes.get(dir === 'in' ? e.from : e.to))
        .filter((v) => v !== undefined);
      if (nb.length) lanes.set(n.id, nb.reduce((a, b) => a + b, 0) / nb.length);
    }
  };
  pass('labeler', 'out');
  pass('site', 'in');
  pass('registrant', 'in');
  // Keep nodes in one stage from overlapping.
  for (const stage of STAGES) {
    const col = graph.nodes.filter((n) => n.stage === stage).sort((a, b) => lanes.get(a.id) - lanes.get(b.id));
    for (let i = 1; i < col.length; i++) {
      const prev = lanes.get(col[i - 1].id);
      if (lanes.get(col[i].id) < prev + 1) lanes.set(col[i].id, prev + 1);
    }
  }
  return { lanes, count: Math.max(1, ...[...lanes.values()].map((v) => v + 1)) };
}

// Seeded wobble so a box looks traced by hand but stays the same on every load.
function rng(seed) {
  let s = 0;
  for (const c of seed) s = (s * 31 + c.charCodeAt(0)) >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 2 ** 32 - 0.5) * 2; };
}
function wobblyRect(x, y, w, h, seed, amt = 0.9) {
  const r = rng(seed);
  const j = () => r() * amt;
  const p = [[x + j(), y + j()], [x + w + j(), y + j()], [x + w + j(), y + h + j()], [x + j(), y + h + j()]];
  const mid = (a, b) => [(a[0] + b[0]) / 2 + j() * 1.4, (a[1] + b[1]) / 2 + j() * 1.4];
  let d = `M${p[0][0].toFixed(1)},${p[0][1].toFixed(1)}`;
  for (let i = 0; i < 4; i++) {
    const a = p[i]; const b = p[(i + 1) % 4]; const m = mid(a, b);
    d += ` Q${m[0].toFixed(1)},${m[1].toFixed(1)} ${b[0].toFixed(1)},${b[1].toFixed(1)}`;
  }
  return d + ' Z';
}

function wrap(text, max) {
  const words = String(text ?? '').split(/\s+/);
  const lines = [];
  let cur = '';
  for (const w of words) {
    if ((cur + ' ' + w).trim().length > max && cur) { lines.push(cur); cur = w; } else cur = (cur + ' ' + w).trim();
  }
  if (cur) lines.push(cur);
  if (lines.length > 2) { lines.length = 2; lines[1] = lines[1].replace(/.{0,2}$/, '') + '...'; }
  return lines;
}

function el(name, attrs = {}, text) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}

export function describe(graph) {
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));
  const name = (n) => (n.code ? `${n.title} (${n.code})` : n.title);
  return graph.edges.map((e) => {
    const a = byId.get(e.from); const b = byId.get(e.to);
    if (e.type === 'LABELS') return `${name(a)} sells ${name(b)}.`;
    if (e.type === 'MADE_AT') return `The label of ${a.code} names the factory ${name(b)}${b.shared ? ', the plant both products share' : ''}${b.event ? `, hit by ${b.event.name}` : ''}.`;
    if (e.type === 'REGISTERED_BY') return `${name(a)} is registered with the FDA by ${b.title}${b.shared ? ', the registrant both share' : ''}.`;
    return `The label of ${a.code} names no factory.`;
  });
}

export function renderPath(graph, { vertical = false, label = 'Path' } = {}) {
  const { lanes, count } = layout(graph);
  const W = vertical ? 168 : 196;
  const H = 70;
  const gapStage = vertical ? 46 : 64;
  const gapLane = vertical ? 18 : 22;
  const top = 26; // room for the event tab
  const pos = (n) => {
    const s = n.none ? 2 : STAGES.indexOf(n.stage);
    const l = lanes.get(n.id) ?? 0;
    return vertical
      ? { x: l * (W + gapLane), y: top + s * (H + gapStage + top) }
      : { x: s * (W + gapStage), y: top + l * (H + gapLane + top) };
  };
  const width = vertical ? count * (W + gapLane) - gapLane : 4 * W + 3 * gapStage;
  const height = vertical ? 4 * (H + gapStage + top) - gapStage : count * (H + gapLane + top) - gapLane;

  const svg = el('svg', { viewBox: `-4 -4 ${width + 8} ${height + 8}`, class: 'path-svg', role: 'img', 'aria-label': label, focusable: 'false' });
  svg.style.setProperty('--path-w', `${width + 8}px`);
  const defs = el('defs');
  const marker = el('marker', { id: `arrow-${label.replace(/\W/g, '')}`, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' });
  marker.append(el('path', { d: 'M0,1 L9,5 L0,9', class: 'path-arrowhead' }));
  defs.append(marker);
  svg.append(defs);
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));

  for (const e of graph.edges) {
    const a = pos(byId.get(e.from)); const b = pos(byId.get(e.to));
    let d; let lx; let ly;
    if (vertical) {
      const x1 = a.x + W / 2; const y1 = a.y + H; const x2 = b.x + W / 2; const y2 = b.y - (byId.get(e.to).event ? top : 0);
      const my = y1 + (y2 - y1) / 2;
      d = `M${x1},${y1} V${my} H${x2} V${y2 - 1}`;
      lx = x2 + 6; ly = my + (x1 === x2 ? 4 : -6);
    } else {
      const x1 = a.x + W; const y1 = a.y + H / 2; const x2 = b.x; const y2 = b.y + H / 2;
      const mx = x1 + (x2 - x1) / 2;
      d = `M${x1},${y1} H${mx} V${y2} H${x2 - 1}`;
      lx = mx; ly = Math.min(y1, y2) - 7;
    }
    const g = el('g', { class: `path-edge edge-${e.type.toLowerCase()}` });
    g.append(el('path', { d, 'marker-end': `url(#arrow-${label.replace(/\W/g, '')})` }));
    const short = e.type === 'NONE' ? 'no MADE_AT' : e.type;
    g.append(el('text', { x: lx, y: ly, 'text-anchor': vertical ? 'start' : 'middle', class: 'path-edge-label' }, short));
    svg.append(g);
  }

  for (const n of graph.nodes) {
    const { x, y } = pos(n);
    const g = el('g', { class: `path-node node-${n.none ? 'none' : n.stage}${n.shared ? ' is-shared' : ''}${n.event ? ' is-hit' : ''}` });
    if (n.event) {
      g.append(el('path', { d: wobblyRect(x, y - top + 2, W, top - 2, n.id + 'e', 0.6), class: 'path-event-tab' }));
      g.append(el('text', { x: x + 10, y: y - top + 17, class: 'path-event-text' }, `Hit: ${n.event.name}`));
    }
    g.append(el('path', { d: wobblyRect(x, y, W, H, n.id), class: 'path-box' }));
    g.append(el('text', { x: x + 10, y: y + 15, class: 'path-kicker' }, STAGE_TITLE[n.none ? 'none' : n.stage].toUpperCase()));
    const lines = wrap(n.title, vertical ? 21 : 25);
    lines.forEach((t, i) => g.append(el('text', { x: x + 10, y: y + 32 + i * 15, class: 'path-title' }, t)));
    if (n.code) g.append(el('text', { x: x + 10, y: y + H - 8, class: 'path-code' }, n.code));
    svg.append(g);
  }
  return svg;
}

// A figure with the drawing, re-laid out when its box gets narrow,
// and a list of sentences for screen readers.
export function pathFigure(graph, { label = 'The path that proves the verdict' } = {}) {
  const fig = document.createElement('figure');
  fig.className = 'path-figure';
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
  let vertical = null;
  const draw = (w) => {
    const v = w < 620;
    if (v === vertical) return;
    vertical = v;
    box.replaceChildren(renderPath(graph, { vertical: v, label }));
  };
  draw(fig.clientWidth || 900);
  new ResizeObserver((entries) => draw(entries[0].contentRect.width)).observe(fig);
  return fig;
}
