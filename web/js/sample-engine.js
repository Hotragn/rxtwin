// SAMPLE ENGINE, for building the page before the live WASM engine lands.
// It answers the typed tools from a slice of the Dec 8 kill-check store
// (web/data/sample/graph.json). That slice has no label dates and no registrants,
// so registrant is filled with the site name. Nothing here is a result.

import { rowsHash } from './canon.js';

let G = null;
let byNdc = null;
let bySite = null;
let byDrug = null;
const EVENTS = { 'helene-2024': 'S059140764', 'rocky-mount-2023': 'S093132819' };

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
  return {
    relate_version: 'sample (no engine)',
    nodes: G.products.length + Object.keys(G.sites).length,
    note: G._note,
  };
}

const site = (id) => ({ site_duns: G.sites[id].duns, site_name: G.sites[id].name, registrant: G.sites[id].name });
const normNdc = (s) => String(s ?? '').trim();

function hops(p) {
  return p.sites.map((s) => ({ ndc: p.ndc, product: p.name, labeler: p.labeler, setid: p.setid, ...site(s), from: null, to: null, version: null }));
}

function compare(a, b, extraAvoid = []) {
  if (!a.sites.length || !b.sites.length) return 'UNKNOWN';
  const sa = new Set([...a.sites, ...extraAvoid]);
  if (b.sites.some((s) => sa.has(s))) return 'SAME_PLANT';
  const ra = new Set([...a.sites, ...extraAvoid].map((s) => G.sites[s]?.name));
  if (b.sites.some((s) => ra.has(G.sites[s].name))) return 'SAME_REGISTRANT';
  return 'NO_SHARED_SOURCE';
}

