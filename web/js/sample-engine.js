// SAMPLE ENGINE, for building the page before the live WASM engine lands.
// It answers the typed tools from a slice of the Dec 8 kill-check store
// (web/data/sample/graph.json), in the same shapes as rxtwin/tools.py.
// That slice has no label dates and no registrants, so the registrant is the
// site itself. Nothing here is a result, and the page says so in a banner.

import { rowsHash } from './canon.js';

let G = null;
let byNdc = null;
let bySite = null;
let byDrug = null;
const EVENTS = {
  'helene-2024': { site: 'S059140764', name: 'Hurricane Helene at North Cove', date: '2024-09-26' },
  'rocky-mount-2023': { site: 'S093132819', name: 'Tornado at Rocky Mount', date: '2023-07-19' },
};
const NOTES = {
  SAME_PLANT: 'Both labels name the same factory. If that plant goes down, this backup goes down with it.',
  SAME_REGISTRANT: 'No shared factory, but a factory of each is registered with the FDA by the same company.',
  NO_SHARED_SOURCE: 'Both labels name at least one factory, and they share no factory and no registrant.',
  UNKNOWN: 'A label in force on that date names no factory, so the check cannot say. This is not a sign of independence.',
  NOT_FOUND: 'An NDC or event id is not in the store.',
  FOUND: "Found a product whose named factories share no site and no registrant with the product's own factories or the plants the event hit.",
  NONE_FOUND: 'No product of the same drug or of one therapeutic substitute names an independent factory on that date.',
  LABEL_NAMES_NO_FACTORY: 'No label of this product in force on that date names a factory.',
  NAMED: 'The labels in force on that date name these factories.',
};
const TODAY = new Date().toISOString().slice(0, 10);

export async function init() {
  const res = await fetch(new URL('../data/sample/graph.json', import.meta.url));
  G = await res.json();
  byNdc = new Map(G.products.map((p) => [p.ndc, p]));
  bySite = new Map();
  byDrug = new Map();
  for (const p of G.products) {
    for (const s of p.sites) {
      if (!bySite.has(s)) bySite.set(s, []);
      bySite.get(s).push(p);
    }
    if (!byDrug.has(p.drug_id)) byDrug.set(p.drug_id, []);
    byDrug.get(p.drug_id).push(p);
  }
  return { relate_version: 'sample (no engine)', nodes: G.products.length + Object.keys(G.sites).length, note: G._note };
}

const duns = (s) => G.sites[s].duns;
const sname = (s) => G.sites[s].name;
const norm = (s) => String(s ?? '').trim();
const pnode = (p) => ({ key: p.ndc, label: 'Product', name: p.name });
const snode = (s) => ({ key: s, label: 'Site', name: sname(s) });
const rnode = (s) => ({ key: `R${duns(s)}`, label: 'Registrant', name: sname(s) });
const madeAt = (p) => ({ type: 'MADE_AT', from: null, to: null, setid: p.setid, version: null });
const plain = (type) => ({ type, from: null, to: null, setid: null, version: null });

function verdictOf(sitesA, sitesB) {
  if (!sitesA.length || !sitesB.length) return 'UNKNOWN';
  if (sitesB.some((s) => sitesA.includes(s))) return 'SAME_PLANT';
  const regA = new Set(sitesA.map(sname));
  if (sitesB.some((s) => regA.has(sname(s)))) return 'SAME_REGISTRANT';
  return 'NO_SHARED_SOURCE';
}

