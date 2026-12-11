// Small building blocks shared by every section of the page.

import { pathFigure, toChains } from './path-diagram.js';
import { liveHashOf } from './engine.js';

export function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else if (k.startsWith('on') && typeof v === 'function') e.addEventListener(k.slice(2), v);
    else if (k === 'dataset') Object.assign(e.dataset, v);
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) e.append(k instanceof Node ? k : String(k));
  return e;
}

export const VERDICTS = {
  SAME_PLANT: { label: 'Same plant', cls: 'v-same-plant', says: 'Both labels name the same plant. If that plant goes down, so does the backup.' },
  SAME_REGISTRANT: { label: 'Same registrant', cls: 'v-same-registrant', says: 'The plants differ, but one company registers a plant of each with the FDA.' },
  NO_SHARED_SOURCE: { label: 'No shared source', cls: 'v-no-shared', says: 'Both labels name a plant, and the two share no plant and no registrant.' },
  UNKNOWN: { label: 'Unknown', cls: 'v-unknown', says: 'A label in force on that date names no plant, so the check cannot say. That is not a sign of independence.' },
  FOUND: { label: 'Found', cls: 'v-no-shared', says: 'A product of the same drug, or of one substitute, whose label names a plant that shares nothing with this one.' },
  NONE_FOUND: { label: 'None found', cls: 'v-same-plant', says: 'No product of the same drug or of one substitute names an independent plant on that date.' },
  NOT_FOUND: { label: 'Not found', cls: 'v-not-found', says: 'That NDC or event is not in the graph.' },
};

// Each verdict has its own glyph, so the stamp reads without colour.
const GLYPHS = {
  SAME_PLANT: '<circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="8" cy="8" r="2.6" fill="currentColor"/>',
  SAME_REGISTRANT: '<path d="M4.4 7V3.2h7.2V7" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="4.4" cy="10.4" r="3" fill="currentColor"/><circle cx="11.6" cy="10.4" r="3" fill="currentColor"/>',
  NO_SHARED_SOURCE: '<circle cx="3.9" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12.1" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.6"/>',
  FOUND: '<circle cx="3.9" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12.1" cy="8" r="3" fill="currentColor"/>',
  NONE_FOUND: '<circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3.8 12.2 12.2 3.8" stroke="currentColor" stroke-width="1.8"/>',
  NOT_FOUND: '<rect x="2.5" y="2.5" width="11" height="11" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2.2 1.8"/>',
  UNKNOWN: '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2.4 2"/><path d="M6.2 6.4a1.9 1.9 0 1 1 2.6 1.8c-.6.3-.8.6-.8 1.3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="11.4" r=".95" fill="currentColor"/>',
};

export function verdictChip(v, { big = false } = {}) {
  const info = VERDICTS[v] ?? { label: v, cls: '' };
  const stamp = h('span', { class: `verdict ${info.cls}${big ? ' verdict-big' : ''}` });
  const glyph = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  glyph.setAttribute('viewBox', '0 0 16 16');
  glyph.setAttribute('class', 'verdict-glyph');
  glyph.setAttribute('aria-hidden', 'true');
  glyph.innerHTML = GLYPHS[v] ?? '';
  stamp.append(glyph, h('span', { class: 'verdict-code' }, v), h('span', { class: 'sr-only' }, `: ${info.label}`));
  return stamp;
}

const COLUMN_TITLES = {
  shared: 'Shared plant or registrant', label: 'Label (set id, version)',
  agent: 'Agent', correct: 'Correct', accuracy: 'Accuracy', interval: '95% interval', confidently_wrong: 'Confidently wrong', abstained: 'Abstained correctly', calls: 'Tool calls per question',
  comparison: 'Comparison', difference: 'Difference', words: 'Pre-registered words', split: 'Graph right and sandbox wrong, then the reverse', mcnemar: 'McNemar', pattern: 'Pattern', questions: 'Questions', expected: 'What we expected before the run',
  ndc: 'NDC', name: 'Product', product: 'Product', labeler: 'Labeler', drug_id: 'Drug key', drug: 'Drug',
  site_duns: 'Plant DUNS', site_name: 'Plant', registrant: 'Registrant', from: 'Label from', to: 'Label to',
  version: 'Label version', side: 'Side', setid: 'Set id', hops: 'Hops', labelers: 'Labelers', products: 'Products',
  current_ndc: 'Current NDC', candidate_ndc: 'Backup NDC', verdict: 'Verdict', shared_site: 'Shared plant',
  shared_duns: 'Shared DUNS', note: 'Note', down: 'Down in this what-if', pair: 'Pair', fact: 'Why',
  current_labeler: 'Current labeler', candidate_labeler: 'Backup labeler', candidate_name: 'Backup product',
  candidate_site_name: 'Backup plant', candidate_site_duns: 'Backup DUNS', registrant_duns: 'Registrant DUNS',
  on_date: 'Labels on', status: 'Status', role: 'Role', ops: 'Operations', event: 'Event', event_name: 'Event',
  same_drug: 'Same drug', substitutes: 'Substitutes', products_no_factory: 'Products naming no plant', plant_drugs: 'Drugs at this plant',
};
const MONO = new Set(['ndc', 'site_duns', 'drug_id', 'setid', 'label', 'current_ndc', 'candidate_ndc', 'shared_duns', 'from', 'to', 'registrant_duns', 'candidate_site_duns', 'on_date']);
const HIDDEN = new Set(['nodes', 'rels', 'avoid_sites', 'avoid_registrants', 'current_input', 'candidate_input']);

