// "How this was answered": the panel under every result on the story page. It shows the tool, the
// template, the arguments, the rows and their rows_sha256, and gives the same check as a terminal
// command and as an MCP call, so a judge can rerun it and compare the hash.

import { h, rowsTable } from './ui.js';
import { liveHashOf } from './engine.js';

// Quote for a POSIX shell only when needed; nothing inside single quotes is expanded.
const q = (s) => (/^[A-Za-z0-9._:/@-]+$/.test(String(s)) ? String(s) : `'${String(s).replace(/'/g, `'\\''`)}'`);
const opt = (flag, v) => (v === null || v === undefined || v === '' ? '' : ` ${flag} ${q(v)}`);

// The same call through the repository's command line (rxtwin/cli.py). --json prints the whole
// result, rows_sha256 included, from the same template on store/rxtwin.rl.
export function cliCommand(result) {
  const a = result.args ?? {};
  const base = '.venv/bin/python -m rxtwin --json';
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
    default: return null;
  }
}

// The same call as an MCP tools/call request to python -m rxtwin serve-mcp (make mcp).
export function mcpCall(result) {
  const args = {};
  for (const [k, v] of Object.entries(result.args ?? {})) if (v !== null && v !== undefined && v !== '') args[k] = v;
  return JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: result.tool, arguments: args } }, null, 2);
}

// The template through Relate's own command line, when the engine reports the bound parameters
// (result.params). relate reads each --param value as JSON; everything is single-quoted for the shell.
export function relateCommand(result) {
  if (!result.params || !result.cypher) return null;
  const sq = (t) => `'${String(t).replace(/'/g, `'\\''`)}'`;
  const flags = Object.keys(result.params).sort().map((k) => ` --param ${sq(`${k}=${JSON.stringify(result.params[k])}`)}`).join('');
  return `relate query --database store/rxtwin.rl --read-only --mode jsonl --max-rows 0${flags} ${sq(result.cypher)}`;
}

let seq = 0;

function copyBlock(label, text, id, qa) {
  const pre = h('pre', { class: 'how-code', id, tabindex: '0', 'data-qa': qa }, h('code', {}, text));
  const status = h('span', { class: 'how-copied', role: 'status', 'aria-live': 'polite' });
  const btn = h('button', {
    type: 'button', class: 'btn-quiet btn-small', 'aria-label': `Copy: ${label}`,
    onclick: async () => {
      try {
        await navigator.clipboard.writeText(text);
        status.textContent = 'Copied.';
      } catch {
        // Clipboard access can be refused (no secure context, or a policy): select the text instead.
        getSelection().selectAllChildren(pre);
        status.textContent = 'Selected. Copy it with your keyboard.';
      }
      setTimeout(() => { status.textContent = ''; }, 2500);
    },
  }, 'Copy');
  return h('div', { class: 'how-block' }, h('div', { class: 'how-block-head' }, h('h4', { class: 'how-label' }, label), btn, status), pre);
}

function ranOn(result) {
  const m = result._page?.mode;
  if (m === 'live') return `Relate 1.6.0 in this tab, compiled to WebAssembly, ${Math.round(result._page.ms)} ms`;
  if (m === 'recorded') return 'Recorded from the Python command line, shown before the engine in this tab had loaded';
  if (m === 'sample') return 'Sample data (?engine=sample), not the real graph';
  return '';
}

// result: a tool result from engine.js runTool, or a recorded one with _page.mode 'recorded'.
export function howAnswered(result, { open = false, rowsLimit = 12 } = {}) {
  const id = `how-${++seq}`;
  const rows = result.rows ?? [];
  const live = result._page?.mode === 'live' ? liveHashOf(result) : null;
  const facts = h('dl', { class: 'how-facts' },
    h('dt', {}, 'Tool'), h('dd', {}, h('code', {}, result.tool)),
    h('dt', {}, 'Template'), h('dd', {}, h('code', {}, result.template_id ?? 'none'),
      h('span', { class: 'how-note' }, ' (its name, then the first 12 hex digits of the SHA-256 of its Cypher in rxtwin/templates.json)')),
    h('dt', {}, 'Arguments'), h('dd', {}, h('code', { class: 'how-args' }, JSON.stringify(result.args ?? {}))),
    h('dt', {}, 'Rows'), h('dd', {}, String(rows.length)),
    h('dt', {}, 'rows_sha256'), h('dd', {}, h('code', { class: 'how-hash' }, result.rows_sha256 ?? 'none'),
      live ? h('span', { class: 'how-note' }, live === result.rows_sha256
        ? ' The page hashed the rows again itself and got the same value.'
        : ` The page's own hash of the rows differs: ${live}.`) : ''));
  const where = ranOn(result);
  if (where) facts.append(h('dt', {}, 'Ran on'), h('dd', {}, where));
  const kids = [facts];
  if (result.cypher) kids.push(copyBlock('Cypher template', result.cypher, `${id}-cypher`, 'cypher'));
  const cli = cliCommand(result);
  if (cli) kids.push(copyBlock('Terminal command', cli, `${id}-cli`, 'cli-command'));
  const rq = relateCommand(result);
  if (rq) kids.push(copyBlock('The same Cypher with Relate alone', rq, `${id}-relate`, 'relate-command'));
  kids.push(copyBlock('MCP call', mcpCall(result), `${id}-mcp`, 'mcp-call'));
  kids.push(h('p', { class: 'how-note' },
    'From the repository root, the terminal command runs the same template on store/rxtwin.rl and prints rows_sha256. ',
    'The MCP call goes to .venv/bin/python -m rxtwin serve-mcp (make mcp) and returns the same hash.'));
  if (rows.length) kids.push(rowsTable(rows, { caption: `Rows from ${result.tool}`, limit: rowsLimit }));
  return h('details', { class: 'how', 'data-qa': 'how', open },
    h('summary', {}, h('span', { class: 'how-title' }, 'How this was answered'),
      h('span', { class: 'how-brief' }, h('code', {}, result.tool), ` · ${rows.length} row${rows.length === 1 ? '' : 's'}`)),
    h('div', { class: 'how-body' }, ...kids));
}
