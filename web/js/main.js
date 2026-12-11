// Boots the judge page: the case, the engine, the recorded run, the tools.

import { connect, runTool, liveHashOf } from './engine.js';
import { drawMarks } from './marks.js';
import { h, verdictChip, hashBadge, hashStateFor, rowsTable, sourceCheckControl, VERDICTS, shortHash } from './ui.js';
import { pathFigure, toChains } from './path-diagram.js';
import { loadTape, verifyTape, mountTape, summarize, summaryText } from './tape.js';
import { mountBench } from './bench.js';
import { mountCantLose, mountBackupList, mountOffline } from './buyer.js';
import { mountJudges } from './results.js';
import { mountEvalResults } from './eval-results.js';
import { has, optionalJson, site } from './data.js';
import { howAnswered } from './answer.js';
import { mountPresets, qaVerdict, qaHash, qaCall } from './presets.js';

const $ = (sel) => document.querySelector(sel);
const params = new URLSearchParams(location.search);
const caseId = ['north-cove', 'rocky-mount'].includes(params.get('case')) ? params.get('case') : 'north-cove';

async function getJson(url) {
  const res = await fetch(site(url), { cache: 'no-cache' });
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
  const images = c.images ?? (c.image ? [c.image] : []);
  if (images.length) {
    spec.hidden = false;
    showImage(images[0]);
    const tabs = $('#label-tabs');
    tabs.hidden = images.length < 2;
    tabs.replaceChildren(...images.map((im, i) => h('button', {
      type: 'button', class: 'label-tab', 'aria-pressed': String(i === 0), 'data-id': im.id,
      onclick: () => selectImage(images, im.id),
    }, h('span', { class: 'label-tab-date' }, im.tab), h('span', { class: 'label-tab-sub' }, im.tab_sub ?? ''))));
  } else {
    spec.hidden = true;
    document.querySelector('.hero-grid').classList.add('no-image');
  }
  if (c.reveal) {
    $('#case-reveal').hidden = false;
    $('#reveal-title').textContent = c.reveal.title;
    $('#reveal-text').textContent = c.reveal.text;
    $('#reveal-decrs').replaceChildren(c.reveal.decrs, ' ',
      h('a', { href: c.reveal.decrs_source.url, target: '_blank', rel: 'noopener' }, c.reveal.decrs_source.label));
  }
  if (c.changed) {
    $('#case-changed').hidden = false;
    $('#changed-title').textContent = c.changed.title;
    $('#changed-text').textContent = c.changed.text;
  }
  if (c.pair) {
    $('#case-pair').hidden = false;
    $('#pair-title').textContent = c.pair.title;
    $('#pair-text').textContent = c.pair.text;
  }
  $('#case-sources').replaceChildren(...(c.sources ?? []).slice(0, 3).map((s) => h('blockquote', { class: 'quote' },
    h('p', {}, `"${s.quote}"`),
    h('cite', {}, h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.label)))));
  document.title = `RxTwin: ${c.title.replace(/\.$/, '')}`;
}

function showImage(im) {
  const img = $('#label-img');
  if (!img.src.endsWith(im.src)) {
    img.src = site(im.src);
    img.width = im.width;
    img.height = im.height;
  }
  img.alt = im.alt;
  $('#label-caption').textContent = im.caption;
  $('#label-source').href = im.source;
  $('#label-marks').setAttribute('viewBox', `0 0 ${im.width} ${im.height}`);
  drawMarks($('#label-marks'), im.marks);
}

function selectImage(images, id) {
  const im = images.find((x) => x.id === id);
  if (!im) return;
  for (const b of document.querySelectorAll('#label-tabs .label-tab')) b.setAttribute('aria-pressed', String(b.dataset.id === id));
  showImage(im);
}

const fmtDate = (d) => (!d || d.startsWith('9999') ? 'no end date' : d);

// One NDC can cover more than one bag, each with its own label. Name the bag from the set id.
function labelName(c, setid, version) {
  const id = String(setid ?? '').slice(0, 8);
  const bag = c.bags?.[id];
  return `${bag ? `the ${bag}'s label, ` : 'label '}set id ${id || '?'} version ${version ?? '?'}`;
}
const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);