export function rowsTable(rows, { caption, columns, limit = 50 } = {}) {
  if (!rows?.length) return h('p', { class: 'muted' }, 'No rows.');
  const cols = columns ?? Object.keys(rows[0]).filter((c) => !c.startsWith('_') && !HIDDEN.has(c));
  const shown = rows.slice(0, limit);
  const table = h('table', { class: 'rows' },
    caption ? h('caption', {}, caption) : null,
    h('thead', {}, h('tr', {}, cols.map((c) => h('th', { scope: 'col' }, COLUMN_TITLES[c] ?? c)))),
    h('tbody', {}, shown.map((r) => h('tr', {}, cols.map((c) => {
      const v = r[c];
      if (c === 'verdict' && v) return h('td', {}, verdictChip(v));
      const text = v === null || v === undefined ? '' : Array.isArray(v) ? v.join(', ') : typeof v === 'boolean' ? (v ? 'yes' : 'no') : v === '9999-12-31' ? 'now' : String(v);
      return h('td', { class: MONO.has(c) ? 'mono' : null }, text);
    })))));
  const wrapEl = h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': caption ?? 'Rows' }, table);
  if (rows.length > limit) wrapEl.append(h('p', { class: 'muted small' }, `Showing ${limit} of ${rows.length} rows.`));
  return wrapEl;
}

export function shortHash(x) {
  return x ? `${x.slice(0, 10)}...` : '';
}

// state: checking | match | mismatch | live | sample | error
export function hashBadge(state, { recorded, live, ms } = {}) {
  const span = h('span', { class: `hash hash-${state}`, role: 'status' });
  const time = ms !== undefined ? ` in ${ms < 10 ? ms.toFixed(1) : Math.round(ms)} ms` : '';
  const text = {
    checking: 'Re-running in your browser...',
    match: `Re-ran live in your browser${time}: hash matches`,
    mismatch: `Re-ran live in your browser${time}: hash does not match the recording`,
    live: `Ran live in your browser${time}`,
    sample: 'Sample engine: no live check',
    error: 'The live run failed',
  }[state];
  span.append(h('span', { class: 'hash-mark', 'aria-hidden': 'true' }), h('span', { class: 'hash-text' }, text));
  if (state === 'match' || state === 'live') span.append(h('code', { class: 'hash-code', title: live }, shortHash(live)));
  if (state === 'mismatch') span.append(h('code', { class: 'hash-code' }, `recorded ${shortHash(recorded)}, live ${shortHash(live)}`));
  return span;
}

export function hashStateFor(result, recordedHash) {
  if (result?._page?.mode === 'sample') return 'sample';
  const live = liveHashOf(result);
  if (!recordedHash) return 'live';
  return live === recordedHash ? 'match' : 'mismatch';
}

// ---- Source check: refetch the openFDA hop of a product, live, from the tab.

const norm = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]/g, '');

export async function checkAtSource(ndc, expected) {
  const url = `https://api.fda.gov/drug/ndc.json?search=product_ndc:%22${encodeURIComponent(ndc)}%22&limit=1`;
  const res = await fetch(url);
  if (res.status === 404) return { ok: false, url, message: `openFDA has no product ${ndc} today.` };
  if (!res.ok) throw new Error(`openFDA answered ${res.status}`);
  const data = await res.json();
  const r = data.results?.[0];
  const labeler = r?.labeler_name;
  const setids = r?.openfda?.spl_set_id ?? [];
  const labelerOk = expected.labeler ? norm(labeler) === norm(expected.labeler) : null;
  const setidOk = expected.setid ? setids.includes(expected.setid) : null;
  return { ok: labelerOk !== false && setidOk !== false, url, labeler, setids, labelerOk, setidOk, updated: data.meta?.last_updated };
}

