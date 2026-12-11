// "Try it": the typed tools, by hand, on any product in the graph.

import { runTool } from './engine.js';
import { h, argsLine, resultBody, sourceCheckControl } from './ui.js';
import { howAnswered } from './answer.js';
import { qaHash, qaCall } from './presets.js';

const TOOLS = [
  { id: 'check_backup', what: 'Do two products share a factory or a registrant?', needs: ['a', 'b'] },
  { id: 'check_against_event', what: 'Does the label name the plant an event hit?', needs: ['a', 'event'] },
  { id: 'who_makes', what: 'Which factory does the label name, and who registers it?', needs: ['a'] },
  { id: 'nearest_independent_source', what: 'The closest product that shares nothing with this one.', needs: ['a', 'event'] },
  { id: 'label_history', what: 'Every label version and the factories each one named.', needs: ['a'] },
  { id: 'plant_exposure', what: 'Every product whose label names this factory.', needs: ['plant'] },
];

function picker(label, id, onPick, { own = false } = {}) {
  const input = h('input', { type: 'text', enterkeyhint: 'search', id, autocomplete: 'off', spellcheck: 'false', placeholder: 'Name, NDC or company', 'aria-describedby': `${id}-hint`, 'data-qa': own ? 'own-input' : null });
  const list = h('ul', { class: 'pick-list', id: `${id}-list`, 'aria-label': `Matches for ${label}` });
  const chosen = h('p', { class: 'chosen', 'aria-live': 'polite' });
  let t = null;
  let picked = null;
  const search = async () => {
    const q = input.value.trim();
    if (q.length < 2) { list.replaceChildren(); return; }
    const r = await runTool('find_product', { text: q, limit: 12 });
    list.replaceChildren(...(r.rows.length ? r.rows : []).map((row) => h('li', {},
      h('button', { type: 'button', 'data-qa': own ? 'own-option' : null, 'data-ndc': own ? row.ndc : null, onclick: () => { pick(row); input.focus(); } },
        h('span', { class: 'pk-ndc' }, row.ndc), row.name, h('span', { class: 'pk-lab' }, row.labeler)))));
    if (!r.rows.length) list.replaceChildren(h('li', {}, h('span', { class: 'muted small', style: 'display:block;padding:.45rem .65rem' }, 'No product matches.')));
  };
  const pick = (row) => {
    list.replaceChildren();
    input.value = row.ndc;
    picked = row.ndc;
    chosen.replaceChildren('Chosen: ', h('strong', {}, row.ndc), ` ${row.name}, ${row.labeler}`);
    onPick(row);
  };
  input.addEventListener('input', () => {
    // Typing replaces an earlier pick: the run uses what the box says now.
    if (input.value.trim() !== picked) {
      picked = null;
      chosen.replaceChildren();
      onPick(null);
    }
    clearTimeout(t);
    t = setTimeout(search, 180);
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { const b = list.querySelector('button'); if (b) { e.preventDefault(); b.focus(); } }
    // Escape closes the match list and keeps what was typed.
    if (e.key === 'Escape') { clearTimeout(t); if (list.childElementCount) { e.preventDefault(); list.replaceChildren(); } }
  });
  list.addEventListener('keydown', (e) => {
    const btns = [...list.querySelectorAll('button')];
    const i = btns.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' && i < btns.length - 1) { e.preventDefault(); btns[i + 1].focus(); }
    if (e.key === 'ArrowUp') { e.preventDefault(); (i > 0 ? btns[i - 1] : input).focus(); }
    if (e.key === 'Escape') { list.replaceChildren(); input.focus(); }
  });
  const field = h('div', { class: 'field' },
    h('label', { for: id }, label),
    input,
    h('span', { class: 'hint', id: `${id}-hint` }, 'Type two letters or more, then pick from the list.'),
    list, chosen);
  return { field, pick, input };
}