// Card A: what the label's structured data names on the day, read live with who_makes.
async function runReveal(c) {
  const slot = $('#reveal-live');
  try {
    const r = await runTool('who_makes', { ndc: c.hero_call.args.ndc, on_date: c.hero_call.args.on_date });
    const shown = c.reveal.image_setid ?? '';
    const rows = r.rows.filter((x) => x.site_duns)
      .sort((x, y) => Number(String(y.setid ?? '').startsWith(shown)) - Number(String(x.setid ?? '').startsWith(shown)));
    if (!rows.length) {
      slot.replaceChildren(h('p', { class: 'unknown-note' }, r.note ?? 'The label data names no plant on that date.'));
      return;
    }
    slot.replaceChildren(
      h('ul', { class: 'fact-list' }, ...rows.map((x) => h('li', {},
        h('span', { class: 'fact-name' }, x.site_name), ' ',
        h('span', { class: 'mono' }, `DUNS ${x.site_duns}`),
        h('span', { class: 'fact-sub' }, `${cap(labelName(c, x.setid, x.version))}, from ${x.from} to ${fmtDate(x.to)}. Registered by ${x.registrant ?? 'no registrant in the data'}.`)))),
      h('p', { class: 'small' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms }), ' ',
        h('code', { class: 'call small' }, `who_makes(ndc="${r.args?.ndc}", on_date="${r.args?.on_date}")`)),
      c.reveal.image_setid && !rows.some((x) => String(x.setid ?? '').startsWith(c.reveal.image_setid)) && c.reveal.other_label_note
        ? h('p', { class: 'unknown-note small' }, c.reveal.other_label_note) : '');
  } catch (err) {
    slot.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed in this tab: ${err.message}`));
  }
}

// Card B: every label version and the plant each names, read live with label_history.
async function runChanged(c, images) {
  const slot = $('#changed-live');
  try {
    const r = await runTool('label_history', { ndc: c.hero_call.args.ndc });
    const rows = [...r.rows].sort((x, y) => String(x.from).localeCompare(String(y.from)))
      .map((x) => {
        const id = String(x.setid ?? '').slice(0, 8);
        const bag = c.bags?.[id] ? ` (${c.bags[id].replace(/ bag$/, '')})` : '';
        return { ...x, label: `${id} v${x.version}${bag}`, to: fmtDate(x.to) };
      });
    const kids = [rowsTable(rows, { caption: `label_history(ndc="${r.args?.ndc}")`, columns: ['label', 'from', 'to', 'site_duns'] }),
      c.changed.dates_note ? h('p', { class: 'small muted' }, c.changed.dates_note) : '',
      h('p', { class: 'small' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms }))];
    const later = images.at(-1);
    if (images.length > 1) {
      kids.push(h('p', {}, h('button', { type: 'button', class: 'btn', onclick: () => {
        selectImage(images, later.id);
        $('#specimen').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
      } }, `Show the ${later.tab_sub ?? later.tab} image`)));
    }
    slot.replaceChildren(...kids);
    return r;
  } catch (err) {
    slot.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed in this tab: ${err.message}`));
    return null;
  }
}

