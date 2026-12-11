// "Run a check" on the story page: three real cases as large buttons, each a live call in this tab,
// with the verdict, the path, the hash and "How this was answered". The same presets open in the
// app's explorer with /app/?preset=<id>#check.

import { runTool, liveHashOf } from './engine.js';
import { h, verdictChip, hashBadge, hashStateFor, rowsTable, VERDICTS } from './ui.js';
import { pathFigure, toChains } from './path-diagram.js';
import { howAnswered } from './answer.js';
import { siteHref } from './data.js';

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
    sub: 'Every product whose label named Hospira\'s Rocky Mount plant (DUNS 093132819) on July 19, 2023.',
    tool: 'plant_exposure',
    args: { plant: '093132819', on_date: '2023-07-19' },
  },
];

const EVENT_SAYS = {
  SAME_PLANT: 'The label names the plant the event hit. Buy it as a backup and it goes down with that plant.',
  SAME_REGISTRANT: 'The label names a different plant, but the same company registers it and the plant the event hit.',
  NO_SHARED_SOURCE: 'The label names a plant that shares neither site nor registrant with the plant the event hit.',
  UNKNOWN: 'No label of this product in force on that date names a plant, so the check cannot say. That is not a sign of independence.',
};

// Hooks for qa's judge-minute test (tests/e2e/HOOKS.md). They never change how anything looks.
export function qaVerdict(v, opts) {
  const chip = verdictChip(v, opts);
  chip.dataset.qa = 'verdict';
  chip.dataset.verdict = v;
  return chip;
}
export function qaHash(result, recordedHash = null) {
  const badge = hashBadge(hashStateFor(result, recordedHash), { recorded: recordedHash, live: liveHashOf(result), ms: result._page?.ms });
  badge.dataset.qa = 'rows-sha256';
  badge.dataset.hash = result.rows_sha256 ?? '';
  return badge;
}
export function qaCall(result) {
  return h('span', { hidden: true, 'data-qa': 'tool-call', 'data-tool': result.tool, 'data-args': JSON.stringify(result.args ?? {}) });
}

function exposure(result) {
  const byLab = new Map();
  for (const r of result.rows) byLab.set(r.labeler, (byLab.get(r.labeler) ?? 0) + 1);
  const tally = [...byLab.entries()].sort((a, b) => b[1] - a[1]);
  const site = result.rows[0];
  const when = result.args?.on_date ? `in force on ${result.args.on_date}` : 'in force today';
  return h('div', { class: 'preset-exposure' },
    h('p', { class: 'lead-fact' }, result.rows.length
      ? `${result.rows.length} label${result.rows.length === 1 ? '' : 's'} ${when} name ${site.site_name} (DUNS ${site.site_duns}) as the plant, from ${tally.length} labeler${tally.length === 1 ? '' : 's'}.`
      : `No label ${when} names that plant.`),
    tally.length ? h('ul', { class: 'labeler-tally' }, ...tally.map(([lab, n]) => h('li', {}, h('b', {}, String(n)), ` ${lab}`))) : '');
}

export function resultCard(result, { title, preset } = {}) {
  const v = result.verdict;
  const parts = [
    h('header', { class: 'preset-result-head' },
      title ? h('h3', { class: 'preset-result-title' }, title) : '',
      qaHash(result), qaCall(result)),
  ];
  if (v) {
    const says = (result.tool === 'check_against_event' && EVENT_SAYS[v]) || result.note || VERDICTS[v]?.says || '';
    parts.push(h('div', { class: `verdict-line${v === 'UNKNOWN' ? ' is-unknown' : ''}` }, qaVerdict(v, { big: true }), h('p', { class: 'preset-says' }, says)));
  }
  if (result.tool === 'plant_exposure') parts.push(exposure(result));
  if (['check_backup', 'check_against_event'].includes(result.tool) && result.rows?.length) {
    const g = toChains(result);
    if (g.chains.length) parts.push(pathFigure(g, { label: `Path returned by ${result.tool}` }));
  } else if (result.tool !== 'plant_exposure' && result.rows?.length) {
    parts.push(rowsTable(result.rows, { caption: `Rows from ${result.tool}`, limit: 12 }));
  }
  parts.push(howAnswered(result));
  if (preset) {
    parts.push(h('p', { class: 'preset-next' },
      h('a', { href: siteHref(`app/?preset=${encodeURIComponent(preset)}#check`) }, 'Open this answer in the graph explorer'),
      ', where you can expand any node and move the date.'));
  }
  return h('article', { class: 'preset-result', 'data-qa': 'result', 'aria-label': title ? `Result: ${title}` : `Result of ${result.tool}` }, ...parts);
}

// root: where the buttons go. out: where the answer goes. ready: the engine's connect() promise.
export function mountPresets(root, out, { ready } = {}) {
  if (!root || !out) return;
  let seq = 0;
  const run = async (p, btn) => {
    const mine = ++seq;
    for (const b of root.querySelectorAll('.preset')) b.setAttribute('aria-pressed', String(b === btn));
    out.replaceChildren(h('p', { class: 'muted working' }, `Running ${p.tool} in your browser...`));
    try {
      await ready;
      const r = await runTool(p.tool, p.args);
      if (mine === seq) out.replaceChildren(resultCard(r, { title: p.title, preset: p.id }));
    } catch (err) {
      if (mine === seq) out.replaceChildren(h('p', { class: 'unknown-note' }, `The check did not run: ${err.message}`));
    }
  };
  root.replaceChildren(...PRESETS.map((p) => {
    const b = h('button', { type: 'button', class: 'preset', 'data-qa': 'preset', 'data-preset': p.id, 'aria-pressed': 'false' },
      h('span', { class: 'preset-title' }, p.title),
      h('span', { class: 'preset-sub' }, p.sub),
      h('code', { class: 'preset-call' }, p.tool));
    b.addEventListener('click', () => run(p, b));
    return b;
  }));
}
