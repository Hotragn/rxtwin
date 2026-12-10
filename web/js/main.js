// Boots the judge page: the case, the engine, the recorded run, the tools.

import { connect, runTool, liveHashOf } from './engine.js';
import { drawMarks } from './marks.js';
import { h, verdictChip, hashBadge, hashStateFor, rowsTable, sourceCheckControl, VERDICTS, shortHash } from './ui.js';
import { pathFigure, toGraph } from './path-diagram.js';
import { loadTape, verifyTape, mountTape, summarize, summaryText } from './tape.js';
import { mountBench } from './bench.js';
import { mountCantLose, mountBackupList, mountOffline } from './buyer.js';
import { mountResults, mountJudges } from './results.js';

const $ = (sel) => document.querySelector(sel);
const params = new URLSearchParams(location.search);
const caseId = ['north-cove', 'rocky-mount'].includes(params.get('case')) ? params.get('case') : 'north-cove';

async function getJson(url) {
  const res = await fetch(url, { cache: 'no-cache' });
  if (!res.ok) return null;
  return res.json();
}

function renderCaseText(c) {
  $('#case-kicker').textContent = c.kicker;
  $('#case-title').textContent = c.title;
  $('#case-lede').replaceChildren(...c.lede.map((p) => h('p', {}, p)));
  $('#case-context').replaceChildren(...(c.context ?? []).map((p) => h('p', {}, p)));
  const hist = $('#case-history');
  hist.textContent = c.history ?? '';
  hist.hidden = !c.history;
  $('#case-question').textContent = c.question;
  const spec = $('#specimen');
  if (c.image) {
    spec.hidden = false;
    const img = $('#label-img');
    if (!img.src.endsWith(c.image.src)) img.src = c.image.src;
    img.alt = c.image.alt;
    $('#label-caption').textContent = c.image.caption;
    $('#label-source').href = c.image.source;
    $('#label-marks').setAttribute('viewBox', `0 0 ${c.image.width} ${c.image.height}`);
    drawMarks($('#label-marks'), c.image.marks);
  } else {
    spec.hidden = true;
    document.querySelector('.hero-grid').classList.add('no-image');
  }
  $('#case-sources').replaceChildren(...(c.sources ?? []).slice(0, 3).map((s) => h('blockquote', { class: 'quote' },
    h('p', {}, `"${s.quote}"`),
    h('cite', {}, h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.label)))));
  document.title = `RxTwin: ${c.title.replace(/\.$/, '')}`;
}

function heroSentence(c, r) {
  const site = (r.rows ?? []).find((x) => x.site_duns === c.event?.site_duns) ?? (r.rows ?? [])[0];
  if (r.args?.against_event && site) {
    if (r.verdict === 'SAME_PLANT') return `The label of ${site.labeler}'s ${site.product ?? ''} (NDC ${site.ndc}) names ${site.site_name}, DUNS ${site.site_duns}: the plant ${c.event.name.replace(/, \d{4}$/, '')} hit.`;
    return VERDICTS[r.verdict]?.says ?? '';
  }
  if (r.tool === 'plant_exposure') {
    const labelers = new Set(r.rows.map((x) => x.labeler));
    return `${r.rows.length} product labels from ${labelers.size} labeler${labelers.size === 1 ? '' : 's'} name this factory: ${[...labelers].join(', ')}.`;
  }
  return VERDICTS[r.verdict]?.says ?? '';
}