// The Arteriocyte and Terumo pair.
async function runPair(c) {
  const slot = $('#pair-out');
  try {
    const r = await runTool(c.pair.call.tool, c.pair.call.args);
    const row = r.rows[0] ?? {};
    const site = row.nodes?.find((n) => n.label === 'Site');
    const says = r.verdict === 'SAME_PLANT' && site
      ? `${row.current_labeler}'s label (NDC ${row.current_ndc}) and ${row.candidate_labeler}'s label (NDC ${row.candidate_ndc}) both name ${site.name}, DUNS ${site.key.slice(1)}, as the plant that makes them.`
      : (r.note ?? '');
    const graph = toChains(r);
    slot.replaceChildren(
      h('div', { class: 'pair-head' }, r.verdict ? verdictChip(r.verdict) : '', h('p', { class: 'hero-says' }, says)),
      r.note ? h('p', { class: 'note' }, r.note) : '',
      graph.chains.length ? pathFigure(graph, { label: `Path: ${says}` }) : '',
      h('p', { class: 'small' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms }), ' ',
        h('code', { class: 'call small' }, `${r.tool}(${Object.entries(r.args ?? {}).map(([k, v]) => `${k}="${v}"`).join(', ')})`)));
    return r;
  } catch (err) {
    slot.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed in this tab: ${err.message}`));
    return null;
  }
}

function heroSentence(c, r) {
  // Prefer the row whose label edge is the label shown on screen, when the case names one.
  const shown = c.reveal?.image_setid;
  const rows = r.rows ?? [];
  const row = (shown && rows.find((x) => x.rels?.some((e) => String(e.setid ?? '').startsWith(shown))))
    ?? rows.find((x) => x.nodes?.length) ?? rows[0];
  if (r.tool === 'check_against_event' && row) {
    const product = row.nodes?.find((n) => n.label === 'Product');
    const site = row.nodes?.find((n) => n.label === 'Site');
    const who = `${row.labeler}'s ${product?.name ?? 'product'} (NDC ${row.ndc})`;
    const eventName = c.event.name.replace(/, \d{4}$/, '');
    const made = row.rels?.find((x) => x.type === 'MADE_AT' && x.setid);
    const which = made && c.bags ? ` In the graph, the edge comes from ${labelName(c, made.setid, made.version)}.` : '';
    if (r.verdict === 'SAME_PLANT' && site) return `The label of ${who} names ${site.name}, DUNS ${site.key.slice(1)}, as the plant that makes it. That is the plant ${eventName} hit.${which}`;
    if (r.verdict === 'UNKNOWN') return `The label of ${who} names no plant, so the graph cannot say.`;
    return `The label of ${who} names a plant that shares nothing with the plant ${eventName} hit.`;
  }
  if (r.tool === 'plant_exposure') {
    const labelers = new Set(r.rows.map((x) => x.labeler));
    const list = [...labelers].join(', ').replace(/\.$/, '');
    const d = r.args?.on_date;
    const when = !d ? 'On today\'s labels, '
      : d === c.event?.date ? `On the labels in force on the day of the event, ${d}, `
        : `On the labels in force on ${d}, `;
    return `${when}${r.rows.length} product labels from ${labelers.size} labeler${labelers.size === 1 ? '' : 's'} name this plant: ${list}.`;
  }
  return r.note ?? VERDICTS[r.verdict]?.says ?? '';
}

function callText(r) {
  return `${r.tool}(${Object.entries(r.args ?? {}).filter(([, v]) => v !== null && v !== undefined).map(([k, v]) => `${k}="${v}"`).join(', ')})`;
}

// Draws the opening answer. The recorded answer (from the Python command line) shows at once; the
// live one replaces it when Relate has loaded in the tab, and says whether the hashes match.
function renderHero(c, r, { recorded = null } = {}) {
  const slot = $('#hero-result');
  const isRecorded = r._page?.mode === 'recorded';
  const kids = [];
  if (r.verdict) kids.push(h('div', { class: 'hero-stamp' }, qaVerdict(r.verdict, { big: true })));
  kids.push(h('p', { class: 'hero-says' }, heroSentence(c, r)));
  if (r.note) kids.push(h('p', { class: r.verdict === 'UNKNOWN' ? 'unknown-note' : 'note' }, r.note));
  kids.push(qaCall(r));
  if (isRecorded) {
    kids.push(h('p', { class: 'hero-hash hero-recorded', 'data-state': 'recorded' },
      h('span', { class: 'rec-mark', 'aria-hidden': 'true' }),
      h('span', { 'data-qa': 'rows-sha256', 'data-hash': r.rows_sha256 ?? '' }, 'Recorded answer, rows_sha256 ',
        h('code', { class: 'rec-code', title: r.rows_sha256 }, shortHash(r.rows_sha256))),
      h('span', { class: 'rec-wait' }, '. Relate is loading in this tab to run the same check live.')));
  } else {
    kids.push(h('p', { class: 'hero-hash', 'data-state': 'live' },
      qaHash(r, recorded?.rows_sha256 ?? null), ' ',
      h('code', { class: 'call small' }, callText(r))));
  }
  kids.push(howAnswered(r));
  slot.replaceChildren(...kids);
  const graph = toChains(r);
  if (graph.chains.length) {
    $('#hero-path').replaceChildren(
      h('p', { class: 'panel-label' }, isRecorded ? 'The path, as recorded' : 'The path the graph returned'),
      pathFigure(graph, { label: `Path: ${heroSentence(c, r)}` }),
      isRecorded ? '' : (sourceCheckControl(r.rows.find((x) => x.setid) ?? r.rows[0]) ?? ''));
  } else {
    $('#hero-path').replaceChildren(rowsTable(r.rows, { caption: `Rows from ${r.tool}`, columns: ['labeler', 'ndc', 'product'].filter((k) => k in (r.rows[0] ?? {})) }));
  }
}

