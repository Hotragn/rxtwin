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
const pts = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${(Math.round(Math.abs(x) * 1000 + 1e-9) / 10).toFixed(1)}`; // half away from zero, as docs/results*.md round
const short = (name) => String(name ?? '').split(' (')[0];
const armName = (r, id) => short(r.arms?.find((a) => a.id === id)?.name ?? id);

// One row per arm: the share correct as a dot, its 95% interval as a line, on a full 0 to 100% axis.
function armsChart(arms, uid = '') {
  const W = 640, rowH = 46, top = 10, left = 210, right = 24, H = top + arms.length * rowH + 34;
  const x = (v) => left + v * (W - left - right);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ci-chart', role: 'img', 'aria-labelledby': `${uid}arms-chart-title` },
    s('title', { id: `${uid}arms-chart-title` }, `Share of questions answered correctly, with 95% intervals: ${arms.map((a) => `${a.name} ${pct(a.correct / a.n)} (${pct(a.wilson_lo)} to ${pct(a.wilson_hi)})`).join('; ')}.`));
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
      s('text', { x: left - 14, y: y - 3, class: 'ci-label', 'text-anchor': 'end' }, `${a.id}, ${short(a.name).split(' with ')[0]}`),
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
function diffChart(comps, r, uid = '') {
  const span = Math.max(0.1, ...comps.flatMap((c) => [Math.abs(c.lo), Math.abs(c.hi)])) ;
  const lim = Math.ceil(span * 10) / 10; // to the next 10 points
  const W = 640, rowH = 50, top = 10, left = 210, right = 24, H = top + comps.length * rowH + 34;
  const x = (v) => left + ((v + lim) / (2 * lim)) * (W - left - right);
  const g = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'ci-chart', role: 'img', 'aria-labelledby': `${uid}diff-chart-title` },
    s('title', { id: `${uid}diff-chart-title` }, `Difference from ${comps[0].b === 'C' ? 'the sandbox' : armName(r, comps[0].b)} in percentage points, with 95% intervals: ${comps.map((c) => `${c.label} ${pts(c.diff)} (${pts(c.lo)} to ${pts(c.hi)}), ${c.words ?? 'no pre-registered words'}`).join('; ')}.`));
  const ticks = [-lim, -lim / 2, 0, lim / 2, lim];
  for (const t of ticks) {
    g.append(s('line', { x1: x(t), x2: x(t), y1: top - 4, y2: H - 28, class: t === 0 ? 'ci-zero' : 'ci-grid' }),
      s('text', { x: x(t), y: H - 10, class: 'ci-tick', 'text-anchor': 'middle' }, t === 0 ? '0' : pts(t)));
  }
  comps.forEach((c, i) => {
    const y = top + i * rowH + rowH / 2;
    g.append(s('g', { class: 'ci-row', tabindex: '0' },
      s('title', {}, `${c.label}: ${pts(c.diff)} points, 95% interval ${pts(c.lo)} to ${pts(c.hi)}. ${c.words ? `Pre-registered words: ${c.words}.` : ''}`),
      s('rect', { x: 0, y: y - rowH / 2, width: W, height: rowH, class: 'ci-hit' }),
      s('text', { x: left - 14, y: y - 3, class: 'ci-label', 'text-anchor': 'end' }, `${c.a} minus ${c.b}`),
      s('text', { x: left - 14, y: y + 13, class: 'ci-sub', 'text-anchor': 'end' }, c.words ?? ''),
      s('line', { x1: x(c.lo), x2: x(c.hi), y1: y, y2: y, class: 'ci-line' }),
      s('line', { x1: x(c.lo), x2: x(c.lo), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('line', { x1: x(c.hi), x2: x(c.hi), y1: y - 6, y2: y + 6, class: 'ci-cap' }),
      s('circle', { cx: x(c.diff), cy: y, r: 5, class: 'ci-dot' })));
  });
  g.append(s('text', { x: x(-lim), y: top + comps.length * rowH + 8, class: 'ci-sub' }, `worse than ${armName(r, comps[0].b)}`),
    s('text', { x: x(lim), y: top + comps.length * rowH + 8, class: 'ci-sub', 'text-anchor': 'end' }, `better than ${armName(r, comps[0].b)}`));
  return g;
}

let tag = ''; // the part's name before each table caption when v1 and v2 share the page, so every table region has its own name
let level = 'h3'; // h4 when the page shows v1 and v2 under their own h3
// Columns with no value in any row are left out (a retest has no abstentions or Holm p to show).
const filled = (rows, columns) => columns.filter((c) => rows.some((row) => row[c] !== '' && row[c] !== undefined && row[c] !== null));
const table = (rows, opts) => rowsTable(rows, { ...opts, columns: filled(rows, opts.columns) });
const block = (title, ...kids) => h('section', { class: 'res-block' }, h(level, { class: 'res-h' }, title), ...kids);

function patternBlock(arms, pats) {
  if (!pats.length) return '';
  const ids = arms.length ? arms.map((a) => a.id) : ['C', 'D', 'E'];
  return block('By question pattern',
    h('p', { class: 'res-rule' }, 'Each row is one pattern from the pre-registration, with what I expected before the run next to what happened.'),
    table(pats.map((p) => Object.fromEntries([
      ['pattern', p.name ? `${String(p.id).split('_')[0]}, ${p.name}` : p.id],
      ['questions', p.n],
      ...ids.map((id) => [id, Number.isFinite(p[id]) ? `${p[id]} of ${p.n}` : '']),
      ['expected', p.expected ?? ''],
    ])), { caption: `${tag}Correct answers by pattern`, columns: ['pattern', 'questions', ...ids, 'expected'], limit: 40 }));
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
function wordsLine(all) {
  const comps = all.filter((c) => c.words);
  if (!comps.length) return '';
  return h('ul', { class: 'res-words' }, ...comps.map((c) => h('li', {},
    h('span', { class: 'res-words-what' }, `${c.label ?? `${c.a} minus ${c.b}`}: `),
    h('span', { class: 'res-stamp', 'data-words': c.words }, c.words))));
}

const runLine = (run) => h('p', { class: 'res-run' },
  [run.model && `Model ${run.model}`, run.n_questions && `${run.n_questions} ${run.questions_label ?? 'test questions'}`, run.k && `each run ${run.k === 1 ? 'once' : `${run.k} times`}`, run.run_id && `run ${run.run_id}`]
    .filter(Boolean).join(' · '));

const cleanArms = (r) => (r.arms ?? []).filter((a) => Number.isFinite(a.correct) && Number.isFinite(a.n));
const cleanComps = (r) => (r.comparisons ?? []).filter((c) => [c.diff, c.lo, c.hi].every(Number.isFinite));

// One scored run, in the order the page reads: the words, the headline, the run, the charts and tables,
// the patterns, the misses, the notes and the files. v1 and each v2 part go through here.
function renderResult(r, { uid = '', name = '' } = {}) {
  tag = name ? `${name}: ` : '';
  const out = [];
  const comps = cleanComps(r);
  const arms = cleanArms(r);
  const pats = r.patterns ?? [];
  out.push(wordsLine(comps));
  const headline = r.headline ?? r.summary;
  if (headline) out.push(h('p', { class: 'res-headline' }, headline));
  if (r.run) out.push(runLine(r.run));

  if (arms.length) {
    const withCi = arms.every((a) => Number.isFinite(a.wilson_lo) && Number.isFinite(a.wilson_hi));
    out.push(block('Accuracy by agent',
      withCi ? h('figure', { class: 'res-fig' }, armsChart(arms, uid), h('figcaption', {}, 'Dots: share answered correctly. Lines: 95% Wilson intervals. The axis runs from 0 to 100%.')) : '',
      table(arms.map((a) => ({
        agent: `${a.id}, ${a.name}`,
        correct: `${a.correct} of ${a.n}`,
        accuracy: pct(a.correct / a.n),
        interval: withCi ? `${pct(a.wilson_lo)} to ${pct(a.wilson_hi)}` : 'not given',
        confidently_wrong: a.confidently_wrong ?? '',
        abstained: a.abstain_n ? `${a.abstain_correct} of ${a.abstain_n}` : '',
        calls: Number.isFinite(a.tool_calls_mean) ? a.tool_calls_mean.toFixed(1) : '',
      })), { caption: `${tag}Accuracy by agent`, columns: ['agent', 'correct', 'accuracy', 'interval', 'confidently_wrong', 'abstained', 'calls'] })));
  } else if (r.table) {
    out.push(block('Accuracy by agent', h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Scoreboard' },
      h('table', { class: 'rows' },
        h('caption', {}, r.title ?? 'Three agents on the frozen question set'),
        h('thead', {}, h('tr', {}, r.table.columns.map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, r.table.rows.map((row) => h('tr', {}, row.map((v, i) => (i === 0 ? h('th', { scope: 'row' }, String(v)) : h('td', {}, String(v)))))))))));
  }

  if (comps.length) {
    const base = comps[0].b;
    const sandbox = base === 'C';
    out.push(block(sandbox ? 'Against the sandbox, as pre-registered' : `Against ${armName(r, base)}`,
      r.decision_rule ? h('p', { class: 'res-rule' }, r.decision_rule) : '',
      h('figure', { class: 'res-fig' }, diffChart(comps, r, uid), h('figcaption', {}, `Dots: difference in percentage points. Lines: 95% ${r.interval_method ?? 'paired bootstrap intervals clustered by drug'}. The vertical line is no difference.`)),
      table(comps.map((c) => ({
        comparison: c.label ?? `${c.a} minus ${c.b}`,
        difference: `${pts(c.diff)} points`,
        interval: `${pts(c.lo)} to ${pts(c.hi)}`,
        words: c.words ?? '',
        split: Number.isFinite(c.graph_right_sandbox_wrong) ? `${c.graph_right_sandbox_wrong} and ${c.sandbox_right_graph_wrong}` : '',
        mcnemar: Number.isFinite(c.mcnemar_p_holm) ? `Holm p ${c.mcnemar_p_holm.toPrecision(2)}` : '',
      })), { caption: `${tag}${sandbox ? 'Differences from the code sandbox' : `Differences from ${armName(r, base)}`}`, columns: ['comparison', 'difference', 'interval', 'words', 'split', 'mcnemar'] })));
  }

  out.push(patternBlock(arms, pats));
  out.push(missesBlock(arms, pats));
  if (r.notes?.length) out.push(block('Notes', h('ul', { class: 'plain-list' }, ...r.notes.map((n) => h('li', {}, n)))));
  const links = r.links ?? (r.preregistered ? { preregistration: r.preregistered } : null);
  if (links) {
    const names = { preregistration: 'Pre-registration', amendments: 'Changes after the freeze', results: 'Full results', method: 'Method', tapes: 'Every recorded run', questions: 'Questions and keys', manifest: 'Hashes' };
    out.push(block('Check it yourself', h('p', { class: 'res-rule' }, 'These are files in the repository. Each run is a tape that replays with its hashes.'),
      h('dl', { class: 'how-facts' }, ...Object.entries(links).flatMap(([k, v]) => [h('dt', {}, names[k] ?? k), h('dd', {}, h('code', {}, v))]))));
  }
  return out;
}

// The v2 block: { heldout: <same shape as v1>, retest: <same shape, its own words if any> }.
// A v2 block with arms at its top level is read as the held-out result. A part that is missing is left out.
function v2Parts(r) {
  const v2 = r.v2;
  if (!v2 || typeof v2 !== 'object') return null;
  const heldout = v2.heldout ?? v2.held_out ?? (v2.arms ? v2 : null);
  const retest = v2.retest ?? null;
  const has = (x) => x && (cleanArms(x).length || x.headline || x.summary || x.patterns?.length);
  if (!has(heldout) && !has(retest)) return null;
  return { v2, heldout: has(heldout) ? heldout : null, retest: has(retest) ? retest : null };
}

// The retest is counts by pattern only: the v2 typed tools next to v1's typed tools and code sandbox on the same seen questions.
function retestBlock(rt) {
  tag = 'v2 retest: ';
  const pats = (rt.patterns ?? []).filter((p) => Number.isFinite(p.n));
  if (!pats.length) return [];
  const cols = [['E2', 'Typed tools v2'], ['E_v1', 'Typed tools, v1'], ['C_v1', 'Code sandbox, v1']].filter(([k]) => pats.some((p) => Number.isFinite(p[k])));
  const total = { pattern: 'All', questions: pats.reduce((t, p) => t + p.n, 0) };
  for (const [k, label] of cols) total[label] = `${pats.reduce((t, p) => t + (p[k] ?? 0), 0)} of ${total.questions}`;
  return [block('Correct answers by pattern',
    h('p', { class: 'res-rule' }, 'The same seen questions, the same model and the same scorer. Read it as a check that the new tools do what they were built for, not as a score.'),
    table([...pats.map((p) => Object.fromEntries([
      ['pattern', p.name ?? p.id], ['questions', p.n],
      ...cols.map(([k, label]) => [label, Number.isFinite(p[k]) ? `${p[k]} of ${p.n}` : '']),
    ])), total], { caption: `${tag}Correct answers by pattern`, columns: ['pattern', 'questions', ...cols.map(([, l]) => l)], limit: 40 }))];
}

const part = (id, title, lede, nodes) => h('section', { class: 'res-part', id, 'aria-labelledby': `${id}-h` },
  h('h3', { class: 'res-part-h', id: `${id}-h` }, title),
  lede ? h('p', { class: 'res-part-lede' }, lede) : '',
  ...nodes);

export async function mountEvalResults(root, { compact = false } = {}) {
  const r = await optionalJson('data/results.json');
  if (!r) {
    root.replaceChildren(h('p', { class: 'placeholder' }, 'The results appear here when the frozen run is scored. They will show what the run shows, ties and losses included.'));
    return null;
  }
  const v2 = v2Parts(r);

  if (compact) {
    level = 'h3'; tag = '';
    const arms = cleanArms(r), pats = r.patterns ?? [];
    const out = [wordsLine(cleanComps(r))];
    const headline = r.headline ?? r.summary;
    if (headline) out.push(h('p', { class: 'res-headline' }, headline));
    out.push(patternBlock(arms, pats), missesBlock(arms, pats));
    if (v2?.heldout) {
      out.push(block(v2.heldout.title ?? 'v2, on new questions held out from v1',
        wordsLine(cleanComps(v2.heldout)),
        h('p', { class: 'res-headline' }, v2.heldout.headline ?? v2.heldout.summary ?? v2Line(v2.heldout, r))));
    }
    out.push(h('p', { class: 'res-more' }, h('a', { href: new URL('../eval/', import.meta.url).href }, v2 ? 'The intervals, the decision rule, the v2 retest and every recorded run' : 'The intervals, the decision rule and every recorded run'), ', on the eval page.'));
    root.replaceChildren(...out);
    return r;
  }

  if (!v2) {
    level = 'h3';
    root.replaceChildren(...renderResult(r));
    return r;
  }
  level = 'h4';
  const out = [part('v1', r.title_short ?? 'v1: the frozen test, as published',
    'This is the first frozen run, unchanged. v2 below does not replace it.', renderResult(r, { uid: 'v1-', name: 'v1' }))];
  if (v2.heldout) {
    out.push(part('v2-heldout', v2.heldout.title ?? 'v2: new questions, held out from v1',
      v2.heldout.lede ?? 'New questions on drugs that are not in the v1 test set, frozen and hashed before any v2 run. The same model, budget and scorer as v1, with the new tools added to the typed agent.',
      renderResult(v2.heldout, { uid: 'v2h-', name: 'v2 held out' })));
  }
  if (v2.retest) {
    out.push(part('v2-retest', v2.retest.title ?? 'Retest on questions I had already seen',
      v2.retest.lede ?? 'The typed agent with the new tools, rerun on v1 questions I had already seen. This is a retest, not a result: the new tools were built after I saw how the agents did on these questions.',
      cleanArms(v2.retest).length ? renderResult(v2.retest, { uid: 'v2r-', name: 'v2 retest' }) : retestBlock(v2.retest)));
  }
  root.replaceChildren(...out);
  return r;
}

// One plain sentence for v2 from its own numbers: the scores, the pre-registered words, and v1's words for the same pair.
function v2Line(v, v1) {
  const arms = cleanArms(v);
  if (!arms.length) return '';
  const n = arms[0].n;
  const parts = [`I asked ${n} new held-out questions the same three ways, with new tools added to the typed agent. ${arms.map((a) => `${short(a.name)} ${a.correct}`).join(', ')}, each of ${n}.`];
  const comps = cleanComps(v).filter((c) => c.words);
  if (comps.length) {
    const before = (c) => (v1.comparisons ?? []).find((o) => o.b === c.b && String(c.a).startsWith(o.a))?.words;
    parts.push(` Under the pre-registered rule: ${comps.map((c) => `${c.label ?? `${c.a} minus ${c.b}`}, ${c.words}${before(c) && before(c).toLowerCase() !== c.words.toLowerCase() ? ` (v1: ${before(c).toLowerCase()})` : ''}`).join('; ')}.`);
  }
  if (arms.every((a) => a.confidently_wrong === 0)) parts.push(' No agent gave a confidently wrong answer.');
  return parts.join('');
}

// The story page's short version: the three scores, the pre-registered words, where the gap is,
// and the v2 line when it exists. Every number comes from results.json.
export async function mountEvalSummary(root) {
  const r = await optionalJson('data/results.json');
  if (!r) {
    root.replaceChildren(h('p', { class: 'muted' }, 'The results appear here when the frozen run is scored.'));
    return null;
  }
  const arms = cleanArms(r);
  const comps = cleanComps(r);
  const out = [];
  if (arms.length) {
    out.push(h('dl', { class: 'score-row' }, ...arms.map((a) => h('div', { class: 'score' },
      h('dt', {}, short(a.name)),
      h('dd', { class: 'score-value' }, `${a.correct}`, h('span', { class: 'score-of' }, ` of ${a.n}`)),
      Number.isFinite(a.wilson_lo) ? h('dd', { class: 'score-ci' }, `95% interval ${pct(a.wilson_lo)} to ${pct(a.wilson_hi)}`) : ''))));
  }
  out.push(wordsLine(comps));
  // Why the measures matter: a confidently wrong answer is the one a buyer cannot afford.
  const sandbox = arms.find((a) => a.id === 'C');
  const graph = arms.filter((a) => a.id !== 'C');
  if (sandbox && graph.length && [sandbox, ...graph].every((a) => Number.isFinite(a.confidently_wrong))) {
    const g = graph.map((a) => a.confidently_wrong);
    out.push(h('p', { class: 'res-why' }, 'A buyer\'s agent must never call a backup independent when it is not. ',
      g.every((n) => n === g[0]) ? `Both graph agents gave ${g[0]} such answers; ` : `The graph agents gave ${g.join(' and ')} such answers; `,
      `the code sandbox gave ${sandbox.confidently_wrong}.`));
  }
  // Where the gap is: the pattern with the widest distance between the best and the worst agent.
  const pats = (r.patterns ?? []).filter((p) => arms.every((a) => Number.isFinite(p[a.id])));
  if (arms.length > 1 && pats.length) {
    const spread = (p) => Math.max(...arms.map((a) => p[a.id])) - Math.min(...arms.map((a) => p[a.id]));
    const p = [...pats].sort((x, y) => spread(y) - spread(x))[0];
    if (spread(p) > 0) {
      out.push(h('p', { class: 'res-gap' }, `The widest gap is on ${String(p.name ?? p.id).replace(/^./, (c) => c.toLowerCase())}: `,
        arms.map((a) => `${short(a.name)} ${p[a.id]} of ${p.n}`).join(', '), '.'));
    }
  }
  const v2 = v2Parts(r);
  if (v2?.heldout) {
    out.push(h('p', { class: 'res-v2' }, h('strong', {}, 'v2. '), v2.heldout.headline ?? v2.heldout.summary ?? v2Line(v2.heldout, r)));
  }
  out.push(h('p', { class: 'screen-more' }, h('a', { href: new URL('../eval/', import.meta.url).href }, 'Every interval, the decision rule and the recorded runs'), '.'));
  root.replaceChildren(...out);
  return r;
}