function pairRows(a, b, pair, onDate) {
  const base = { pair, current_input: a?.ndc ?? null, candidate_input: b?.ndc ?? null, current_ndc: a?.ndc ?? null, current_labeler: a?.labeler ?? null, candidate_ndc: b?.ndc ?? null, candidate_labeler: b?.labeler ?? null, on_date: onDate };
  if (!a || !b) return [{ ...base, verdict: 'NOT_FOUND', fact: 'NOT_FOUND', side: a ? 'candidate' : 'current', nodes: [], rels: [] }];
  const verdict = verdictOf(a.sites, b.sites);
  if (verdict === 'SAME_PLANT') {
    return b.sites.filter((s) => a.sites.includes(s)).map((s) => ({ ...base, verdict, fact: 'SHARED_SITE', side: 'both', nodes: [pnode(a), snode(s), pnode(b)], rels: [madeAt(a), madeAt(b)] }));
  }
  if (verdict === 'SAME_REGISTRANT') {
    const sa = a.sites.find((s) => b.sites.some((t) => sname(t) === sname(s)));
    const sb = b.sites.find((t) => sname(t) === sname(sa));
    return [{ ...base, verdict, fact: 'SHARED_REGISTRANT', side: 'both', nodes: [pnode(a), snode(sa), rnode(sa), snode(sb), pnode(b)], rels: [madeAt(a), plain('REGISTERED_BY'), plain('REGISTERED_BY'), madeAt(b)] }];
  }
  const own = (p, side) => (p.sites.length
    ? p.sites.map((s) => ({ ...base, verdict, fact: 'OWN_FACTORY', side, nodes: [pnode(p), snode(s), rnode(s)], rels: [madeAt(p), plain('REGISTERED_BY')] }))
    : [{ ...base, verdict, fact: 'NO_FACTORY_ON_LABEL', side, nodes: [], rels: [] }]);
  return [...own(b, 'candidate'), ...own(a, 'current')];
}

function nearest(p, avoidSites, onDate, avoidEvent, limit = 20) {
  const avoid = new Set([...p.sites, ...avoidSites]);
  const avoidReg = new Set([...avoid].map(sname));
  const ok = (c) => c.ndc !== p.ndc && c.sites.length && c.sites.every((s) => !avoid.has(s) && !avoidReg.has(sname(s)));
  let found = (byDrug.get(p.drug_id) ?? []).filter(ok).map((c) => ({ c, hops: 3, same: true }));
  if (!found.length) {
    for (const [a, b] of G.subs) if (a === p.drug_id) found = found.concat((byDrug.get(b) ?? []).filter(ok).map((c) => ({ c, hops: 4, same: false, sub: b })));
  }
  found.sort((x, y) => x.hops - y.hops || x.c.labeler.localeCompare(y.c.labeler) || x.c.ndc.localeCompare(y.c.ndc));
  const dnode = (id) => ({ key: id, label: 'Drug', name: G.drugs[id]?.name ?? id });
  return found.slice(0, limit).map(({ c, hops, same, sub }) => {
    const s = c.sites[0];
    const nodes = same ? [pnode(p), dnode(p.drug_id), pnode(c), snode(s)] : [pnode(p), dnode(p.drug_id), dnode(sub), pnode(c), snode(s)];
    const rels = same ? [plain('IS'), plain('IS'), madeAt(c)] : [plain('IS'), plain('SUBSTITUTE'), plain('IS'), madeAt(c)];
    return {
      ndc: p.ndc, on_date: onDate, avoid_event: avoidEvent ?? null, avoid_sites: [...avoid].sort(), avoid_registrants: [...avoid].map((x) => `R${duns(x)}`).sort(),
      verdict: 'FOUND', candidate_ndc: c.ndc, candidate_name: c.name, candidate_labeler: c.labeler, site_duns: duns(s), site_name: sname(s), registrant: sname(s), hops, same_drug: same, nodes, rels,
    };
  });
}

function cantLose(down = [], limit = 50, onDate = TODAY) {
  const rows = [];
  for (const [drug, ps] of byDrug) {
    const named = ps.filter((p) => p.sites.length);
    if (!named.length) continue;
    const plants = new Set(named.flatMap((p) => p.sites));
    if (plants.size !== 1) continue;
    const [s] = plants;
    rows.push({
      drug_id: drug, drug: G.drugs[drug]?.name ?? drug, site_duns: duns(s), site_name: sname(s), registrant: sname(s),
      labelers: new Set(named.map((p) => p.labeler)).size, products: named.length, products_no_factory: ps.length - named.length,
      substitutes: G.subs.filter(([a]) => a === drug).length, plant_drugs: null, down: down.includes(s), on_date: onDate,
    });
  }
  rows.sort((a, b) => b.labelers - a.labelers || b.products - a.products || a.drug.localeCompare(b.drug));
  return rows.slice(0, limit);
}

function eventSites(id, extra) {
  if (id === 'whatif' && extra) return extra;
  return EVENTS[id] ? [EVENTS[id].site] : null;
}

