// /eval/: the frozen run's result, drawn from web/data/results.json (written by the eval session).
// Nothing here knows a number: every value comes from the file, and a block whose fields are missing
// is left out rather than guessed. The words are the pre-registered decision words, as the file gives them.

import { h, rowsTable } from './ui.js';
import { optionalJson } from './data.js';

const SVG = 'http://www.w3.org/2000/svg';
const s = (tag, attrs = {}, ...kids) => {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  for (const k of kids.flat()) if (k !== null && k !== undefined) e.append(k instanceof Node ? k : document.createTextNode(String(k)));
  return e;
};
const pct = (x, d = 1) => `${(x * 100).toFixed(d).replace(/\.0$/, '')}%`;
const pts = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x * 100).toFixed(1)}`;
const short = (name) => String(name ?? '').split(' (')[0];
const armName = (r, id) => short(r.arms?.find((a) => a.id === id)?.name ?? id);

// One row per arm: the share correct as a dot, its 95% interval as a line, on a full 0 to 100% axis.
function armsChart(arms) {
  const W = 640, rowH = 46, top = 10, left = 210, right = 24, H = top + arms.length * rowH + 34;
  const x = (v) => left + v * (W - left - right);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ci-chart', role: 'img', 'aria-labelledby': 'arms-chart-title' },
    s('title', { id: 'arms-chart-title' }, `Share of questions answered correctly, with 95% intervals: ${arms.map((a) => `${a.name} ${pct(a.correct / a.n)} (${pct(a.wilson_lo)} to ${pct(a.wilson_hi)})`).join('; ')}.`));
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    g.append(s('line', { x1: x(t), x2: x(t), y1: top - 4, y2: H - 28, class: 'ci-grid' }),
      s('text', { x: x(t), y: H - 10, class: 'ci-tick', 'text-anchor': 'middle' }, pct(t, 0)));
  }
  arms.forEach((a, i) => {
    const y = top + i * rowH + rowH / 2;
    const acc = a.correct / a.n;
    const mark = s('g', { class: 'ci-row', tabindex: '0' },
      s('title', {}, `${a.name}: ${a.correct} of ${a.n} correct (${pct(acc)}), 95% interval ${pct(a.wilson_lo)} to ${pct(a.wilson_hi)}`),
      s('rect', { x: 0, y: y - rowH / 2, width: W, height: rowH, class: 'ci-hit' }),
      s('text', { x: left - 14, y: y - 3, class: 'ci-label', 'text-anchor': 'end' }, `${a.id}, ${short(a.name)}`),
      s('text', { x: left - 14, y: y + 13, class: 'ci-sub', 'text-anchor': 'end' }, `${a.correct} of ${a.n}`),
      s('line', { x1: x(a.wilson_lo), x2: x(a.wilson_hi), y1: y, y2: y, class: 'ci-line' }),
      s('line', { x1: x(a.wilson_lo), x2: x(a.wilson_lo), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('line', { x1: x(a.wilson_hi), x2: x(a.wilson_hi), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('circle', { cx: x(acc), cy: y, r: 5, class: 'ci-dot' }),
      s('text', { x: x(a.wilson_hi) + 10, y: y + 4, class: 'ci-value' }, pct(acc)));
    g.append(mark);
  });
  return g;
}

// One row per comparison: the difference in points as a dot, its interval as a line, around zero.
function diffChart(comps, r) {
  const span = Math.max(0.1, ...comps.flatMap((c) => [Math.abs(c.lo), Math.abs(c.hi)])) ;
  const lim = Math.ceil(span * 10) / 10; // to the next 10 points
  const W = 640, rowH = 50, top = 10, left = 210, right = 24, H = top + comps.length * rowH + 34;
  const x = (v) => left + ((v + lim) / (2 * lim)) * (W - left - right);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ci-chart', role: 'img', 'aria-labelledby': 'diff-chart-title' },
    s('title', { id: 'diff-chart-title' }, `Difference from the sandbox in percentage points, with 95% intervals: ${comps.map((c) => `${c.label} ${pts(c.diff)} (${pts(c.lo)} to ${pts(c.hi)}), ${c.words}`).join('; ')}.`));
  const ticks = [-lim, -lim / 2, 0, lim / 2, lim];
  for (const t of ticks) {
    g.append(s('line', { x1: x(t), x2: x(t), y1: top - 4, y2: H - 28, class: t === 0 ? 'ci-zero' : 'ci-grid' }),
      s('text', { x: x(t), y: H - 10, class: 'ci-tick', 'text-anchor': 'middle' }, t === 0 ? '0' : pts(t)));
  }
  comps.forEach((c, i) => {
    const y = top + i * rowH + rowH / 2;
    g.append(s('g', { class: 'ci-row', tabindex: '0' },
      s('title', {}, `${c.label}: ${pts(c.diff)} points, 95% interval ${pts(c.lo)} to ${pts(c.hi)}. Pre-registered words: ${c.words}.`),
      s('rect', { x: 0, y: y - rowH / 2, width: W, height: rowH, class: 'ci-hit' }),
      s('text', { x: left - 14, y: y - 3, class: 'ci-label', 'text-anchor': 'end' }, `${c.a} minus ${c.b}`),
      s('text', { x: left - 14, y: y + 13, class: 'ci-sub', 'text-anchor': 'end' }, c.words),
      s('line', { x1: x(c.lo), x2: x(c.hi), y1: y, y2: y, class: 'ci-line' }),
      s('line', { x1: x(c.lo), x2: x(c.lo), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('line', { x1: x(c.hi), x2: x(c.hi), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('circle', { cx: x(c.diff), cy: y, r: 5, class: 'ci-dot' })));
  });
  g.append(s('text', { x: x(-lim), y: top + comps.length * rowH + 8, class: 'ci-sub' }, `worse than ${armName(r, comps[0].b)}`),
    s('text', { x: x(lim), y: top + comps.length * rowH + 8, class: 'ci-sub', 'text-anchor': 'end' }, `better than ${armName(r, comps[0].b)}`));
  return g;
}

const block = (title, ...kids) => h('section', { class: 'res-block' }, h('h3', { class: 'res-h' }, title), ...kids);

function patternBlock(arms, pats) {
  if (!pats.length) return '';
  const ids = arms.length ? arms.map((a) => a.id) : ['C', 'D', 'E'];
  return block('By question pattern',
    h('p', { class: 'res-rule' }, 'Each row is one pattern from the pre-registration, with what we expected before the run next to what happened.'),
    rowsTable(pats.map((p) => Object.fromEntries([
      ['pattern', p.name ? `${String(p.id).split('_')[0]}, ${p.name}` : p.id],
      ['questions', p.n],
      ...ids.map((id) => [id, Number.isFinite(p[id]) ? `${p[id]} of ${p.n}` : '']),
      ['expected', p.expected ?? ''],
    ])), { caption: 'Correct answers by pattern', columns: ['pattern', 'questions', ...ids, 'expected'], limit: 40 }));
}

// For each agent: how many it got wrong, and in which pre-registered patterns, from the pattern counts.
function missesBlock(arms, pats) {
  if (!arms.length || !pats.length) return '';
  return block('Where each agent missed',
    h('ul', { class: 'res-misses' }, ...arms.map((a) => {
      const by = pats.filter((p) => Number.isFinite(p[a.id]) && p[a.id] < p.n).map((p) => `${p.name ?? p.id} ${p.n - p[a.id]}`);
      const wrong = a.n - a.correct;
      return h('li', {}, h('strong', {}, `${a.id}, ${short(a.name)}: `),
        `${wrong} of ${a.n} wrong${by.length ? ` (${by.join(', ')})` : ''}.`,
        Number.isFinite(a.confidently_wrong) ? ` Confidently wrong: ${a.confidently_wrong}.` : '');
    })));
}

// The pre-registered words, one line per comparison: what the rule says, before any number.
function wordsLine(comps) {
  if (!comps.length) return '';
  return h('ul', { class: 'res-words' }, ...comps.map((c) => h('li', {},
    h('span', { class: 'res-words-what' }, `${c.label ?? `${c.a} minus ${c.b}`}: `),
    h('span', { class: 'res-stamp', 'data-words': c.words }, c.words))));
}

export async function mountEvalResults(root, { compact = false } = {}) {
  const r = await optionalJson('data/results.json');
  if (!r) {
    root.replaceChildren(h('p', { class: 'placeholder' }, 'The results appear here when the frozen run is scored. They will show what the run shows, ties and losses included.'));
    return null;
  }
  const out = [];
  const comps = (r.comparisons ?? []).filter((c) => [c.diff, c.lo, c.hi].every(Number.isFinite));
  const arms = (r.arms ?? []).filter((a) => Number.isFinite(a.correct) && Number.isFinite(a.n));
  const pats = r.patterns ?? [];
  out.push(wordsLine(comps));
  const headline = r.headline ?? r.summary;
  if (headline) out.push(h('p', { class: 'res-headline' }, headline));
  if (compact) {
    out.push(patternBlock(arms, pats), missesBlock(arms, pats),
      h('p', { class: 'res-more' }, h('a', { href: new URL('../eval/', import.meta.url).href }, 'The intervals, the decision rule and every recorded run'), ', on the eval page.'));
    root.replaceChildren(...out);
    return r;
  }
  if (r.run) {
    out.push(h('p', { class: 'res-run' },
      [r.run.model && `Model ${r.run.model}`, r.run.n_questions && `${r.run.n_questions} test questions`, r.run.k && `each run ${r.run.k === 1 ? 'once' : `${r.run.k} times`}`, r.run.run_id && `run ${r.run.run_id}`]
        .filter(Boolean).join(' · ')));
  }

  if (arms.length) {
    const withCi = arms.every((a) => Number.isFinite(a.wilson_lo) && Number.isFinite(a.wilson_hi));
    out.push(block('Accuracy by agent',
      withCi ? h('figure', { class: 'res-fig' }, armsChart(arms), h('figcaption', {}, 'Dots: share answered correctly. Lines: 95% Wilson intervals. The axis runs from 0 to 100%.')) : '',
      rowsTable(arms.map((a) => ({
        agent: `${a.id}, ${a.name}`,
        correct: `${a.correct} of ${a.n}`,
        accuracy: pct(a.correct / a.n),
        interval: withCi ? `${pct(a.wilson_lo)} to ${pct(a.wilson_hi)}` : 'not given',
        confidently_wrong: a.confidently_wrong ?? '',
        abstained: a.abstain_n ? `${a.abstain_correct} of ${a.abstain_n}` : '',
        calls: Number.isFinite(a.tool_calls_mean) ? a.tool_calls_mean.toFixed(1) : '',
      })), { caption: 'Accuracy by agent', columns: ['agent', 'correct', 'accuracy', 'interval', 'confidently_wrong', 'abstained', 'calls'] })));
  } else if (r.table) {
    out.push(block('Accuracy by agent', h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Scoreboard' },
      h('table', { class: 'rows' },
        h('caption', {}, r.title ?? 'Three agents on the frozen question set'),
        h('thead', {}, h('tr', {}, r.table.columns.map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, r.table.rows.map((row) => h('tr', {}, row.map((v, i) => (i === 0 ? h('th', { scope: 'row' }, String(v)) : h('td', {}, String(v)))))))))));
  }

  if (comps.length) {
    out.push(block('Against the sandbox, as pre-registered',
      r.decision_rule ? h('p', { class: 'res-rule' }, r.decision_rule) : '',
      h('figure', { class: 'res-fig' }, diffChart(comps, r), h('figcaption', {}, 'Dots: difference in percentage points. Lines: 95% paired bootstrap intervals clustered by drug. The vertical line is no difference.')),
      rowsTable(comps.map((c) => ({
        comparison: c.label ?? `${c.a} minus ${c.b}`,
        difference: `${pts(c.diff)} points`,
        interval: `${pts(c.lo)} to ${pts(c.hi)}`,
        words: c.words,
        split: Number.isFinite(c.graph_right_sandbox_wrong) ? `${c.graph_right_sandbox_wrong} and ${c.sandbox_right_graph_wrong}` : '',
        mcnemar: Number.isFinite(c.mcnemar_p_holm) ? `Holm p ${c.mcnemar_p_holm.toPrecision(2)}` : '',
      })), { caption: 'Differences from the code sandbox', columns: ['comparison', 'difference', 'interval', 'words', 'split', 'mcnemar'] })));
  }

  out.push(patternBlock(arms, pats));
  out.push(missesBlock(arms, pats));
  if (r.notes?.length) out.push(block('Notes', h('ul', { class: 'plain-list' }, ...r.notes.map((n) => h('li', {}, n)))));
  const links = r.links ?? (r.preregistered ? { preregistration: r.preregistered } : null);
  if (links) {
    const names = { preregistration: 'Pre-registration', amendments: 'Changes after the freeze', results: 'Full results', method: 'Method', tapes: 'Every recorded run' };
    out.push(block('Check it yourself', h('p', { class: 'res-rule' }, 'These are files in the repository. Each run is a tape that replays with its hashes.'),
      h('dl', { class: 'how-facts' }, ...Object.entries(links).flatMap(([k, v]) => [h('dt', {}, names[k] ?? k), h('dd', {}, h('code', {}, v))]))));
  }
  root.replaceChildren(...out);
  return r;
}