const tools = {
  find_product({ text, limit = 10 }) {
    const q = String(text ?? '').trim().toLowerCase();
    const rows = G.products
      .filter((p) => p.ndc.includes(q) || p.name.toLowerCase().includes(q) || p.labeler.toLowerCase().includes(q))
      .slice(0, limit)
      .map((p) => ({ ndc: p.ndc, name: p.name, labeler: p.labeler, drug_id: p.drug_id }));
    return { args: { text: q, limit }, rows };
  },
  who_makes({ ndc }) {
    const p = byNdc.get(normNdc(ndc));
    if (!p) return { args: { ndc }, rows: [], note: 'No product with this NDC in the store.' };
    return { args: { ndc: p.ndc }, rows: hops(p), status: p.sites.length ? 'NAMED' : 'LABEL_NAMES_NO_FACTORY' };
  },
  check_backup({ current_ndc, candidate_ndc, against_event }) {
    if (against_event) {
      // Compare one product with the plant an event hit.
      const s = EVENTS[against_event];
      const b = byNdc.get(normNdc(candidate_ndc));
      if (!s || !b) return { args: { against_event, candidate_ndc }, rows: [], verdict: 'UNKNOWN', note: 'Unknown event or NDC.' };
      const fake = { ndc: null, sites: [s] };
      const verdict = compare(fake, b);
      const rows = hops(b).map((r) => ({ side: 'candidate', ...r }));
      return { args: { against_event, candidate_ndc: b.ndc }, rows, verdict, event_site_duns: G.sites[s].duns };
    }
    const a = byNdc.get(normNdc(current_ndc));
    const b = byNdc.get(normNdc(candidate_ndc));
    if (!a || !b) return { args: { current_ndc, candidate_ndc }, rows: [], verdict: 'UNKNOWN', note: 'One of these NDCs is not in the store.' };
    const verdict = compare(a, b);
    const rows = [...hops(a).map((r) => ({ side: 'current', ...r })), ...hops(b).map((r) => ({ side: 'candidate', ...r }))];
    if (!a.sites.length) rows.push({ side: 'current', ndc: a.ndc, product: a.name, labeler: a.labeler, site_duns: null, site_name: null, registrant: null });
    if (!b.sites.length) rows.push({ side: 'candidate', ndc: b.ndc, product: b.name, labeler: b.labeler, site_duns: null, site_name: null, registrant: null });
    const note = verdict === 'UNKNOWN' ? `${!a.sites.length ? a.ndc : b.ndc}: the label names no factory.` : undefined;
    return { args: { current_ndc: a.ndc, candidate_ndc: b.ndc }, rows, verdict, note };
  },
  plant_exposure({ duns_or_name }) {
    const q = String(duns_or_name ?? '').trim().toLowerCase();
    const id = Object.keys(G.sites).find((s) => G.sites[s].duns === q || G.sites[s].name.toLowerCase() === q)
      ?? Object.keys(G.sites).find((s) => G.sites[s].name.toLowerCase().includes(q));
    if (!id) return { args: { duns_or_name: q }, rows: [], note: 'No factory with this DUNS or name.' };
    const rows = (bySite.get(id) ?? []).map((p) => ({ ndc: p.ndc, product: p.name, labeler: p.labeler, ...site(id) }));
    rows.sort((x, y) => x.labeler.localeCompare(y.labeler) || x.ndc.localeCompare(y.ndc));
    return { args: { duns_or_name: G.sites[id].duns }, rows };
  },
  nearest_independent_source({ ndc, avoid_event }, extraAvoid = []) {
    const p = byNdc.get(normNdc(ndc));
    if (!p) return { args: { ndc }, rows: [], note: 'No product with this NDC in the store.' };
    if (!p.sites.length) return { args: { ndc: p.ndc }, rows: [], note: 'This label names no factory, so there is nothing to be independent of.' };
    const avoid = [...extraAvoid];
    if (avoid_event && EVENTS[avoid_event]) avoid.push(EVENTS[avoid_event]);
    const tryDrug = (drug, hop) =>
      (byDrug.get(drug) ?? [])
        .filter((c) => c.ndc !== p.ndc && c.sites.length && compare(p, c, avoid) === 'NO_SHARED_SOURCE')
        .map((c) => ({ c, hop }));
    let found = tryDrug(p.drug_id, 1);
    if (!found.length) {
      for (const [a, b] of G.subs) if (a === p.drug_id) found = found.concat(tryDrug(b, 2));
    }
    if (!found.length) {
      return { args: { ndc: p.ndc, avoid_event: avoid_event ?? null }, rows: [], note: 'None found: every product of this drug and its one-hop substitutes shares a factory or registrant, or names no factory.' };
    }
    found.sort((x, y) => x.hop - y.hop || x.c.labeler.localeCompare(y.c.labeler) || x.c.ndc.localeCompare(y.c.ndc));
    const { c, hop } = found[0];
    const rows = [...hops(p).map((r) => ({ side: 'current', ...r })), ...hops(c).map((r) => ({ side: 'candidate', ...r, hops: hop }))];
    return { args: { ndc: p.ndc, avoid_event: avoid_event ?? null }, rows, verdict: 'NO_SHARED_SOURCE' };
  },
  label_history({ ndc }) {
    const p = byNdc.get(normNdc(ndc));
    if (!p) return { args: { ndc }, rows: [] };
    return { args: { ndc: p.ndc }, rows: hops(p).map((r) => ({ ...r, version: 1 })), note: 'The sample slice has one label version per product.' };
  },
  plants_you_cant_lose({ limit = 25 } = {}, extraAvoid = []) {
    const rows = [];
    for (const [drug, ps] of byDrug) {
      const named = ps.filter((p) => p.sites.length);
      if (!named.length) continue;
      const plants = new Set(named.flatMap((p) => p.sites));
      if (plants.size !== 1) continue;
      const [s] = plants;
      rows.push({
        drug_id: drug, drug: G.drugs[drug]?.name ?? drug, site_duns: G.sites[s].duns, site_name: G.sites[s].name,
        labelers: new Set(named.map((p) => p.labeler)).size, products: named.length,
        down: extraAvoid.includes(s),
      });
    }
    rows.sort((a, b) => b.labelers - a.labelers || b.products - a.products || a.drug.localeCompare(b.drug));
    return { args: { limit }, rows: rows.slice(0, limit) };
  },
  check_backup_list({ pairs }) {
    const rows = pairs.map(([cur, cand]) => {
      const r = tools.check_backup({ current_ndc: cur, candidate_ndc: cand });
      const shared = r.verdict === 'SAME_PLANT'
        ? r.rows.find((x) => x.side === 'candidate' && r.rows.some((y) => y.side === 'current' && y.site_duns === x.site_duns))
        : null;
      return { current_ndc: cur, candidate_ndc: cand, verdict: r.verdict, shared_site: shared?.site_name ?? null, shared_duns: shared?.site_duns ?? null, note: r.note ?? null };
    });
    return { args: { pairs }, rows };
  },
};

export async function runTool(name, args = {}, extraAvoid = []) {
  const fn = tools[name];
  if (!fn) throw new Error(`unknown tool ${name}`);
  const out = fn(args, extraAvoid);
  const rows = out.rows ?? [];
  return {
    tool: name,
    template_id: `${name}.sample`,
    ...out,
    rows,
    rows_sha256: await rowsHash(rows),
    cypher: '// Sample engine: no Cypher ran. The live page shows the template from rxtwin/templates.json.',
  };
}

export async function whatIf({ duns, probes }) {
  const id = 'S' + duns;
  const during = [];
  for (const p of probes) during.push(await runTool(p.tool, p.args, [id]));
  const after = [];
  for (const p of probes) after.push(await runTool(p.tool, p.args));
  return { during, after, rolled_back: true };
}