const tools = {
  find_product({ text, limit = 10 }) {
    const q = norm(text).toLowerCase();
    const rows = G.products.filter((p) => p.ndc.includes(q) || p.name.toLowerCase().includes(q) || p.labeler.toLowerCase().includes(q))
      .slice(0, limit).map((p) => ({ ndc: p.ndc, name: p.name, labeler: p.labeler, drug_id: p.drug_id }));
    return { args: { text: norm(text).toUpperCase(), limit }, rows };
  },
  who_makes({ ndc, on_date = TODAY }) {
    const p = byNdc.get(norm(ndc));
    if (!p) return { args: { ndc, on_date }, rows: [], status: 'NOT_FOUND', note: NOTES.NOT_FOUND };
    const status = p.sites.length ? 'NAMED' : 'LABEL_NAMES_NO_FACTORY';
    const rows = p.sites.length
      ? p.sites.map((s) => ({ ndc: p.ndc, labeler: p.labeler, site_duns: duns(s), site_name: sname(s), registrant: sname(s), registrant_duns: duns(s), from: null, to: null, setid: p.setid, version: null, on_date, status }))
      : [{ ndc: p.ndc, labeler: p.labeler, site_duns: null, site_name: null, registrant: null, registrant_duns: null, from: null, to: null, setid: p.setid, version: null, on_date, status }];
    return { args: { ndc: p.ndc, on_date }, rows, status, note: NOTES[status] };
  },
  check_backup({ current_ndc, candidate_ndc, on_date = TODAY }) {
    const rows = pairRows(byNdc.get(norm(current_ndc)), byNdc.get(norm(candidate_ndc)), 0, on_date);
    return { args: { current_ndc: norm(current_ndc), candidate_ndc: norm(candidate_ndc), on_date }, rows, verdict: rows[0].verdict, note: NOTES[rows[0].verdict] };
  },
  check_backup_list({ pairs, on_date = TODAY }) {
    const rows = []; const verdicts = {};
    pairs.forEach(([a, b], i) => {
      const r = pairRows(byNdc.get(norm(a)), byNdc.get(norm(b)), i, on_date);
      verdicts[i] = r[0].verdict;
      rows.push(...r);
    });
    return { args: { pairs: pairs.map(([a, b]) => ({ current: a, candidate: b })), on_date }, rows, verdicts };
  },
  check_against_event({ ndc, event, on_date }, extra) {
    const p = byNdc.get(norm(ndc));
    const sites = eventSites(event, extra);
    const ev = EVENTS[event] ?? { name: 'What-if outage', date: TODAY };
    const date = on_date ?? ev.date;
    if (!p || !sites) return { args: { ndc, event, on_date: on_date ?? null }, rows: [], verdict: 'NOT_FOUND', note: NOTES.NOT_FOUND };
    const verdict = verdictOf(sites, p.sites);
    const base = { ndc: p.ndc, labeler: p.labeler, event, event_name: ev.name, on_date: date, verdict };
    let rows;
    if (verdict === 'SAME_PLANT') {
      rows = p.sites.filter((s) => sites.includes(s)).map((s) => ({ ...base, fact: 'SHARED_SITE', side: 'both', nodes: [pnode(p), snode(s), { key: event, label: 'Event', name: ev.name }], rels: [madeAt(p), { type: 'HIT', from: ev.date, to: null, setid: null, version: null }] }));
    } else if (verdict === 'UNKNOWN') {
      rows = [{ ...base, fact: 'NO_FACTORY_ON_LABEL', side: 'candidate', nodes: [], rels: [] }];
    } else {
      rows = p.sites.map((s) => ({ ...base, fact: 'OWN_FACTORY', side: 'candidate', nodes: [pnode(p), snode(s), rnode(s)], rels: [madeAt(p), plain('REGISTERED_BY')] }));
    }
    return { args: { ndc: p.ndc, event, on_date: on_date ?? null }, rows, verdict, note: NOTES[verdict] };
  },
  plant_exposure({ plant, on_date = TODAY }) {
    const q = norm(plant).toLowerCase();
    const id = Object.keys(G.sites).find((s) => G.sites[s].duns === q || G.sites[s].name.toLowerCase() === q)
      ?? Object.keys(G.sites).find((s) => G.sites[s].name.toLowerCase().includes(q));
    if (!id) return { args: { plant: norm(plant).toUpperCase(), on_date }, rows: [], note: NOTES.NOT_FOUND };
    const rows = (bySite.get(id) ?? []).map((p) => ({ site_duns: duns(id), site_name: sname(id), registrant: sname(id), ndc: p.ndc, product: p.name, labeler: p.labeler, drug_id: p.drug_id, from: null, to: null, setid: p.setid, version: null, on_date }));
    rows.sort((x, y) => x.labeler.localeCompare(y.labeler) || x.ndc.localeCompare(y.ndc));
    return { args: { plant: norm(plant).toUpperCase(), on_date }, rows };
  },
  label_history({ ndc }) {
    const p = byNdc.get(norm(ndc));
    if (!p) return { args: { ndc }, rows: [], note: NOTES.NOT_FOUND };
    return { args: { ndc: p.ndc }, rows: p.sites.map((s) => ({ ndc: p.ndc, setid: p.setid, version: null, from: null, to: null, role: 'factory', site_duns: duns(s), site_name: sname(s), ops: ['manufacture'] })), note: 'The sample slice has no label versions or dates.' };
  },
  nearest_independent_source({ ndc, on_date, avoid_event, limit = 20 }, extra) {
    const p = byNdc.get(norm(ndc));
    const args = { ndc: norm(ndc), on_date: on_date ?? null, avoid_event: avoid_event ?? null, limit };
    if (!p) return { args, rows: [], verdict: 'NOT_FOUND', note: NOTES.NOT_FOUND };
    if (!p.sites.length) return { args, rows: [], verdict: 'UNKNOWN', note: NOTES.LABEL_NAMES_NO_FACTORY };
    const rows = nearest(p, avoid_event ? eventSites(avoid_event, extra) ?? [] : [], on_date ?? EVENTS[avoid_event]?.date ?? TODAY, avoid_event, limit);
    const verdict = rows.length ? 'FOUND' : 'NONE_FOUND';
    return { args, rows, verdict, note: NOTES[verdict] };
  },
  plants_you_cant_lose({ on_date = TODAY, limit = 50, avoid_event } = {}, extra) {
    const down = avoid_event ? eventSites(avoid_event, extra) ?? [] : [];
    return { args: { on_date, limit, avoid_event: avoid_event ?? null }, rows: cantLose(down, limit, on_date) };
  },
  outage_impact({ event, on_date }, extra) {
    const sites = eventSites(event, extra);
    if (!sites) return { args: { event, on_date: on_date ?? null }, rows: [], note: NOTES.NOT_FOUND };
    const date = on_date ?? EVENTS[event]?.date ?? TODAY;
    const hit = [...new Set(sites.flatMap((s) => bySite.get(s) ?? []))];
    const rows = hit.map((p) => {
      const n = nearest(p, sites, date, event, 1)[0];
      return { event, on_date: date, ndc: p.ndc, product: p.name, labeler: p.labeler, drug_id: p.drug_id, verdict: n ? 'FOUND' : 'NONE_FOUND', candidate_ndc: n?.candidate_ndc ?? null, candidate_labeler: n?.candidate_labeler ?? null, candidate_site_duns: n?.site_duns ?? null, candidate_site_name: n?.site_name ?? null, hops: n?.hops ?? null };
    });
    rows.sort((a, b) => (a.verdict === b.verdict ? a.ndc.localeCompare(b.ndc) : a.verdict === 'NONE_FOUND' ? -1 : 1));
    return { args: { event, on_date: on_date ?? null }, rows };
  },
};

export async function runTool(name, args = {}, extra = null) {
  const fn = tools[name];
  if (!fn) throw new Error(`unknown tool ${name}`);
  const out = fn(args, extra);
  const rows = out.rows ?? [];
  return {
    tool: name,
    ...out,
    template_id: `${name}@sample`,
    rows,
    rows_sha256: await rowsHash(rows),
    cypher: '// Sample engine: no Cypher ran. The live page shows the template from rxtwin/templates.json.',
  };
}

// Same contract as the live module: "whatif" is the id of the event created
// inside the transaction. After the rollback the same probes run again.
export async function whatIf({ duns: d, probes }) {
  const site = `S${d}`;
  const during = [];
  for (const p of probes) during.push(await runTool(p.tool, p.args, [site]));
  const after = [];
  for (const p of probes) after.push(await runTool(p.tool, p.args));
  return { during, after, rolled_back: true };
}
