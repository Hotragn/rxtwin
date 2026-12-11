// A product picker: a text box with a list of matches from find_product, run in the tab as you type.
// ARIA combobox with a listbox and aria-activedescendant; arrows move, Enter picks, Escape closes.

import { h } from '../ui.js';
import { runTool } from '../engine.js';

let seq = 0;

export function productCombo({ id, label, hint, value = '', onPick } = {}) {
  const listId = `${id}-list`;
  const input = h('input', {
    type: 'text', id, role: 'combobox', autocomplete: 'off', spellcheck: 'false',
    'aria-autocomplete': 'list', 'aria-expanded': 'false', 'aria-controls': listId,
    'aria-describedby': `${id}-hint ${id}-chosen`, value,
  });
  const list = h('ul', { id: listId, role: 'listbox', class: 'combo-list', 'aria-label': `Matches for ${label}`, hidden: true });
  const chosen = h('span', { class: 'combo-chosen', id: `${id}-chosen` });
  const status = h('span', { class: 'sr-only', 'aria-live': 'polite' });
  let items = [];
  let active = -1;
  let timer = null;
  let picked = null;

  const close = () => {
    list.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
    active = -1;
  };
  const setActive = (i) => {
    active = i;
    [...list.children].forEach((li, k) => li.setAttribute('aria-selected', String(k === i)));
    if (i >= 0 && list.children[i]) {
      input.setAttribute('aria-activedescendant', list.children[i].id);
      list.children[i].scrollIntoView({ block: 'nearest' });
    } else input.removeAttribute('aria-activedescendant');
  };
  const pick = (row) => {
    picked = row;
    input.value = row.ndc;
    chosen.textContent = `${row.name} from ${row.labeler}`;
    close();
    onPick?.(row);
  };

  async function search() {
    const text = input.value.trim();
    if (text.length < 2) { close(); return; }
    const mine = ++seq;
    let r;
    try {
      r = await runTool('find_product', { text, limit: 8 });
    } catch {
      return; // the engine may still be loading; typing again retries
    }
    if (mine !== seq) return;
    items = r.rows;
    list.replaceChildren(...items.map((row, i) => {
      const li = h('li', { role: 'option', id: `${id}-opt-${i}`, 'aria-selected': 'false', 'data-qa': 'own-option', 'data-ndc': row.ndc },
        h('span', { class: 'pk-ndc' }, row.ndc), ' ', h('span', { class: 'pk-name' }, row.name), ' ',
        h('span', { class: 'pk-lab' }, row.labeler));
      li.addEventListener('pointerdown', (e) => { e.preventDefault(); pick(row); });
      return li;
    }));
    if (!items.length) list.replaceChildren(h('li', { class: 'combo-none', role: 'option', 'aria-disabled': 'true', id: `${id}-none` }, 'No product matches. Try a drug name, a labeler or an NDC like 0942-0641.'));
    list.hidden = false;
    input.setAttribute('aria-expanded', 'true');
    status.textContent = `${items.length} match${items.length === 1 ? '' : 'es'}`;
    setActive(-1);
  }

  input.addEventListener('input', () => {
    if (picked && input.value !== picked.ndc) { picked = null; chosen.textContent = ''; }
    clearTimeout(timer);
    timer = setTimeout(search, 140);
  });
  input.addEventListener('keydown', (e) => {
    const open = !list.hidden && items.length;
    if (e.key === 'ArrowDown') { e.preventDefault(); if (!open) search(); else setActive(Math.min(active + 1, items.length - 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); if (open) setActive(Math.max(active - 1, 0)); }
    else if (e.key === 'Enter' && open && active >= 0) { e.preventDefault(); pick(items[active]); }
    else if (e.key === 'Escape' && !list.hidden) { e.preventDefault(); close(); }
  });
  input.addEventListener('blur', () => setTimeout(close, 120));

  const field = h('div', { class: 'field combo' },
    h('label', { for: id }, label), input, list, chosen, status,
    hint ? h('span', { class: 'hint', id: `${id}-hint` }, hint) : h('span', { id: `${id}-hint`, hidden: true }));
  return {
    el: field, input,
    get value() { return input.value.trim(); },
    set(ndc, row) { input.value = ndc; picked = row ?? null; chosen.textContent = row ? `${row.name} from ${row.labeler}` : ''; },
  };
}
