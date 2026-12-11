// Panel 1: check a backup. Three real cases as presets, and your own pair with autocomplete.

import { h, verdictChip, hashBadge, hashStateFor, rowsTable, VERDICTS } from '../ui.js';
import { runTool, liveHashOf } from '../engine.js';
import { pathFigure, toChains } from '../path-diagram.js';
import { productCombo } from './combo.js';
import { howAnswered } from './answered.js';
import { cypher } from './cypher-door.js';
import { app } from './state.js';
import { tidy, sameProduct, badDate, dateNote, explain, notFoundNote } from './inputs.js';

export const PRESETS = [
  {
    id: 'fenwal-helene',
    title: 'Fenwal ACD-A and Hurricane Helene',
    sub: 'North Cove is flooded. Is Fenwal\'s ACD-A, NDC 0942-0641, a safe backup? Labels in force on September 26, 2024.',
    tool: 'check_against_event',
    args: { ndc: '0942-0641', event: 'helene-2024', on_date: '2024-09-26' },
  },
  {
    id: 'arteriocyte-terumo',
    title: 'Terumo BCT and Arteriocyte ACD-A',
    sub: 'Two different labelers. Does Arteriocyte\'s 43203-852 back up Terumo\'s 14537-820? Labels in force today.',
    tool: 'check_backup',
    args: { current_ndc: '14537-820', candidate_ndc: '43203-852' },
  },
  {
    id: 'rocky-mount',
    title: 'Pfizer Rocky Mount on the tornado date',
    sub: 'Every product whose label named Hospira\'s Rocky Mount plant (DUNS 093132819) as making it on July 19, 2023.',
    tool: 'plant_exposure',
    args: { plant: '093132819', on_date: '2023-07-19' },
  },
];

export const EVENT_SAYS = {
  SAME_PLANT: 'The label names the plant the event hit. Buy it as a backup and it goes down with that plant.',
  SAME_REGISTRANT: 'The label names a different plant, but the same company registers it and the plant the event hit.',
  NO_SHARED_SOURCE: 'The label names a plant that shares neither plant nor registrant with the plant the event hit.',
  UNKNOWN: 'No label of this product in force on that date names a plant, so the check cannot say. That is not a sign of independence.',
};

// The hooks qa's judge-minute test reads (tests/e2e/HOOKS.md). They never change how anything looks.
export function qaVerdict(v, opts) {
  const chip = verdictChip(v, opts);
  chip.dataset.qa = 'verdict';
  chip.dataset.verdict = v;
  return chip;
}
export function qaHash(result) {
  const badge = hashBadge(hashStateFor(result, null), { live: liveHashOf(result), ms: result._page?.ms });
  badge.dataset.qa = 'rows-sha256';
  badge.dataset.hash = result.rows_sha256 ?? '';
  return badge;
}
export function qaCall(result) {
  return h('span', { hidden: true, 'data-qa': 'tool-call', 'data-tool': result.tool, 'data-args': JSON.stringify(result.args ?? {}) });
}

function verdictBlock(result) {
  const v = result.verdict;
  const says = (result.tool === 'check_against_event' && EVENT_SAYS[v]) || result.note || VERDICTS[v]?.says || '';
  return h('div', { class: `ws-verdict${v === 'UNKNOWN' ? ' is-unknown' : ''}` },
    qaVerdict(v, { big: true }),
    h('p', { class: 'ws-says' }, says));
}

