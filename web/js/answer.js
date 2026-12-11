// "How this was answered": the panel under every result, on the story pages and in the app.
// It shows the tool, the exact Cypher template, the parameters, the rows and their rows_sha256,
// and gives the same query as a relate CLI command and as an MCP call, so a judge can rerun it
// in a terminal and compare the hash.

import { h, rowsTable } from './ui.js';

// Single-quote a string for a POSIX shell: nothing inside is expanded, including $name.
const shq = (s) => `'${String(s).replace(/'/g, `'\\''`)}'`;

// relate reads each --param value as JSON, so strings go in JSON quotes (a date or an NDC would
// otherwise be read as something else), then the whole value is shell-quoted.
export function relateCommand(cypher, params, { store = 'store/rxtwin.rl' } = {}) {
  const flags = Object.entries(params ?? {})
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `--param ${shq(`${k}=${JSON.stringify(v)}`)}`);
  return ['relate query', `--database ${store}`, '--read-only', ...flags, shq(cypher)].join(' \\\n  ');
}

export function mcpCall(tool, args) {
  return JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: tool, arguments: args ?? {} } }, null, 2);
}

function copyBlock(label, text, id) {
  const pre = h('pre', { class: 'how-code', id, tabindex: '0' }, h('code', {}, text));
  const status = h('span', { class: 'how-copied', role: 'status', 'aria-live': 'polite' });
  const btn = h('button', {
    type: 'button', class: 'btn-quiet btn-small', 'aria-describedby': id,
    onclick: async () => {
      try {
        await navigator.clipboard.writeText(text);
        status.textContent = 'Copied.';
      } catch {
        // Clipboard access can be refused (no secure context, or a policy); select the text instead.
        getSelection().selectAllChildren(pre);
        status.textContent = 'Selected. Copy it with your keyboard.';
      }
      setTimeout(() => { status.textContent = ''; }, 2500);
    },
  }, `Copy ${label.toLowerCase()}`);
  return h('div', { class: 'how-block' }, h('div', { class: 'how-block-head' }, h('h4', { class: 'how-label' }, label), btn, status), pre);
}

let seq = 0;

// result: a tool result from engine.js runTool (live) or a recorded one.
export function howAnswered(result, { open = false } = {}) {
  const id = `how-${++seq}`;
  const rows = result.rows ?? [];
  const hash = result._page?.hash ?? result.rows_sha256;
  const params = result.params ?? null; // the values the template was bound with, when the engine reports them
  const kids = [
    h('dl', { class: 'how-facts' },
      h('dt', {}, 'Tool'), h('dd', {}, h('code', {}, result.tool), result.template_id ? h('span', { class: 'muted' }, ` template ${result.template_id}`) : ''),
      h('dt', {}, 'Arguments'), h('dd', {}, h('code', {}, JSON.stringify(result.args ?? {}))),
      h('dt', {}, 'Rows'), h('dd', {}, `${rows.length}`),
      h('dt', {}, 'rows_sha256'), h('dd', {}, h('code', { class: 'how-hash' }, hash ?? 'not computed')),
      result._page?.mode ? h('dt', {}, 'Ran on') : '',
      result._page?.mode ? h('dd', {}, result._page.mode === 'live' ? `Relate in this tab (WebAssembly), ${Math.round(result._page.ms)} ms` : result._page.mode === 'recorded' ? 'A recorded answer from the Python package' : 'Sample data, not checked') : ''),
  ];
  if (result.cypher) kids.push(copyBlock('Cypher template', result.cypher, `${id}-cypher`));
  if (params) kids.push(copyBlock('Terminal command', relateCommand(result.cypher, params), `${id}-cli`));
  kids.push(copyBlock('MCP call', mcpCall(result.tool, result.args), `${id}-mcp`));
  kids.push(h('p', { class: 'small muted' },
    params
      ? 'The terminal command runs the same template with the same parameters on store/rxtwin.rl. The MCP call goes to python -m rxtwin serve-mcp, which returns the same rows_sha256.'
      : 'The MCP call goes to python -m rxtwin serve-mcp, which returns the same rows_sha256.'));
  if (rows.length) kids.push(rowsTable(rows, { caption: `Rows from ${result.tool}`, limit: 12 }));
  return h('details', { class: 'how', open }, h('summary', {}, 'How this was answered'), h('div', { class: 'how-body' }, ...kids));
}
