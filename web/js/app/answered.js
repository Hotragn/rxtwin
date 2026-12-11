// "How this was answered": the tool, the exact Cypher, its arguments, the rows and their hash,
// and the same call as a terminal command and as an MCP call, so anyone can rerun it and compare.

import { h, rowsTable } from '../ui.js';
import { liveHashOf, engineInfo } from '../engine.js';
import { app } from './state.js';
import { apiOn, rerunOnOther } from './engine-switch.js';

const q = (s) => (/^[A-Za-z0-9._:/@-]+$/.test(String(s)) ? String(s) : `'${String(s).replace(/'/g, `'\\''`)}'`);
const opt = (flag, v) => (v === null || v === undefined || v === '' ? '' : ` ${flag} ${q(v)}`);

// The same call through the repository's command line. --json prints the full result, rows_sha256 included.
export function cliCommand(result) {
  const a = result.args ?? {};
  const base = 'python -m rxtwin --json';
  switch (result.tool) {
    case 'check_backup': return `${base} check ${q(a.current_ndc)} --against ${q(a.candidate_ndc)}${opt('--date', a.on_date)}`;
    case 'check_against_event': return `${base} check ${q(a.ndc)} --against-event ${q(a.event)}${opt('--date', a.on_date)}`;
    case 'who_makes': return `${base} who ${q(a.ndc)}${opt('--date', a.on_date)}`;
    case 'plant_exposure': return `${base} exposure ${q(a.plant)}${opt('--date', a.on_date)}`;
    case 'nearest_independent_source': return `${base} nearest ${q(a.ndc)}${opt('--date', a.on_date)}${opt('--avoid-event', a.avoid_event)}${opt('--limit', a.limit)}`;
    case 'label_history': return `${base} history ${q(a.ndc)}`;
    case 'find_product': return `${base} find ${q(a.text)}${opt('--limit', a.limit)}`;
    case 'plants_you_cant_lose': return `${base} plants${opt('--date', a.on_date)}${opt('--limit', a.limit)}${opt('--avoid-event', a.avoid_event)}`;
    case 'outage_impact': return `${base} outage ${q(a.event)}${opt('--date', a.on_date)}`;
    case 'check_backup_list': {
      const lines = (a.pairs ?? []).map((p) => `${p.current},${p.candidate}`).join('\\n');
      return `printf 'current_ndc,backup_ndc\\n${lines}\\n' > pairs.csv\n${base} backup-list pairs.csv${opt('--date', a.on_date)}`;
    }
    case 'neighbours': {
      // A site-only template (rxtwin/templates_site.json): no CLI subcommand, so call the same code from Python.
      const args = JSON.stringify(Object.fromEntries(Object.entries(a).filter(([, v]) => v !== null && v !== undefined)));
      return `python -c "import json,sys; from rxtwin import site_templates; from rxtwin.tools import Tools; site_templates.install(); print(json.dumps(Tools('store/rxtwin.rl').run('neighbours', json.loads(sys.argv[1])), indent=1))" ${q(args)}`;
    }
    default: return null;
  }
}

// The same call as an MCP tools/call request to the typed-tools server (make mcp).
export function mcpCall(result) {
  const a = result.args ?? {};
  const args = {};
  for (const [k, v] of Object.entries(a)) if (v !== null && v !== undefined && v !== '') args[k] = v;
  if (result.tool === 'check_backup_list') args.pairs = (a.pairs ?? []).map((p) => [p.current, p.candidate]);
  return JSON.stringify({ method: 'tools/call', params: { name: result.tool, arguments: args } }, null, 1);
}

export function copyButton(text, label) {
  const btn = h('button', { type: 'button', class: 'btn-quiet copy' }, label);
  const said = h('span', { class: 'copy-said', 'aria-live': 'polite' });
  btn.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(text);
      said.textContent = 'Copied';
    } catch {
      said.textContent = 'Copy blocked by the browser: select the text instead';
    }
    setTimeout(() => { said.textContent = ''; }, 2500);
  });
  return h('span', { class: 'copy-wrap' }, btn, said);
}

function codeBlock(title, text, copyLabel, qa) {
  return h('div', { class: 'how-code' },
    h('div', { class: 'how-code-head' }, h('span', { class: 'how-k' }, title), copyButton(text, copyLabel)),
    h('pre', { class: 'cypher', 'data-qa': qa }, h('code', {}, text)));
}

// The template itself through Relate's own command line: the bound parameters the engine used
// (result.params) as --param flags, each a JSON value, and the Cypher in single quotes.
export function relateCommand(result) {
  if (!result.params || !result.cypher) return null;
  const sq = (t) => `'${String(t).replace(/'/g, `'\\''`)}'`;
  const flags = Object.keys(result.params).sort().map((k) => ` --param ${sq(`${k}=${JSON.stringify(result.params[k])}`)}`).join('');
  return `relate query --database store/rxtwin.rl --read-only --mode jsonl --max-rows 0${flags} ${sq(result.cypher)}`;
}

const SITE_ONLY = new Set(['neighbours']);
const fmtMs = (ms) => (ms === undefined || ms === null ? '' : ms < 10 ? `${ms.toFixed(1)} ms` : `${Math.round(ms)} ms`);