export function sourceCheckControl(row) {
  if (!row?.ndc) return null;
  const out = h('p', { class: 'source-out', 'aria-live': 'polite' });
  const btn = h('button', { type: 'button', class: 'btn-quiet' }, 'Check at the source');
  btn.addEventListener('click', async () => {
    btn.disabled = true;
    out.textContent = `Asking openFDA about ${row.ndc}...`;
    try {
      const r = await checkAtSource(row.ndc, { labeler: row.labeler, setid: row.setid });
      out.replaceChildren(
        h('span', { class: r.ok ? 'ok' : 'bad' }, r.ok ? 'Matches openFDA. ' : 'Differs from openFDA. '),
        r.labeler ? `Labeler on openFDA: ${r.labeler}${r.labelerOk === false ? ` (store says ${row.labeler})` : ''}. ` : (r.message ?? ''),
        r.setidOk === true ? `Set id ${row.setid.slice(0, 8)}... is listed. ` : r.setidOk === false ? `Set id ${row.setid} is not listed. ` : '',
        r.updated ? `openFDA data updated ${r.updated}. ` : '',
        h('a', { href: r.url, target: '_blank', rel: 'noopener' }, 'The request'),
      );
    } catch (err) {
      out.textContent = `Could not reach openFDA: ${err.message}. The store answer above is unchanged.`;
    } finally {
      btn.disabled = false;
    }
  });
  const links = h('span', { class: 'source-links' }, btn);
  if (row.setid) {
    links.append(h('a', { href: `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=${row.setid}`, target: '_blank', rel: 'noopener' }, 'Label on DailyMed'));
  }
  return h('div', { class: 'source-check' }, links, out);
}

// ---- One tool result, as a card: arguments, verdict, path, rows, hash, Cypher.

const PATH_TOOLS = new Set(['check_backup', 'check_backup_list', 'check_against_event', 'who_makes', 'nearest_independent_source']);

const EVENT_SAYS = {
  SAME_PLANT: 'The label names the plant the event hit.',
  SAME_REGISTRANT: 'The label names a plant registered by the same company as the plant the event hit.',
  NO_SHARED_SOURCE: 'The label names a plant that shares nothing with the plant the event hit.',
};

export function argsLine(name, args) {
  const parts = Object.entries(args ?? {}).filter(([, v]) => v !== null && v !== undefined && v !== '')
    .map(([k, v]) => h('span', { class: 'arg' }, h('span', { class: 'arg-k' }, k), '=', h('span', { class: 'arg-v' }, typeof v === 'string' ? `"${v}"` : JSON.stringify(v))));
  return h('code', { class: 'call' }, h('span', { class: 'call-name' }, name), '(', ...parts.flatMap((p, i) => (i ? [', ', p] : [p])), ')');
}

export function resultBody(result, { showPath = true, details = true } = {}) {
  const body = h('div', { class: 'result-body' });
  // The words come from the tool itself (templates.json notes) where it gives them.
  const isEvent = result.tool === 'check_against_event';
  if (result.verdict) {
    const says = (isEvent && EVENT_SAYS[result.verdict]) || result.note || VERDICTS[result.verdict]?.says || '';
    const cls = ['UNKNOWN'].includes(result.verdict) ? 'verdict-line is-unknown' : 'verdict-line';
    const chip = verdictChip(result.verdict);
    chip.dataset.qa = 'verdict'; // qa's judge-minute hook (tests/e2e/HOOKS.md)
    chip.dataset.verdict = result.verdict;
    body.append(h('div', { class: cls }, chip, h('span', {}, says)));
  } else if (result.status === 'LABEL_NAMES_NO_FACTORY') {
    body.append(h('p', { class: 'unknown-note' }, result.note ?? 'No label of this product names a plant.'));
  } else if (result.note) {
    body.append(h('p', { class: 'note' }, result.note));
  }
  if (result.verdicts) {
    const counts = {};
    for (const v of Object.values(result.verdicts)) counts[v] = (counts[v] ?? 0) + 1;
    body.append(h('div', { class: 'tally' }, ...Object.keys(VERDICTS).filter((v) => counts[v]).map((v) => h('span', {}, h('b', {}, String(counts[v])), verdictChip(v)))));
  }
  if (showPath && PATH_TOOLS.has(result.tool) && result.rows?.length) {
    const graph = toChains(result);
    if (graph.chains.length) body.append(pathFigure(graph, { label: `Path returned by ${result.tool}` }));
  }
  if (!details) return body;
  body.append(h('details', { class: 'rows-details' },
    h('summary', {}, `${result.rows?.length ?? 0} row${result.rows?.length === 1 ? '' : 's'} returned`),
    rowsTable(result.rows, { caption: `Rows from ${result.tool}` })));
  if (result.cypher) {
    body.append(h('details', { class: 'cypher-details' },
      h('summary', {}, `Cypher: ${result.template_id ?? result.tool}`),
      h('pre', { class: 'cypher' }, h('code', {}, result.cypher))));
  }
  return body;
}