async function runHero(c) {
  const slot = $('#hero-result');
  try {
    const r = await runTool(c.hero_call.tool, c.hero_call.args);
    const kids = [];
    if (r.verdict) kids.push(h('div', { class: 'hero-stamp' }, verdictChip(r.verdict, { big: true })));
    kids.push(h('p', { class: 'hero-says' }, heroSentence(c, r)));
    if (r.note) kids.push(h('p', { class: r.verdict === 'UNKNOWN' ? 'unknown-note' : 'note' }, r.note));
    kids.push(h('p', { class: 'hero-hash' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms }), ' ',
      h('code', { class: 'call small' }, `${r.tool}(${Object.entries(r.args ?? {}).map(([k, v]) => `${k}="${v}"`).join(', ')})`)));
    slot.replaceChildren(...kids);
    const products = new Set(r.rows.map((x) => x.ndc)).size;
    if (products && products <= 8) {
      $('#hero-path').replaceChildren(
        h('p', { class: 'panel-label' }, 'The path the graph returned'),
        pathFigure(toGraph(r, { event: c.event }), { label: `Path: ${heroSentence(c, r)}` }),
        sourceCheckControl(r.rows.find((x) => x.setid) ?? r.rows[0]) ?? '');
    } else {
      $('#hero-path').replaceChildren(rowsTable(r.rows, { caption: `Rows from ${r.tool}`, columns: ['labeler', 'ndc', 'product'] }));
    }
  } catch (err) {
    slot.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed in this tab: ${err.message}`));
  }
}

function engineStrip(info, err) {
  const strip = $('#engine-strip');
  const text = $('#engine-text');
  if (err) {
    strip.dataset.mode = 'error';
    text.textContent = `The Relate engine failed to start in this tab: ${err.message}. Reload, or try Chrome or Firefox.`;
    return;
  }
  strip.dataset.mode = info.mode;
  if (info.mode === 'live') {
    text.textContent = `Relate ${info.relate_version} is running in this tab, compiled to WebAssembly. ${info.nodes ?? '?'} nodes and ${info.relationships ?? '?'} relationships, rebuilt from the export of store/rxtwin.rl${info.store_sha256 ? ` (sha256 ${shortHash(info.store_sha256)})` : ''}.`;
  } else {
    text.textContent = 'Sample data. The live Relate engine is not in this build yet, so the answers below come from a slice of an earlier store and are not checked.';
  }
  $('#build-info').textContent = info.mode === 'live'
    ? `Engine: Relate ${info.relate_version} (WebAssembly). Templates sha256 ${shortHash(info.templates_sha256)}.`
    : 'Engine: sample mode.';
}

function navHighlight() {
  const links = [...document.querySelectorAll('.masthead nav a[href^="#"]')];
  const map = new Map(links.map((a) => [a.getAttribute('href').slice(1), a]));
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      links.forEach((a) => a.removeAttribute('aria-current'));
      map.get(e.target.id)?.setAttribute('aria-current', 'true');
    }
  }, { rootMargin: '-40% 0px -55% 0px' });
  for (const id of map.keys()) { const s = document.getElementById(id); if (s) io.observe(s); }
}

async function mountArms(c) {
  const root = $('#arms');
  const data = c.arms ? await getJson(c.arms) : null;
  if (!data?.arms?.length) {
    root.replaceChildren(h('p', { class: 'placeholder' }, 'The three recorded answers go here once the eval session records them: the no-tools model, the code-sandbox agent and the typed-tools agent, each with its grade.'));
    root.classList.add('is-empty');
    return;
  }
  const NAMES = { none: ['No tools', 'The model alone, no data.'], sandbox: ['Code sandbox', 'pandas and DuckDB over the same tables.'], typed: ['Typed Relate tools', 'The tools on this page.'] };
  root.replaceChildren(...data.arms.map((a) => h('article', { class: `arm arm-${a.arm}` },
    h('h3', { class: 'arm-name' }, NAMES[a.arm]?.[0] ?? a.arm),
    h('p', { class: 'arm-had' }, NAMES[a.arm]?.[1] ?? '', a.model ? ` Model ${a.model}, recorded ${String(a.recorded_at ?? '').slice(0, 10)}.` : ''),
    h('blockquote', { class: 'arm-answer' }, a.final_answer ?? ''),
    h('div', { class: 'arm-grade' }, a.verdict ? verdictChip(a.verdict) : '', a.grade ? h('span', {}, a.grade) : ''),
    a.tool_calls !== undefined ? h('p', { class: 'small muted' }, `${a.tool_calls} tool call${a.tool_calls === 1 ? '' : 's'}`) : '')));
}

async function mountRockyMount(cases) {
  const c = cases['rocky-mount'];
  $('#rm-sub').textContent = c.lede.join(' ');
  const root = $('#rm-out');
  try {
    const r = await runTool(c.hero_call.tool, c.hero_call.args);
    const byLab = new Map();
    for (const row of r.rows) byLab.set(row.labeler, (byLab.get(row.labeler) ?? 0) + 1);
    const tally = h('ul', { class: 'labeler-tally' }, ...[...byLab].sort((a, b) => b[1] - a[1]).map(([l, n]) => h('li', {}, h('b', {}, String(n)), ` ${l}`)));
    root.replaceChildren(
      h('p', {}, `Labels that name ${r.rows[0]?.site_name ?? 'the plant'} (DUNS ${c.event.site_duns}) as their factory, by labeler:`),
      tally,
      h('p', {}, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms })),
      h('details', { class: 'rows-details' }, h('summary', {}, `All ${r.rows.length} rows`), rowsTable(r.rows, { caption: 'plant_exposure rows', columns: ['labeler', 'ndc', 'product'], limit: 200 })));
  } catch (err) {
    root.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed: ${err.message}`));
  }
}

async function boot() {
  const cases = await getJson('data/cases.json');
  const c = cases[caseId];
  renderCaseText(c);
  navHighlight();
  if (caseId === 'rocky-mount') $('#rocky-mount').hidden = true;

  let info;
  try {
    info = await connect({ onProgress: (msg) => { $('#engine-text').textContent = msg; } });
    engineStrip(info);
  } catch (err) {
    engineStrip(null, err);
    return;
  }

  await runHero(c);

  // Verify the recorded run once; the hero and the player share the result.
  const tape = c.tape ? (await loadTape(c.tape)) ?? (info.mode === 'sample' ? await loadTape(`data/sample/tape-${caseId}.json`) : null) : null;
  const verification = tape ? verifyTape(tape) : null;
  if (verification) {
    verification.then((res) => {
      const s = summarize(res);
      $('#hero-result').append(h('p', { class: 'hero-tape' }, summaryText(s), ' ', h('a', { href: '#run' }, 'See the run')));
    });
  }
  mountTape($('#tape'), tape, { event: c.event, verification });
  mountArms(c);
  mountBench($('#bench'));
  mountBackupList($('#backup-list-ui'));
  mountCantLose($('#cant-lose-out')).then((r) => {
    const plants = new Map();
    for (const row of r.rows) plants.set(row.site_duns, row.site_name);
    for (const k of Object.values(cases)) if (k?.event) plants.set(k.event.site_duns, k.event.name);
    mountOffline($('#offline-ui'), { plants: [...plants].map(([duns, name]) => ({ duns, name })) });
  });
  if (caseId !== 'rocky-mount') mountRockyMount(cases);
  mountResults($('#results-out'));
  mountJudges($('#judges-out'), { verification, compact: true });
}

boot();
