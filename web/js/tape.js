// Plays a recorded agent run. The model's words come from the recording.
// Every tool call is run again, live, in this tab, and its rows are hashed and
// compared with the hash saved in the recording.

import { runTool, liveHashOf } from './engine.js';
import { h, argsLine, resultBody, hashBadge, hashStateFor, sourceCheckControl } from './ui.js';

const reduceMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const fmtDate = (iso) => {
  if (!iso) return 'date not recorded';
  const d = new Date(iso);
  return Number.isNaN(d.valueOf()) ? iso : d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' });
};

function paragraphs(text) {
  return String(text ?? '').split(/\n{2,}/).filter(Boolean).map((p) => h('p', {}, p));
}

export async function loadTape(url) {
  const res = await fetch(new URL(url, new URL('../', import.meta.url)), { cache: 'no-cache' });
  if (!res.ok) return null;
  return res.json();
}

// Runs every recorded tool call live and returns per-step outcomes.
// Used by the hero summary and by the player.
export async function verifyTape(tape, onStep) {
  const out = [];
  for (const [i, step] of (tape.steps ?? []).entries()) {
    if (step.type !== 'tool_call') continue;
    let live = null; let error = null;
    try {
      live = await runTool(step.tool, step.args ?? {});
    } catch (err) {
      error = String(err.message ?? err);
    }
    const recorded = step.result?.rows_sha256 ?? null;
    const state = error ? 'error' : hashStateFor(live, recorded);
    const o = { index: i, step, live, error, recorded, state };
    out.push(o);
    onStep?.(o);
  }
  return out;
}

export function summarize(results) {
  const n = results.length;
  const match = results.filter((r) => r.state === 'match').length;
  const mismatch = results.filter((r) => r.state === 'mismatch').length;
  const sample = results.some((r) => r.state === 'sample');
  return { n, match, mismatch, sample, failed: results.filter((r) => r.state === 'error').length };
}

export function summaryText(s) {
  if (s.sample) return `Sample engine: ${s.n} tool call${s.n === 1 ? '' : 's'} not checked live.`;
  if (!s.n) return 'This recording has no tool calls.';
  if (s.match === s.n) return `${s.n} of ${s.n} recorded tool calls re-ran live in your browser. Every hash matches.`;
  return `${s.match} of ${s.n} recorded tool calls match. ${s.mismatch} do not match${s.failed ? `, ${s.failed} failed to run` : ''}. Details below.`;
}

