// The scoreboard (from web/data/results.json, written by the eval session)
// and the criteria table for judges.

import { h } from './ui.js';
import { optionalJson, site, siteHref } from './data.js';

async function getJson(url) {
  try {
    const res = await fetch(url, { cache: 'no-cache' });
    return res.ok ? res.json() : null;
  } catch {
    return null;
  }
}

// results.json shape, agreed with ml: {title?, summary?, preregistered?, table: {columns: [], rows: [[]]}, notes?: []}
export async function mountResults(root) {
  const r = await optionalJson('data/results.json');
  if (!r?.table) {
    root.replaceChildren(h('p', { class: 'placeholder' }, 'The scoreboard appears here when the frozen run finishes. It will show what the run shows, ties and losses included.'));
    return null;
  }
  root.replaceChildren(
    r.summary ? h('p', { class: 'lead-fact' }, r.summary) : '',
    h('div', { class: 'table-wrap scoreboard', tabindex: '0', role: 'region', 'aria-label': 'Scoreboard' },
      h('table', { class: 'rows' },
        h('caption', {}, r.title ?? 'Three agents on the frozen question set'),
        h('thead', {}, h('tr', {}, r.table.columns.map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, r.table.rows.map((row) => h('tr', {}, row.map((v, i) => (i === 0 ? h('th', { scope: 'row' }, String(v)) : h('td', {}, String(v))))))))),
    r.preregistered ? h('p', { class: 'small muted' }, `Questions and answer key frozen ${r.preregistered}.`) : '',
    ...(r.notes ?? []).map((n) => h('p', { class: 'note' }, n)));
  return r;
}

// numbers: {hero, tape, pair, results, history}, each a promise of text or a node, built by
// main.js from checks that ran in this tab. Without them (/judges/) a row points to the story page.
export async function mountJudges(root, { compact = false, numbers = {} } = {}) {
  const data = await getJson(site('data/judges.json'));
  if (!data) return;
  const numberCell = (from) => {
    const td = h('td', { class: 'num-cell' });
    const p = numbers[from];
    if (!p) {
      td.append('Runs live on ', h('a', { href: siteHref('index.html#case') }, 'the story page'), '.');
      return td;
    }
    td.textContent = 'Checking in your browser...';
    Promise.resolve(p).then((v) => td.replaceChildren(v ?? 'Not available in this build.'))
      .catch((err) => { td.textContent = `The check failed: ${err.message}`; });
    return td;
  };
  const rows = data.criteria.map((c) => h('tr', {},
    h('th', { scope: 'row' }, c.name, h('span', { class: 'weight' }, `${c.weight} points`)),
    compact ? null : h('td', {}, c.what),
    numberCell(c.number_from),
    h('td', {}, h('a', { href: siteHref(c.click.href) }, c.click.label)),
    h('td', {}, h('code', {}, c.command))));
  root.replaceChildren(h('table', { class: 'criteria' },
    h('thead', {}, h('tr', {}, h('th', { scope: 'col' }, 'Criterion'), compact ? null : h('th', { scope: 'col' }, 'What answers it'),
      h('th', { scope: 'col' }, 'The number'), h('th', { scope: 'col' }, 'Click'), h('th', { scope: 'col' }, 'Rerun it'))),
    h('tbody', {}, rows)));
}