function exposureBlock(result) {
  const byLab = new Map();
  for (const r of result.rows) byLab.set(r.labeler, (byLab.get(r.labeler) ?? 0) + 1);
  const tally = [...byLab.entries()].sort((a, b) => b[1] - a[1]);
  const site = result.rows[0];
  return h('div', { class: 'ws-exposure' },
    h('p', { class: 'lead-fact' }, result.rows.length
      ? `${result.rows.length} label${result.rows.length === 1 ? '' : 's'} in force on ${result.args.on_date} name ${site.site_name} (DUNS ${site.site_duns}) as making the product, from ${tally.length} labeler${tally.length === 1 ? '' : 's'}.`
      : `No label in force on ${result.args.on_date} names that plant as making the product.`),
    tally.length ? h('ul', { class: 'labeler-tally' }, ...tally.map(([lab, n]) => h('li', {}, h('b', {}, String(n)), ` ${lab}`))) : '',
    rowsTable(result.rows, { caption: 'Products whose label names the plant', columns: ['ndc', 'product', 'labeler', 'drug_id', 'from', 'to', 'version'], limit: 40 }));
}

export function renderResult(out, result, { title, notes = [] } = {}) {
  const head = h('div', { class: 'ws-result-head' },
    title ? h('h3', { class: 'ws-result-title' }, title) : '',
    qaHash(result), qaCall(result));
  const parts = [head];
  if (result.verdict) parts.push(verdictBlock(result));
  if (result.verdict === 'NOT_FOUND') parts.push(h('p', { class: 'input-note', 'data-qa': 'input-note' }, notFoundNote(result)));
  for (const n of notes) if (n) parts.push(h('p', { class: 'input-note', 'data-qa': 'input-note' }, n));
  if (result.tool === 'plant_exposure') parts.push(exposureBlock(result));
  if (result.tool === 'nearest_independent_source') parts.push(nearestBlock(result));
  if (['check_backup', 'check_against_event'].includes(result.tool) && result.rows?.length) {
    const g = toChains(result);
    if (g.chains.length) parts.push(pathFigure(g, { label: `Path returned by ${result.tool}` }));
  }
  parts.push(howAnswered(result));
  out.replaceChildren(h('article', { class: 'ws-result', 'data-qa': 'result' }, ...parts));
}

function nearestBlock(result) {
  const rows = result.rows.filter((r) => r.candidate_ndc);
  return h('div', {},
    h('p', { class: 'lead-fact' }, rows.length
      ? `The nearest independent source: ${rows[0].candidate_name} from ${rows[0].candidate_labeler} (NDC ${rows[0].candidate_ndc}), made at ${rows[0].site_name} (DUNS ${rows[0].site_duns}), ${rows[0].hops} hop${rows[0].hops === 1 ? '' : 's'} away${rows[0].same_drug ? ', the same drug' : ', a substitute'}.`
      : 'No product of the same drug, or of one substitute, names a plant that shares nothing with this one on that date.'),
    rows.length ? rowsTable(rows, { caption: 'Independent sources, nearest first', columns: ['candidate_ndc', 'candidate_name', 'candidate_labeler', 'site_name', 'site_duns', 'hops', 'same_drug'], limit: 12 }) : '');
}

export async function runAndShow(out, tool, args, { title } = {}) {
  out.replaceChildren(h('p', { class: 'muted working' }, `Running ${tool} in your browser...`));
  try {
    const result = await runTool(tool, args);
    app.setLast(result);
    renderResult(out, result, { title, notes: [await dateNote(result.args?.on_date)] });
    app.explorer?.seed(result);
    return result;
  } catch (err) {
    out.replaceChildren(h('p', { class: 'unknown-note', 'data-qa': 'input-note' }, explain(err)));
    return null;
  }
}