export function mountTape(root, tape, { event, verification } = {}) {
  const meta = root.querySelector('#tape-meta');
  const controls = root.querySelector('#tape-controls');
  const list = root.querySelector('#tape-steps');
  list.replaceChildren();
  controls.replaceChildren();

  if (!tape) {
    meta.replaceChildren(h('p', { class: 'placeholder' }, 'The recorded run is not in this build yet. It will be a real agent run, recorded with the model named here, with each tool call checked live.'));
    return;
  }

  meta.replaceChildren(h('dl', { class: 'tape-meta-list' },
    h('div', {}, h('dt', {}, 'What this is'), h('dd', { class: 'recorded-flag' }, tape._sample ? 'Sample tape for layout, not a real run' : 'A recording of a real run')),
    h('div', {}, h('dt', {}, 'Model'), h('dd', {}, h('code', {}, tape.model ?? 'not recorded'), tape.provider ? ` via ${tape.provider}` : '')),
    h('div', {}, h('dt', {}, 'Recorded'), h('dd', {}, fmtDate(tape.recorded_at))),
    h('div', {}, h('dt', {}, 'Agent'), h('dd', {}, tape.arm === 'typed' ? 'Typed Relate tools' : tape.arm ?? '')),
  ));
  meta.classList.add('tape-meta');

  const summary = h('p', { class: 'tape-summary', role: 'status', 'aria-live': 'polite' }, 'Checking each tool call in your browser...');
  const playBtn = h('button', { type: 'button', class: 'btn', 'aria-pressed': 'false' }, 'Pause');
  const allBtn = h('button', { type: 'button', class: 'btn-quiet' }, 'Show every step');
  const againBtn = h('button', { type: 'button', class: 'btn-quiet' }, 'Play again');
  controls.append(playBtn, allBtn, againBtn, summary);

  // Build every step up front, hidden, so the player only reveals.
  const items = (tape.steps ?? []).map((step, i) => {
    const li = h('li', { class: `step step-${step.type === 'tool_call' ? 'tool' : step.type}`, hidden: true });
    li.append(h('span', { class: 'step-num', 'aria-hidden': 'true' }, String(i + 1)));
    if (step.type === 'user') {
      li.append(h('div', { class: 'step-text' }, h('p', { class: 'step-who' }, 'The buyer asks'), ...paragraphs(step.text)));
    } else if (step.type === 'assistant') {
      const last = i === tape.steps.length - 1;
      li.append(h('div', { class: 'step-text' }, h('p', { class: 'step-who' }, last ? 'Final answer, recorded' : 'The agent, recorded'), ...paragraphs(step.text)));
    } else if (step.type === 'tool_call') {
      const badgeSlot = h('div', { class: 'badge-slot' }, hashBadge('checking'));
      const bodySlot = h('div', { class: 'card-body' }, h('p', { class: 'muted small' }, 'Waiting for the live run...'));
      const footSlot = h('div', { class: 'card-foot' });
      li.append(h('article', { class: 'card', 'aria-label': `Tool call ${step.tool}` },
        h('header', { class: 'card-head' }, h('div', {}, h('p', { class: 'step-who' }, 'Tool call'), argsLine(step.tool, step.args)), badgeSlot),
        bodySlot, footSlot));
      li._slots = { badgeSlot, bodySlot, footSlot };
    }
    list.append(li);
    return li;
  });

  const fill = (o) => {
    const li = items[o.index];
    if (!li?._slots) return;
    const { badgeSlot, bodySlot, footSlot } = li._slots;
    if (o.error) {
      badgeSlot.replaceChildren(hashBadge('error'));
      bodySlot.replaceChildren(h('p', { class: 'unknown-note' }, `The live run failed: ${o.error}`));
      return;
    }
    badgeSlot.replaceChildren(hashBadge(o.state, { recorded: o.recorded, live: liveHashOf(o.live), ms: o.live._page?.ms }));
    bodySlot.replaceChildren(resultBody(o.live, { event }));
    if (o.state === 'mismatch' && o.step.result) {
      bodySlot.append(h('details', { class: 'rows-details' }, h('summary', {}, 'The rows as recorded'), resultBody(o.step.result, { event, showPath: false })));
    }
    const recRows = o.step.result?.rows?.length;
    const firstRow = (o.live.rows ?? []).find((r) => r.ndc && r.setid) ?? (o.live.rows ?? []).find((r) => r.ndc);
    footSlot.replaceChildren(
      sourceCheckControl(firstRow) ?? h('span', {}),
      h('span', { class: 'small muted' }, `${o.live.rows?.length ?? 0} rows live${recRows !== undefined ? `, ${recRows} recorded` : ''}`),
    );
  };

  const done = (verification ?? verifyTape(tape)).then((results) => {
    results.forEach(fill);
    summary.textContent = summaryText(summarize(results));
    return results;
  });

  // Player
  let i = 0; let timer = null; let playing = false;
  const show = (li) => { li.hidden = false; if (!reduceMotion()) li.classList.add('appear'); };
  const tick = () => {
    if (i >= items.length) { stop(); return; }
    show(items[i]);
    const step = tape.steps[i];
    i += 1;
    const wait = step.type === 'tool_call' ? 1600 : step.type === 'user' ? 1300 : 1900;
    timer = setTimeout(tick, wait);
  };
  const play = () => { if (playing) return; playing = true; playBtn.textContent = 'Pause'; playBtn.setAttribute('aria-pressed', 'false'); tick(); };
  const stop = () => {
    playing = false; clearTimeout(timer);
    playBtn.textContent = i >= items.length ? 'Done' : 'Play';
    playBtn.disabled = i >= items.length;
    playBtn.setAttribute('aria-pressed', 'true');
  };
  const showAll = () => { stop(); items.forEach((li) => { li.hidden = false; }); i = items.length; stop(); };
  playBtn.addEventListener('click', () => (playing ? stop() : play()));
  allBtn.addEventListener('click', showAll);
  againBtn.addEventListener('click', () => {
    stop(); items.forEach((li) => { li.hidden = true; li.classList.remove('appear'); });
    i = 0; playBtn.disabled = false; play();
  });

  if (reduceMotion()) {
    showAll();
  } else {
    // Start when the run scrolls into view, so the reader sees it play.
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); play(); }
    }, { threshold: 0.15 });
    io.observe(root);
    playBtn.textContent = 'Play';
    playBtn.setAttribute('aria-pressed', 'true');
  }
  return done;
}