async function showRecorded(c) {
  if (!c.recorded) return null;
  const rec = await getJson(c.recorded).catch(() => null);
  if (!rec?.rows) return null;
  const r = { ...rec, _page: { mode: 'recorded' } };
  // The live answer may already be on screen if the engine was quick; never draw over it.
  if (!$('#hero-result [data-state="live"]')) renderHero(c, r);
  return r;
}

async function runHero(c, recordedP) {
  const slot = $('#hero-result');
  try {
    const r = await runTool(c.hero_call.tool, c.hero_call.args);
    renderHero(c, r, { recorded: await recordedP });
    return r;
  } catch (err) {
    slot.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed in this tab: ${err.message}`));
    return null;
  }
}

// The live engine reports {stage, done, total}; the sample engine may send plain text.
function progressText(msg) {
  if (typeof msg === 'string') return msg;
  if (msg?.stage === 'fetch') return 'Starting Relate in this tab and downloading the graph...';
  if (msg?.stage === 'build') return `Building the graph in this tab: step ${msg.done} of ${msg.total}...`;
  return 'Starting Relate in this tab...';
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
    text.replaceChildren(
      `Relate ${info.relate_version} is running in this tab, compiled to WebAssembly: ${info.nodes ?? '?'} nodes and ${info.relationships ?? '?'} relationships, built from the export of store/rxtwin.rl. `,
      info.graph_sha256 ? h('span', { title: info.graph_sha256 }, `Graph sha256 ${shortHash(info.graph_sha256)}`) : '',
      info.graph_sha256 ? ', a hash of the graph\'s contents: make web-data prints the same number after any rebuild of the store.' : '');
  } else {
    text.textContent = 'Sample data (?engine=sample), a slice of an earlier store. These answers are not the real graph and are not checked. Open the page without ?engine=sample for the live engine.';
  }
  $('#build-info').textContent = info.mode === 'live'
    ? `Engine: Relate ${info.relate_version} (WebAssembly). Templates sha256 ${shortHash(info.templates_sha256)}.`
    : 'Engine: sample mode.';
}

function navHighlight() {
  const links = [...document.querySelectorAll('.page-sections a[href^="#"]')];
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
  const data = c.arms ? await optionalJson(c.arms) : null;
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
  const plant = c.hero_call.args.plant;
  const tallyOf = (r) => {
    const byLab = new Map();
    for (const row of r.rows) byLab.set(row.labeler, (byLab.get(row.labeler) ?? 0) + 1);
    return [...byLab].sort((x, y) => y[1] - x[1]);
  };
  const column = (title, r) => h('div', { class: 'rm-col' },
    h('h3', { class: 'mini-head' }, title),
    h('p', { class: 'small' }, `${r.rows.length} labels from ${tallyOf(r).length} labelers`),
    h('ul', { class: 'labeler-tally' }, ...tallyOf(r).map(([l, n]) => h('li', {}, h('b', {}, String(n)), ` ${l}`))),
    h('p', { class: 'small' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms }), ' ',
      h('code', { class: 'call small' }, `plant_exposure(plant="${plant}", on_date="${r.args?.on_date}")`)),
    h('details', { class: 'rows-details' }, h('summary', {}, `All ${r.rows.length} rows`),
      rowsTable(r.rows, { caption: `Labels in force on ${r.args?.on_date}`, columns: ['labeler', 'ndc', 'product'], limit: 200 })));
  try {
    const onEvent = c.event.date ? await runTool('plant_exposure', { plant, on_date: c.event.date }) : null;
    const today = await runTool('plant_exposure', { plant });
    const site = (onEvent ?? today).rows[0]?.site_name ?? 'the plant';
    root.replaceChildren(
      h('p', {}, `Labels that name ${site} (DUNS ${c.event.site_duns}) as making the product, by labeler: on the labels in force on the day of the tornado, and on the labels in force today.`),
      h('div', { class: 'rm-cols' },
        onEvent ? column(`On the day of the tornado, ${onEvent.args?.on_date}`, onEvent) : '',
        column(`Today, ${today.args?.on_date}`, today)),
      h('div', { id: 'rm-others' }));
    // For each labeler other than the largest, one of its products: every plant its label names.
    const base = onEvent ?? today;
    const others = tallyOf(base).slice(1, 5).map(([lab]) => base.rows.find((x) => x.labeler === lab));
    const found = [];
    for (const row of others) {
      const w = await runTool('who_makes', { ndc: row.ndc, on_date: base.args?.on_date });
      const sites = w.rows.filter((x) => x.site_duns);
      if (sites.length) found.push(h('li', {}, `${row.labeler}'s ${row.product} (NDC ${row.ndc}) names ${sites.length === 1 ? 'one plant' : `${sites.length} plants`}: `,
        [...new Set(sites.map((x) => `${x.site_name} (DUNS ${x.site_duns})`))].join(' and '), '.'));
    }
    if (found.length) $('#rm-others').replaceChildren(h('p', {}, `The other labelers on ${base.args?.on_date}, read with who_makes:`), h('ul', { class: 'plain' }, found));
  } catch (err) {
    root.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed: ${err.message}`));
  }
}

// The judges table's numbers, each from a check that ran in this tab.
function judgeNumbers(c, info, { heroP, historyP, pairP, verification }) {
  const hashOf = (r) => liveHashOf(r);
  return {
    hero: heroP.then((r) => r && h('span', {}, `${r.verdict ?? 'No verdict'} for NDC ${r.args?.ndc}${r.args?.event ? ` against ${r.args.event}` : ''}, rows_sha256 `,
      h('code', { title: hashOf(r) }, shortHash(hashOf(r))), ', the same hash make demo prints.')),
    tape: verification
      ? verification.then((res) => summaryText(summarize(res)))
      : `No recorded agent run in this build yet. ${info.tools?.length ?? 'The'} typed tools run in this tab under Try it.`,
    pair: pairP.then((r) => {
      const row = r?.rows?.[0];
      return row && `${r.verdict}: ${row.current_labeler} and ${row.candidate_labeler}, two different labelers, on the labels in force on ${row.on_date}.`;
    }),
    results: optionalJson('data/results.json').then((r) => (r?.comparisons?.length ? r.comparisons.map((c) => `${c.label}: ${c.words}.`).join(' ') : r?.summary) ?? 'The frozen eval run has not finished. This row fills from results.json when it does.'),
    history: historyP.then((r) => {
      if (!r?.rows?.length) return null;
      const duns = new Set(r.rows.map((x) => x.site_duns));
      return `${r.rows.length} label versions on record for NDC ${r.args?.ndc}; ${duns.size === 1 ? `every one names DUNS ${[...duns][0]}` : `they name ${duns.size} plants`}, whatever the print says.`;
    }),
  };
}

async function boot() {
  const cases = await getJson('data/cases.json');
  const c = cases[caseId];
  renderCaseText(c);
  navHighlight();
  if (caseId === 'rocky-mount') { $('#rocky-mount').hidden = true; document.querySelector('.page-sections a[href="#rocky-mount"]')?.parentElement.remove(); }
  const recordedP = showRecorded(c);
  const engineP = connect({ onProgress: (msg) => { $('#engine-text').textContent = progressText(msg); } });
  engineP.catch(() => {});
  mountPresets($('#presets'), $('#preset-out'), { ready: engineP });
  recordedP.then((rec) => { if (rec && $('#engine-strip').dataset.mode === 'loading') $('#engine-strip').dataset.mode = 'recorded'; });

  let info;
  try {
    info = await engineP;
    engineStrip(info);
  } catch (err) {
    engineStrip(null, err);
    const wait = $('#hero-result .rec-wait');
    if (wait) wait.textContent = '. Relate did not start in this tab, so this recorded answer could not be checked live.';
    return;
  }

  const heroP = runHero(c, recordedP);
  await heroP;
  if (c.reveal) runReveal(c);
  const historyP = c.changed ? runChanged(c, c.images ?? []) : Promise.resolve(null);
  const pairP = c.pair ? runPair(c) : Promise.resolve(null);

  // Verify the recorded run once; the hero and the player share the result.
  const realTape = c.tape && (await has(c.tape)) ? await loadTape(c.tape) : null;
  const tape = realTape ?? (c.tape && info.mode === 'sample' ? await loadTape(`data/sample/tape-${caseId}.json`) : null);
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
  mountEvalResults($('#results-out'), { compact: true });
  mountJudges($('#judges-out'), { compact: true, numbers: judgeNumbers(c, info, { heroP, historyP, pairP, verification }) });
}

boot();