export function mountBench(root, { defaults = {} } = {}) {
  const state = { tool: 'check_backup', a: null, b: null };
  const out = h('div', { class: 'bench-out', 'aria-live': 'polite' });

  const toolset = h('fieldset', { class: 'toolpick' }, h('legend', {}, 'Tool'),
    ...TOOLS.map((t, i) => h('label', {},
      h('input', { type: 'radio', name: 'tool', value: t.id, checked: i === 0 }),
      h('span', { class: 'tool-name' }, t.id),
      h('span', { class: 'tool-what' }, t.what))));

  const A = picker('Product', 'bench-a', (row) => { state.a = row; }, { own: true });
  const B = picker('Backup to check against it', 'bench-b', (row) => { state.b = row; });
  const plant = h('div', { class: 'field' },
    h('label', { for: 'bench-plant' }, 'Factory DUNS or name'),
    h('input', { type: 'text', id: 'bench-plant', value: defaults.plant ?? '059140764', inputmode: 'text', 'aria-describedby': 'bench-plant-hint' }),
    h('span', { class: 'hint', id: 'bench-plant-hint' }, 'A DUNS number is nine digits, leading zeros included.'));
  const eventSel = h('div', { class: 'field' },
    h('label', { for: 'bench-event' }, 'Event'),
    h('select', { id: 'bench-event' },
      h('option', { value: '' }, 'No event'),
      h('option', { value: 'helene-2024' }, 'Hurricane Helene, 2024 (North Cove)'),
      h('option', { value: 'rocky-mount-2023' }, 'Rocky Mount tornado, 2023')));
  const date = h('div', { class: 'field' },
    h('label', { for: 'bench-date' }, 'Labels in force on'),
    h('input', { type: 'date', id: 'bench-date', 'aria-describedby': 'bench-date-hint' }),
    h('span', { class: 'hint', id: 'bench-date-hint' }, 'Leave empty for today\'s labels.'));
  const run = h('button', { type: 'submit', class: 'btn', 'data-qa': 'own-run' }, 'Run in this tab');

  const form = h('form', { class: 'bench-form', 'aria-label': 'Run a typed tool' }, toolset, A.field, B.field, plant, eventSel, date, run);
  root.replaceChildren(form, out);

  const sync = () => {
    const t = TOOLS.find((x) => x.id === state.tool);
    A.field.hidden = !t.needs.includes('a');
    B.field.hidden = !t.needs.includes('b');
    plant.hidden = !t.needs.includes('plant');
    eventSel.hidden = !t.needs.includes('event');
  };
  toolset.addEventListener('change', (e) => { state.tool = e.target.value; sync(); });
  sync();

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const onDate = form.querySelector('#bench-date').value || undefined;
    const args = {};
    const need = TOOLS.find((x) => x.id === state.tool).needs;
    const ndcA = state.a?.ndc ?? (A.input.value.trim() || null);
    const ndcB = state.b?.ndc ?? (B.input.value.trim() || null);
    if (need.includes('a') && !ndcA) { A.input.focus(); out.replaceChildren(h('p', { class: 'note' }, 'Pick a product first.')); return; }
    if (need.includes('b') && !ndcB) { B.input.focus(); out.replaceChildren(h('p', { class: 'note' }, 'Pick the backup to compare.')); return; }
    if (state.tool === 'check_backup') Object.assign(args, { current_ndc: ndcA, candidate_ndc: ndcB });
    if (['who_makes', 'label_history', 'nearest_independent_source', 'check_against_event'].includes(state.tool)) args.ndc = ndcA;
    if (state.tool === 'plant_exposure') args.plant = form.querySelector('#bench-plant').value.trim();
    const ev = form.querySelector('#bench-event').value;
    if (state.tool === 'nearest_independent_source' && ev) args.avoid_event = ev;
    if (state.tool === 'check_against_event') {
      if (!ev) { form.querySelector('#bench-event').focus(); out.replaceChildren(h('p', { class: 'note' }, 'Pick the event to check against.')); return; }
      args.event = ev;
    }
    if (onDate && state.tool !== 'label_history') args.on_date = onDate;
    run.disabled = true;
    try {
      const r = await runTool(state.tool, args);
      const firstRow = (r.rows ?? []).find((x) => x.ndc && x.setid) ?? (r.rows ?? []).find((x) => x.ndc);
      out.replaceChildren(h('article', { class: 'card', 'data-qa': 'result', 'aria-label': `Result of ${state.tool}` },
        h('header', { class: 'card-head' }, argsLine(r.tool, r.args), qaHash(r), qaCall(r)),
        h('div', { class: 'card-body' }, resultBody(r, { details: false }), howAnswered(r)),
        h('footer', { class: 'card-foot' }, sourceCheckControl(firstRow) ?? h('span', {}), h('span', { class: 'small muted' }, `template ${r.template_id ?? ''}`))));
    } catch (err) {
      out.replaceChildren(h('p', { class: 'unknown-note' }, `The tool failed: ${err.message}`));
    } finally {
      run.disabled = false;
    }
  });

  if (defaults.a) A.pick(defaults.a);
  if (defaults.b) B.pick(defaults.b);
}