export async function mountCheck({ presetsEl, formEl, outEl }) {
  const run = (p) => {
    for (const b of presetsEl.querySelectorAll('.preset')) b.setAttribute('aria-pressed', String(b.dataset.id === p.id));
    return runAndShow(outEl, p.tool, p.args, { title: p.title });
  };
  presetsEl.replaceChildren(...PRESETS.map((p) => {
    const b = h('button', { type: 'button', class: 'preset', 'data-id': p.id, 'data-qa': 'preset', 'data-preset': p.id, 'aria-pressed': 'false' },
      h('span', { class: 'preset-title' }, p.title), h('span', { class: 'preset-sub' }, p.sub),
      h('code', { class: 'preset-call' }, p.tool));
    b.addEventListener('click', () => run(p));
    return b;
  }));

  // Your own check: against a backup product, or against an event in the graph.
  const mode = h('fieldset', { class: 'seg' }, h('legend', {}, 'Check against'),
    h('label', {}, h('input', { type: 'radio', name: 'check-mode', value: 'pair', checked: true }), ' A backup product'),
    h('label', {}, h('input', { type: 'radio', name: 'check-mode', value: 'event' }), ' A plant that went down'));
  const cur = productCombo({ id: 'cur-ndc', label: 'The product you buy now', hint: 'Type a drug name, a labeler or an NDC.' });
  const cand = productCombo({ id: 'cand-ndc', label: 'The backup you would switch to (optional)', hint: 'Leave it empty to find the nearest independent source instead.' });
  cur.input.dataset.qa = 'own-input';
  const eventSel = h('select', { id: 'check-event' }, h('option', { value: 'helene-2024' }, 'Hurricane Helene, Baxter North Cove, 2024-09-26'));
  const eventField = h('div', { class: 'field', hidden: true }, h('label', { for: 'check-event' }, 'Event in the graph'), eventSel);
  const date = h('input', { type: 'date', id: 'check-date', 'aria-describedby': 'check-date-hint' });
  const dateField = h('div', { class: 'field field-date' }, h('label', { for: 'check-date' }, 'Labels in force on'), date,
    h('span', { class: 'hint', id: 'check-date-hint' }, 'Empty means today, or the event\'s own date.'));
  const go = h('button', { type: 'submit', class: 'btn', 'data-qa': 'own-run' }, 'Run the check');
  const err = h('p', { class: 'form-err', 'aria-live': 'polite' });
  const form = h('form', { class: 'check-form', id: 'check-own', novalidate: true },
    h('h3', { class: 'mini-head' }, 'Check your own'), mode,
    h('div', { class: 'check-grid' }, cur.el, cand.el, eventField, dateField), h('div', { class: 'row-actions' }, go), err);
  formEl.replaceChildren(form);

  const modeVal = () => form.querySelector('input[name="check-mode"]:checked').value;
  mode.addEventListener('change', () => {
    const ev = modeVal() === 'event';
    cand.el.hidden = ev;
    eventField.hidden = !ev;
  });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    err.textContent = '';
    for (const b of presetsEl.querySelectorAll('.preset')) b.setAttribute('aria-pressed', 'false');
    const bad = badDate(date);
    if (bad) { err.textContent = bad; date.focus(); return; }
    const on = date.value || null;
    const now = tidy(cur.value);
    const backup = tidy(cand.value);
    if (!now) { err.textContent = 'Pick the product you buy now: type a drug name, a labeler or an NDC.'; cur.input.focus(); return; }
    if (modeVal() === 'event') {
      runAndShow(outEl, 'check_against_event', { ndc: now, event: eventSel.value, on_date: on }, { title: 'Your check' });
    } else {
      if (!backup) {
        runAndShow(outEl, 'nearest_independent_source', { ndc: now, on_date: on }, { title: 'Your product: the nearest independent source' });
        return;
      }
      if (sameProduct(now, backup)) {
        err.textContent = 'That is the same product twice. Pick a different backup, or leave the backup empty to find the nearest independent source.';
        cand.input.focus();
        return;
      }
      runAndShow(outEl, 'check_backup', { current_ndc: now, candidate_ndc: backup, on_date: on }, { title: 'Your check' });
    }
  });

  // The events come from the graph itself.
  app.ready.then(async () => {
    try {
      const r = await cypher('MATCH (e:Event) RETURN e.id AS id, e.name AS name, toString(e.date) AS date ORDER BY date DESC');
      if (r.rows?.length) eventSel.replaceChildren(...r.rows.map((x) => h('option', { value: x.id }, `${x.name}, ${x.date}`)));
    } catch { /* keep the one option written above */ }
  });

  return { run, presets: PRESETS };
}