// result: a tool envelope from engine.runTool. extra: { cypher, params } for a guarded read.
export function howAnswered(result, { open = false, rowsLimit = 25 } = {}) {
  const info = engineInfo() ?? {};
  const live = liveHashOf(result);
  const same = result.rows_sha256 && live && result.rows_sha256 === live;
  const rows = result.rows ?? [];
  const isRead = result.tool === 'read_cypher';
  const cypher = isRead ? result.args?.statement : result.cypher;
  const engine = info.mode === 'sample'
    ? 'Sample engine (?engine=sample): not the real graph'
    : app.backend === 'api' ? `The RxTwin API on this server (Relate ${app.apiHealth?.relate_version ?? ''}, store/rxtwin.rl)`
      : `Relate ${info.relate_version ?? ''} compiled to WebAssembly, in this tab`;

  const summary = h('summary', {},
    h('span', { class: 'how-title' }, 'How this was answered'),
    h('span', { class: 'how-brief' }, h('code', {}, result.tool), ` · ${rows.length} row${rows.length === 1 ? '' : 's'} · sha256 `, h('code', {}, (live ?? '').slice(0, 10))));

  const facts = h('dl', { class: 'how-facts' },
    h('dt', {}, 'Tool'), h('dd', {}, h('code', {}, result.tool)),
    h('dt', {}, 'Template'), h('dd', {}, h('code', {}, result.template_id ?? 'none'),
      isRead ? '' : h('span', { class: 'how-note' }, ' (name and the first 12 hex digits of the SHA-256 of its Cypher, from rxtwin/templates.json)')),
    h('dt', {}, 'Arguments'), h('dd', {}, h('code', { class: 'how-args' }, JSON.stringify(isRead ? result.args?.params ?? {} : result.args ?? {}))),
    h('dt', {}, 'Engine'), h('dd', {}, engine, result._page?.ms !== undefined ? `, ${fmtMs(result._page.ms)}` : ''),
    h('dt', {}, 'Rows'), h('dd', {}, String(rows.length), result.truncated ? ' (capped at 200)' : ''),
    h('dt', {}, 'rows_sha256'), h('dd', {}, h('code', { class: 'how-hash' }, result.rows_sha256 ?? 'none'),
      h('span', { class: `how-check ${same ? 'ok' : 'bad'}` }, same
        ? ' The page hashed the rows again itself and got the same value.'
        : live ? ` The page's own hash differs: ${live}.` : '')));

  const body = h('div', { class: 'how-body' }, facts);
  if (apiOn() && !isRead && result.tool) {
    const btn = h('button', { type: 'button', class: 'btn-quiet' }, app.backend === 'api' ? 'Run it in this tab too and compare' : 'Run it on the server API too and compare');
    const said = h('p', { class: 'how-note', 'aria-live': 'polite' });
    btn.addEventListener('click', async () => {
      btn.disabled = true;
      said.textContent = 'Running...';
      try {
        const { engine: other, result: r2 } = await rerunOnOther(result);
        const same = r2.rows_sha256 === result.rows_sha256;
        said.replaceChildren(h('span', { class: `how-check ${same ? 'ok' : 'bad'}` },
          `${other === 'api' ? 'Server API' : 'WebAssembly in this tab'}: rows_sha256 ${r2.rows_sha256}. ${same ? 'The same hash on both engines.' : 'Different from this answer.'}`));
      } catch (err) {
        said.textContent = `The other engine did not answer: ${err.message}`;
      } finally {
        btn.disabled = false;
      }
    });
    body.append(h('div', { class: 'row-actions' }, btn), said);
  }
  if (cypher) body.append(codeBlock(isRead ? 'Your statement' : 'The Cypher that ran', cypher, 'Copy Cypher', 'cypher'));
  const rq = isRead ? null : relateCommand(result);
  if (rq) {
    body.append(codeBlock('The same Cypher with Relate alone, from the repository root', rq, 'Copy relate command', 'relate-command'),
      h('p', { class: 'how-note' }, 'Relate 1.6.0 prints one JSON row per line. Hash the rows as sorted-key JSON with no spaces and you get the rows_sha256 above.'));
  }
  const cli = isRead ? null : cliCommand(result);
  if (cli) {
    body.append(codeBlock('Or through the RxTwin command line, which prints rows_sha256 itself', cli, 'Copy command', 'cli-command'),
      h('p', { class: 'how-note' }, 'It runs the same template on store/rxtwin.rl with Relate 1.6.0 and prints rows_sha256. The two hashes should be equal.'));
  }
  if (SITE_ONLY.has(result.tool)) body.append(h('p', { class: 'how-note' }, 'This query is for the site only. It lives in rxtwin/templates_site.json, apart from the agents\' tools, so it is not an MCP tool.'));
  else if (!isRead) body.append(codeBlock('Or ask an agent: the MCP call to the typed tools (make mcp)', mcpCall(result), 'Copy MCP call', 'mcp-call'));
  else body.append(codeBlock('The same read through MCP (make mcp, tool read_cypher)',
    JSON.stringify({ method: 'tools/call', params: { name: 'read_cypher', arguments: { statement: cypher, params: result.args?.params ?? {} } } }, null, 1), 'Copy MCP call', 'mcp-call'));
  body.append(h('details', { class: 'how-rows' }, h('summary', {}, `The ${rows.length} row${rows.length === 1 ? '' : 's'}, as returned`),
    rowsTable(rows, { caption: `Rows from ${result.tool}`, limit: rowsLimit })));

  const d = h('details', { class: 'how', 'data-qa': 'how' }, summary, body);
  if (open) d.open = true;
  return d;
}
