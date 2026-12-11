// Boots the buyer workspace: the engine, the tool rail, and each panel the first time it opens.

import { connect } from '../engine.js';
import { app } from './state.js';
import { mountCheck } from './check.js';
import { mountEngineSwitch } from './engine-switch.js';

const $ = (s) => document.querySelector(s);
const tabs = [...document.querySelectorAll('#ws-tabs [role="tab"]')];
const mounted = new Map();

// Each panel's module loads when its tab first opens, so the first screen stays light.
const MOUNT = {
  check: async () => {
    const { mountExplorer } = await import('./explorer.js');
    app.explorer = mountExplorer($('#explore'));
    return mountCheck({ presetsEl: $('#presets'), formEl: $('#check-form'), outEl: $('#check-out') });
  },
  list: async () => (await import('./lists.js')).mountBackupList($('#list')),
  plants: async () => (await import('./lists.js')).mountPlants($('#plants')),
  offline: async () => (await import('./lists.js')).mountOffline($('#offline')),
  lookup: async () => (await import('./lookup.js')).mountLookup($('#lookup')),
  cypher: async () => (await import('./console.js')).mountConsole($('#cypher')),
};

function mount(name) {
  if (!mounted.has(name)) {
    mounted.set(name, MOUNT[name]().catch((err) => {
      $(`#panel-${name} .panel-in`).append(Object.assign(document.createElement('p'), { className: 'unknown-note', textContent: `This tool did not load: ${err.message}` }));
      throw err;
    }));
  }
  return mounted.get(name);
}

function select(name, { focus = false, updateUrl = true } = {}) {
  const tab = tabs.find((t) => t.dataset.panel === name) ?? tabs[0];
  for (const t of tabs) {
    const on = t === tab;
    t.setAttribute('aria-selected', String(on));
    t.tabIndex = on ? 0 : -1;
    $(`#panel-${t.dataset.panel}`).hidden = !on;
  }
  if (focus) tab.focus();
  // The rail is sticky, so scrollIntoView on a tab can scroll the page somewhere odd. On a phone
  // the rail is a row: scroll it sideways only.
  const row = getComputedStyle(rail).flexDirection.startsWith('row');
  if (row) {
    const t = tab.getBoundingClientRect();
    const r = rail.getBoundingClientRect();
    if (t.left < r.left) rail.scrollLeft += t.left - r.left - 16;
    else if (t.right > r.right) rail.scrollLeft += t.right - r.right + 16;
  }
  // Coming from far down a long panel, start the new one at its top, below the sticky bar,
  // so its first controls are not hidden under the bar.
  const panelsTop = $('.ws-panels').getBoundingClientRect().top;
  let bar = $('.masthead')?.getBoundingClientRect().bottom ?? 0;
  if (row) bar = Math.max(bar, rail.getBoundingClientRect().bottom);
  if (panelsTop < bar) window.scrollBy({ top: panelsTop - bar - 16, behavior: 'instant' });
  if (updateUrl) history.replaceState(null, '', `#${tab.dataset.panel}`);
  return mount(tab.dataset.panel);
}
app.select = select;

// Arrow keys move focus along the rail; Enter or Space opens the tool (opening one can run queries).
const rail = $('#ws-tabs');
rail.addEventListener('click', (e) => {
  const t = e.target.closest('[role="tab"]');
  if (t) select(t.dataset.panel);
});
rail.addEventListener('keydown', (e) => {
  const i = tabs.indexOf(document.activeElement);
  if (i < 0) return;
  const vertical = getComputedStyle(rail).flexDirection.startsWith('column');
  const next = vertical ? ['ArrowDown'] : ['ArrowRight'];
  const prev = vertical ? ['ArrowUp'] : ['ArrowLeft'];
  let j = null;
  if (next.includes(e.key)) j = (i + 1) % tabs.length;
  else if (prev.includes(e.key)) j = (i - 1 + tabs.length) % tabs.length;
  else if (e.key === 'Home') j = 0;
  else if (e.key === 'End') j = tabs.length - 1;
  if (j === null) return;
  e.preventDefault();
  for (const t of tabs) t.tabIndex = -1;
  tabs[j].tabIndex = 0;
  tabs[j].focus();
});

// Every answer is drawn in the explorer under it. Other tools hand their answer over with this.
app.openExplorer = async (result, { scroll = true } = {}) => {
  app.setLast(result);
  await select('check');
  app.explorer?.seed(result);
  if (scroll) $('#explore-title').scrollIntoView({ block: 'start' });
};

// ---------- Engine

function setStrip(state, text) {
  $('#engine-strip').dataset.mode = state;  // data-mode: loading, live, sample, error (qa hook)
  $('#engine-text').textContent = text;
}

async function boot() {
  const want = location.hash.slice(1);
  const first = MOUNT[want] ? want : 'check';
  select(first, { updateUrl: false });
  try {
    const meta = await connect({
      onProgress: (p) => {
        if (p.stage === 'fetch') setStrip('loading', 'Loading the graph into Relate in this tab...');
        else if (p.stage === 'build') setStrip('loading', `Building the graph in this tab: step ${p.done} of ${p.total}`);
      },
    });
    if (meta.mode === 'sample') {
      setStrip('sample', 'Sample data, not the real graph (?engine=sample). No answer here is checked.');
    } else {
      setStrip('live', `Relate ${meta.relate_version} is running in this tab, compiled to WebAssembly. ${meta.nodes.toLocaleString('en-US')} nodes and ${meta.relationships.toLocaleString('en-US')} relationships, built in ${(meta.build_ms / 1000).toFixed(1)} s from the export of store/rxtwin.rl (graph sha256 ${String(meta.graph_sha256).slice(0, 10)}...).`);
      $('#build-info').textContent = `Graph sha256 ${meta.graph_sha256}. Templates sha256 ${meta.templates_sha256}.`;
    }
    app.markReady(meta);
    const liveText = $('#engine-text').textContent;
    mountEngineSwitch({
      fieldset: $('#engine-switch'), why: $('#api-why'),
      onSwitch: (backend, health) => setStrip('live', backend === 'api'
        ? `Answers now come from the RxTwin API on this server: Relate ${health.relate_version ?? ''} on store/rxtwin.rl (store sha256 ${String(health.store_sha256 ?? '').slice(0, 10)}...). Same templates, same hashes.`
        : liveText),
    }).catch(() => {});
    // A first answer is already on screen when the workspace opens on the check panel.
    const checks = await mount('check');
    if (first === 'check' && !app.last) {
      const p = new URLSearchParams(location.search).get('preset');
      const preset = checks.presets.find((x) => x.id === p) ?? checks.presets[0];
      checks.run(preset);
    }
  } catch (err) {
    setStrip('error', `Relate did not start in this tab: ${err.message}. Reload the page; if it fails again, the browser may block WebAssembly in workers.`);
  }
}

window.addEventListener('hashchange', () => {
  const name = location.hash.slice(1);
  if (MOUNT[name]) select(name, { updateUrl: false });
});

boot();
