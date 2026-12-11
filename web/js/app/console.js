// Panel 6: the Cypher console. Read-only Cypher on the same graph, behind the same gate as the
// agents' read_cypher tool: Relate's classifier must call the statement a read ('r'), it runs in
// read-only mode with a 5 second statement timeout, and at most 200 rows come back.

import { h, rowsTable } from '../ui.js';
import { cypher } from './cypher-door.js';
import { howAnswered } from './answered.js';

export const EXAMPLES = [
  {
    title: 'Shortest path between two brands',
    why: 'Arteriocyte\'s ACD-A and Terumo\'s ACD-A, joined through the plant both labels name.',
    q: "MATCH p = SHORTEST 1 (a:Product {id: '43203-852'})-[:MADE_AT|IS|LABELS]-+(b:Product {id: '14537-820'})\nRETURN [n IN nodes(p) | coalesce(n.name, n.id)] AS path, length(p) AS hops",
  },
  {
    title: 'Label versions in force on a date',
    why: 'The plants Fenwal\'s ACD-A labels name on November 26, 2025, the day the 1000 mL bag\'s version 7 took effect.',
    q: "MATCH (p:Product {id: '0942-0641'})-[m:MADE_AT]->(s:Site)\nWHERE m.from <= date('2025-11-26') AND m.to > date('2025-11-26')\nRETURN m.setid AS setid, m.version AS version, toString(m.from) AS from, toString(m.to) AS to, s.name AS plant",
  },
  {
    title: 'Plants named by the most labelers',
    why: 'Counted over today\'s labels: how many companies sell something whose label names each plant.',
    q: 'MATCH (l:Labeler)-[:LABELS]->(:Product)-[m:MADE_AT]->(s:Site)\nWHERE m.from <= date() AND m.to > date()\nWITH s, count(DISTINCT l) AS labelers\nRETURN s.name AS plant, s.duns AS duns, labelers\nORDER BY labelers DESC, duns LIMIT 10',
  },
  {
    title: 'Who sold products made at the plant Helene hit',
    why: 'Labels in force on the event date that name the plant, counted by labeler.',
    q: "MATCH (e:Event {id: 'helene-2024'})-[:HIT]->(s:Site)<-[m:MADE_AT]-(p:Product)<-[:LABELS]-(l:Labeler)\nWHERE m.from <= e.date AND m.to > e.date\nRETURN l.name AS labeler, count(DISTINCT p) AS products\nORDER BY products DESC, labeler",
  },
  {
    title: 'A product\'s label history',
    why: 'Every label version the store holds for NDC 0942-0641 and the site each one names.',
    q: "MATCH (p:Product {id: '0942-0641'})-[m:MADE_AT|OTHER_OP]->(s:Site)\nRETURN m.setid AS setid, m.version AS version, toString(m.from) AS from, toString(m.to) AS to, type(m) AS role, s.duns AS duns\nORDER BY setid, version",
  },
];

const QUERY_TYPES = { r: 'read', w: 'write', rw: 'read and write', s: 'schema' };

export function mountConsole(root) {
  const ta = h('textarea', { id: 'cy-input', class: 'cy-input', spellcheck: 'false', rows: 7, 'data-qa': 'cypher-input', 'aria-describedby': 'cy-hint' }, EXAMPLES[0].q);
  const run = h('button', { type: 'button', class: 'btn', 'data-qa': 'cypher-run' }, 'Run read-only');
  const out = h('div', { class: 'cy-out', 'data-qa': 'cypher-out', 'aria-live': 'polite' });
  const examples = h('ul', { class: 'cy-examples', 'aria-label': 'Example queries' }, ...EXAMPLES.map((ex, i) => {
    const b = h('button', { type: 'button', class: 'cy-example', 'data-qa': 'cypher-example' },
      h('span', { class: 'cy-ex-n', 'aria-hidden': 'true' }, String(i + 1)),
      h('span', {}, h('span', { class: 'cy-ex-title' }, ex.title), h('span', { class: 'cy-ex-why' }, ex.why)));
    b.addEventListener('click', () => { ta.value = ex.q; ta.focus(); });
    return h('li', {}, b);
  }));

  async function go() {
    const statement = ta.value.trim();
    out.removeAttribute('data-refused');
    out.removeAttribute('data-query-type');
    if (!statement) { out.replaceChildren(h('p', { class: 'note' }, 'Write a statement first.')); return; }
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'muted working' }, 'Asking Relate to classify the statement, then running it...'));
    try {
      const r = await cypher(statement);
      if (r.query_type) out.dataset.queryType = r.query_type;
      if (r.refused) {
        out.dataset.refused = 'true';
        out.replaceChildren(h('div', { class: 'cy-refused', role: 'alert' },
          h('p', { class: 'cy-stamp' }, 'Refused'),
          h('p', {}, r.query_type
            ? `Relate's classifier calls this statement '${r.query_type}' (${QUERY_TYPES[r.query_type] ?? 'not a read'}). Only reads ('r') run here, so it did not run and the graph is unchanged.`
            : r.reason ?? 'The statement did not pass the gate.')));
        return;
      }
      if (r.error) {
        const timedOut = /timed out/.test(r.error);
        const multi = /;\s*\S/.test(statement);
        out.replaceChildren(h('div', { class: 'input-note', 'data-qa': 'input-note', 'data-error': timedOut ? 'timeout' : 'error' },
          h('p', {}, timedOut ? r.error
            : `Relate could not run this statement.${multi ? ' It holds more than one statement, and the console runs one at a time: remove everything after the semicolon.' : ' Check the spelling against the labels and relationships listed under the box.'} Relate said:`),
          timedOut ? '' : h('pre', { class: 'cy-err' }, r.error)));
        return;
      }
      const card = h('article', { class: 'ws-result', 'data-qa': 'result' },
        h('p', { class: 'cy-ok' }, `Classified '${r.query_type}' (read). ${r.row_count} row${r.row_count === 1 ? '' : 's'}${r.truncated ? ', capped at 200' : ''}, in ${Math.round(r._page?.ms ?? 0)} ms.`),
        rowsTable(r.rows, { caption: 'Rows', limit: 200 }),
        r._page?.hashError ? h('p', { class: 'how-note' }, `The page did not hash these rows: ${r._page.hashError}`) : '',
        howAnswered(r));
      out.replaceChildren(card);
    } catch (err) {
      out.replaceChildren(h('p', { class: 'unknown-note' }, `The console did not run: ${err.message}`));
    } finally {
      run.disabled = false;
    }
  }
  run.addEventListener('click', go);
  ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); go(); } });

  root.replaceChildren(
    h('div', { class: 'cy-grid' },
      h('div', { class: 'surface tool-surface' },
        h('div', { class: 'field' }, h('label', { for: 'cy-input' }, 'Cypher'), ta,
          h('span', { class: 'hint', id: 'cy-hint' }, 'Ctrl+Enter runs it. Try a CREATE or a DELETE to see the gate refuse it. Labels: Product, Site, Registrant, Labeler, Drug, Event, Source. Relationships: LABELS, IS, MADE_AT, OTHER_OP, REGISTERED_BY, SUBSTITUTE, HIT, ABOUT.')),
        h('div', { class: 'row-actions' }, run)),
      h('div', {}, h('h3', { class: 'mini-head' }, 'Examples'), examples)),
    out);
}
