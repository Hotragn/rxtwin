// Panels 2 to 4: the buyer's checks on a quiet day. A backup list audit, the plants you can't lose,
// and a what-if outage that runs inside a transaction and is rolled back.

import { h, rowsTable, verdictChip, VERDICTS } from '../ui.js';
import { runTool, whatIf } from '../engine.js';
import { tidy, sameProduct, badDate, dateNote, explain, longDate } from './inputs.js';
import { howAnswered } from './answered.js';
import { qaHash, qaCall } from './check.js';
import { app } from './state.js';

const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const note = (text) => h('p', { class: 'input-note', 'data-qa': 'input-note' }, text);

// Pairs from pasted text or a CSV: one pair per line. NDCs in any form a buyer pastes (10 or 11 digits,
// with or without hyphens, package NDCs) go to the engine as typed; its normaliser decides.
const NDCISH = /^(?=(?:\D*\d){8})[\d-]{8,14}$/;
export function readPairs(text) {
  const pairs = []; const skipped = []; const seen = new Map();
  let headerDone = false;
  String(text ?? '').split(/\r?\n/).forEach((line, i) => {
    const cells = line.split(/[,\t;|]+|\s+/).map(tidy).filter(Boolean);
    if (!cells.length) return;
    const ndcs = cells.filter((c) => NDCISH.test(c));
    if (!headerDone && !ndcs.length && pairs.length === 0 && skipped.length === 0) { headerDone = true; return; }
    headerDone = true;
    const n = i + 1;
    const odd = cells.find((c) => !NDCISH.test(c));
    if (ndcs.length < 2) { skipped.push(`line ${n}: ${odd ? `"${odd}" is not an NDC` : 'only one NDC'}`); return; }
    if (sameProduct(ndcs[0], ndcs[1])) { skipped.push(`line ${n}: the same product on both sides`); return; }
    const twin = [...seen.entries()].find(([[c, b]]) => sameProduct(c, ndcs[0]) && sameProduct(b, ndcs[1]));
    if (twin) { skipped.push(`line ${n}: repeats line ${twin[1]}`); return; }
    seen.set([ndcs[0], ndcs[1]], n);
    pairs.push([ndcs[0], ndcs[1]]);
  });
  return { pairs, skipped };
}

function resultCard(result, ...parts) {
  return h('article', { class: 'ws-result', 'data-qa': 'result' },
    h('div', { class: 'ws-result-head' }, h('h3', { class: 'ws-result-title' }, h('code', {}, result.tool)), qaHash(result), qaCall(result)),
    ...parts, howAnswered(result));
}

function dateField(id, label, hint) {
  const input = h('input', { type: 'date', id, 'aria-describedby': `${id}-hint` });
  return { input, el: h('div', { class: 'field field-date' }, h('label', { for: id }, label), input, h('span', { class: 'hint', id: `${id}-hint` }, hint)) };
}

function download(name, text) {
  const a = h('a', { href: URL.createObjectURL(new Blob([text], { type: 'text/csv' })), download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const csvCell = (v) => { const s = v === null || v === undefined ? '' : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };

// ---------- Backup list

const SAMPLE = 'current_ndc,backup_ndc\n14537-967,0942-0641\n14537-820,43203-852\n0942-0641,14537-967';

export function mountBackupList(root) {
  const ta = h('textarea', { id: 'bl-pairs', spellcheck: 'false', rows: 6, 'aria-describedby': 'bl-hint' }, SAMPLE);
  const file = h('input', { type: 'file', id: 'bl-file', accept: '.csv,.tsv,.txt,text/csv' });
  const date = dateField('bl-date', 'Labels in force on', 'Empty means today.');
  const run = h('button', { type: 'button', class: 'btn' }, 'Check every pair');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  root.replaceChildren(
    h('div', { class: 'surface tool-surface' },
      h('div', { class: 'bl-form' },
        h('div', { class: 'field' }, h('label', { for: 'bl-pairs' }, 'Pairs: the product you buy now, then its backup'), ta,
          h('span', { class: 'hint', id: 'bl-hint' }, 'One pair per line, NDCs separated by a comma or a tab. A header row is fine. Up to 500 pairs.')),
        date.el),
      h('div', { class: 'row-actions' }, run, h('label', { class: 'file-label', for: 'bl-file' }, 'Or load a CSV file ', file))),
    out);
  file.addEventListener('change', async () => { if (file.files[0]) ta.value = await file.files[0].text(); });
  run.addEventListener('click', async () => {
    const { pairs, skipped } = readPairs(ta.value);
    const badD = badDate(date.input);
    if (badD) { out.replaceChildren(note(badD)); return; }
    if (!pairs.length) {
      out.replaceChildren(note(`No pairs to check. Each line needs two NDCs, the product you buy now and its backup, like 14537-820,43203-852.${skipped.length ? ` Skipped ${skipped.join('; ')}.` : ''}`));
      return;
    }
    if (pairs.length > 500) { out.replaceChildren(note(`That is ${pairs.length} pairs. One check takes up to 500; split the list and run it in parts.`)); return; }
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'muted working' }, `Checking ${plural(pairs.length, 'pair')} in your browser...`));
    try {
      const r = await runTool('check_backup_list', { pairs, on_date: date.input.value || null });
      const byPair = new Map();
      for (const row of r.rows) { if (!byPair.has(row.pair)) byPair.set(row.pair, []); byPair.get(row.pair).push(row); }
      const summary = [...byPair.entries()].sort((a, b) => a[0] - b[0]).map(([pair, rows]) => {
        const f = rows[0];
        const both = rows.find((x) => x.side === 'both' && x.nodes?.length);
        const mid = both?.nodes?.[Math.floor(both.nodes.length / 2)];
        return {
          pair, rows, current_ndc: f.current_ndc ?? f.current_input, current_labeler: f.current_labeler ?? '',
          candidate_ndc: f.candidate_ndc ?? f.candidate_input, candidate_labeler: f.candidate_labeler ?? '',
          verdict: r.verdicts?.[pair] ?? f.verdict,
          shared: mid ? `${mid.name}${/^[SR]\d{9}$/.test(mid.key) ? ` (DUNS ${mid.key.slice(1)})` : ''}` : '',
        };
      });
      const missing = [...new Set(r.rows.filter((x) => x.fact === 'NOT_FOUND').map((x) => (x.side === 'candidate' ? x.candidate_input : x.current_input)))];
      const dn = await dateNote(r.args.on_date);
      const counts = {};
      for (const s of summary) counts[s.verdict] = (counts[s.verdict] ?? 0) + 1;
      const risky = (counts.SAME_PLANT ?? 0) + (counts.SAME_REGISTRANT ?? 0);
      const table = h('table', { class: 'rows' },
        h('caption', {}, `${plural(summary.length, 'pair')} checked`),
        h('thead', {}, h('tr', {}, ...['#', 'Current', 'Backup', 'Verdict', 'Shared plant or registrant', ''].map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, ...summary.map((s) => {
          const draw = h('button', { type: 'button', class: 'btn-quiet copy' }, 'Draw it');
          draw.addEventListener('click', () => app.openExplorer({
            tool: 'check_backup', args: { current_ndc: s.current_ndc, candidate_ndc: s.candidate_ndc, on_date: r.args.on_date },
            rows: s.rows, verdict: s.verdict, note: VERDICTS[s.verdict]?.says,
          }));
          return h('tr', {},
            h('td', {}, String(s.pair + 1)),
            h('td', {}, h('span', { class: 'mono' }, s.current_ndc), h('br'), h('span', { class: 'small' }, s.current_labeler)),
            h('td', {}, h('span', { class: 'mono' }, s.candidate_ndc), h('br'), h('span', { class: 'small' }, s.candidate_labeler)),
            h('td', {}, verdictChip(s.verdict)),
            h('td', {}, s.shared),
            h('td', {}, draw));
        })));
      const dl = h('button', { type: 'button', class: 'btn-quiet' }, 'Download the verdicts as CSV');
      dl.addEventListener('click', () => {
        const cols = ['pair', 'current_ndc', 'current_labeler', 'candidate_ndc', 'candidate_labeler', 'verdict', 'shared'];
        download('backup-check.csv', [cols.join(','), ...summary.map((s) => cols.map((c) => csvCell(c === 'pair' ? s.pair + 1 : s[c])).join(','))].join('\n'));
      });
      out.replaceChildren(resultCard(r,
        h('p', { class: 'lead-fact' }, risky
          ? `${plural(risky, 'backup')} of ${summary.length} would go down with the product it backs up: the two labels share a plant or a registrant.`
          : `None of the ${summary.length} backups shares a plant or a registrant with the product it backs up.`),
        h('div', { class: 'tally' }, ...Object.keys(VERDICTS).filter((v) => counts[v]).map((v) => h('span', {}, h('b', {}, String(counts[v])), verdictChip(v)))),
        skipped.length ? note(`Skipped ${skipped.join('; ')}.`) : '',
        missing.length ? note(`Not in the store: ${missing.join(', ')}. The store holds injectable products only; check those numbers.`) : '',
        dn ? note(dn) : '',
        h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Verdict for each pair' }, table),
        h('div', { class: 'row-actions' }, dl)));
    } catch (err) {
      out.replaceChildren(note(explain(err)));
    } finally {
      run.disabled = false;
    }
  });
}

// ---------- Plants you can't lose

export async function mountPlants(root) {
  const date = dateField('pl-date', 'Labels in force on', 'Empty means today.');
  const run = h('button', { type: 'button', class: 'btn' }, 'Show the list');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  root.replaceChildren(h('div', { class: 'surface tool-surface' }, h('div', { class: 'inline-form' }, date.el, run)), out);
  async function go() {
    const badD = badDate(date.input);
    if (badD) { out.replaceChildren(note(badD)); return; }
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'muted working' }, 'Running plants_you_cant_lose in your browser...'));
    try {
      const r = await runTool('plants_you_cant_lose', { on_date: date.input.value || null, limit: 50 });
      const dn = await dateNote(r.args.on_date);
      const top = r.rows[0];
      const table = h('table', { class: 'rows' },
        h('caption', {}, 'Drugs with one named plant, most labelers first'),
        h('thead', {}, h('tr', {}, ...['Drug', 'Labelers', 'Products', 'The one plant', 'Drugs it is the only plant for', ''].map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, ...r.rows.map((x) => {
          const off = h('button', { type: 'button', class: 'btn-quiet copy' }, 'Take it offline');
          off.addEventListener('click', async () => {
            const mod = await app.select('offline');
            mod?.prefill(x.site_duns, r.args.on_date);
          });
          return h('tr', {},
            h('td', {}, x.drug),
            h('td', { class: 'num-cell' }, String(x.labelers)),
            h('td', { class: 'num-cell' }, String(x.products)),
            h('td', {}, x.site_name, h('br'), h('span', { class: 'mono small' }, `DUNS ${x.site_duns}`)),
            h('td', { class: 'num-cell' }, String(x.plant_drugs)),
            h('td', {}, off));
        })));
      out.replaceChildren(resultCard(r,
        top ? h('p', { class: 'lead-fact' }, `Top of the list on ${r.args.on_date}: ${top.drug}. ${plural(top.labelers, 'labeler')} and ${plural(top.products, 'product')}, and every label that names a plant names ${top.site_name} (DUNS ${top.site_duns}).`) : h('p', {}, 'No drug on that date has a single named plant.'),
        dn ? note(dn) : '',
        h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'Plants you can\'t lose' }, table)));
    } catch (err) {
      out.replaceChildren(note(explain(err)));
    } finally {
      run.disabled = false;
    }
  }
  run.addEventListener('click', go);
  await app.ready;
  go();
}

// ---------- Take a plant offline

export function mountOffline(root) {
  const plant = h('input', { type: 'text', id: 'off-duns', inputmode: 'numeric', value: '059140764', 'aria-describedby': 'off-hint', autocomplete: 'off' });
  const date = dateField('off-date', 'On', 'Which labels are in force. Empty means today.');
  const run = h('button', { type: 'button', class: 'btn' }, 'Take it offline');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  root.replaceChildren(
    h('div', { class: 'surface tool-surface' }, h('div', { class: 'inline-form' },
      h('div', { class: 'field' }, h('label', { for: 'off-duns' }, 'Plant DUNS'), plant,
        h('span', { class: 'hint', id: 'off-hint' }, 'Nine digits. 059140764 is Baxter\'s North Cove plant; 093132819 is Hospira\'s Rocky Mount plant.')),
      date.el, run)),
    out);

  async function go() {
    const typed = tidy(plant.value).replace(/[\s-]/g, '');
    if (!typed) { out.replaceChildren(note('Type a plant\'s DUNS number, for example 059140764 for Baxter\'s North Cove plant.')); return; }
    if (!/^\d{1,9}$/.test(typed)) { out.replaceChildren(note(`"${tidy(plant.value)}" is not a DUNS number. A DUNS number is up to nine digits, for example 059140764.`)); return; }
    const duns = typed.padStart(9, '0');
    const badD = badDate(date.input);
    if (badD) { out.replaceChildren(note(badD)); return; }
    const on = date.input.value || null;
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'muted working' }, 'Opening a transaction, marking the plant down, rerunning the checks...'));
    try {
      // "whatif" is the event the engine creates inside the transaction. The same probes run again after the rollback.
      const plantsArgs = { limit: 500, avoid_event: 'whatif', on_date: on };
      const before = await runTool('plants_you_cant_lose', plantsArgs);
      const probes = [{ tool: 'outage_impact', args: { event: 'whatif', on_date: on } }, { tool: 'plants_you_cant_lose', args: plantsArgs }];
      const t0 = performance.now();
      const res = await whatIf({ duns, on_date: on, probes });
      const ms = performance.now() - t0;
      const [impact, plantsDuring] = res.during;
      const [impactAfter, plantsAfter] = res.after;
      const none = impact.rows.filter((x) => x.verdict === 'NONE_FOUND');
      const down = plantsDuring.rows.filter((x) => x.down);
      const name = impact.rows[0]?.site_name ?? plantsDuring.rows.find((x) => x.site_duns === duns)?.site_name ?? `DUNS ${duns}`;
      const restored = res.rolled_back && plantsAfter.rows_sha256 === before.rows_sha256 && impactAfter.rows.length === 0;
      out.replaceChildren(
        h('article', { class: 'ws-result offline-result' },
          h('div', { class: 'ws-result-head' }, h('h3', { class: 'ws-result-title' }, `${name}, DUNS ${duns}, down on ${res.on_date}`),
            h('span', { class: 'small muted' }, `Transaction run and rolled back in ${Math.round(ms)} ms`)),
          h('div', { class: 'broke' },
            h('h4', { class: 'mini-head' }, 'While the plant is down'),
            h('p', {}, `${plural(impact.rows.length, 'product label')} in force name${impact.rows.length === 1 ? 's' : ''} this plant as making the product. `,
              none.length
                ? h('strong', {}, `${plural(none.length, 'product')} ${none.length === 1 ? 'has' : 'have'} no independent source: no product of the same drug, or of one substitute, names a plant that shares nothing with this plant.`)
                : 'Every one of them still has an independent source.'),
            down.length ? h('p', {}, `${plural(down.length, 'drug')} on the plants-you-can't-lose list name${down.length === 1 ? 's' : ''} only this plant: ${down.slice(0, 10).map((x) => x.drug).join(', ')}${down.length > 10 ? ', and more' : ''}.`) : '',
            rowsTable(impact.rows, { caption: 'Each product the plant makes, and the nearest independent source', columns: ['verdict', 'ndc', 'product', 'labeler', 'candidate_ndc', 'candidate_labeler', 'candidate_site_name', 'hops'], limit: 15 }),
            impact.rows.length > 15 ? h('details', { class: 'rows-details' }, h('summary', {}, `All ${impact.rows.length} products`),
              rowsTable(impact.rows, { caption: 'All products', columns: ['verdict', 'ndc', 'product', 'labeler', 'candidate_ndc', 'candidate_labeler', 'candidate_site_name', 'hops'], limit: 500 })) : ''),
          h('div', { class: restored ? 'restored' : 'broke' },
            h('h4', { class: 'mini-head' }, restored ? 'Rolled back, and the outage is gone' : 'The rollback check failed'),
            h('p', {}, restored
              ? `After the rollback, outage_impact for the what-if event finds nothing (0 rows), and plants_you_cant_lose gives the same rows as before the outage: rows_sha256 ${before.rows_sha256.slice(0, 12)}... before and ${plantsAfter.rows_sha256.slice(0, 12)}... after.`
              : `After the rollback the rows differ from before the outage (before ${before.rows_sha256.slice(0, 12)}..., after ${plantsAfter.rows_sha256.slice(0, 12)}..., ${impactAfter.rows.length} rows still hit). That is a bug, and the page says so instead of hiding it.`)),
          howAnswered(impact)));
    } catch (err) {
      out.replaceChildren(note(explain(err)));
    } finally {
      run.disabled = false;
    }
  }
  run.addEventListener('click', go);
  return { prefill(d, on) { plant.value = d; if (on) date.input.value = on; go(); } };
}

// ---------- Check a whole letter or list (check_list)

// Real lists, from docs/sources.md: the 14 product NDCs in Pfizer's Rocky Mount letter (Jan 17 2024,
// hosted by FDA), and the ACD-A labels in the store (section 4).
const LISTS = [
  { id: 'rocky-letter', title: "Pfizer's Rocky Mount letter, 14 NDCs", against: 'event', event: 'rocky-mount-2023',
    source: 'https://www.fda.gov/media/175558/download',
    ndcs: ['00409-1141', '00409-1775', '00409-2344', '00409-3294', '00409-3299', '00409-4092', '00409-4910', '00409-5555', '00409-5820', '00409-6625', '00409-7295', '00409-7391', '00409-9104', '00409-9157'] },
  { id: 'acd-a', title: 'ACD-A labels against Hurricane Helene', against: 'event', event: 'helene-2024',
    ndcs: ['0942-0641', '0942-9001', '14537-820', '43203-852', '23731-6051'] },
];

export function readNdcs(text) {
  const ndcs = []; const skipped = [];
  for (const raw of String(text ?? '').split(/[\n,;\t|]+|\s{2,}/)) {
    const c = tidy(raw);
    if (!c || /^ndc$/i.test(c)) continue;
    if (!NDCISH.test(c.replace(/\s+/g, ''))) { skipped.push(`"${c}" is not an NDC`); continue; }
    const v = c.replace(/\s+/g, '');
    const twin = ndcs.find((x) => sameProduct(x, v));
    if (twin) { skipped.push(`${v} repeats ${twin}`); continue; }
    ndcs.push(v);
  }
  return { ndcs, skipped };
}

export function mountWholeList(root) {
  const ta = h('textarea', { id: 'wl-ndcs', spellcheck: 'false', rows: 6, 'aria-describedby': 'wl-hint', 'data-qa': 'list-input' });
  const mode = h('fieldset', { class: 'seg' }, h('legend', { class: 'sr-only' }, 'Check against'),
    h('label', {}, h('input', { type: 'radio', name: 'wl-mode', value: 'event', checked: true }), ' Event'),
    h('label', {}, h('input', { type: 'radio', name: 'wl-mode', value: 'plant' }), ' Plant'),
    h('label', {}, h('input', { type: 'radio', name: 'wl-mode', value: 'date' }), ' Date only'));
  const eventSel = h('select', { id: 'wl-event' }, h('option', { value: 'rocky-mount-2023' }, 'Rocky Mount tornado, 2023-07-19'), h('option', { value: 'helene-2024' }, 'Hurricane Helene, 2024-09-26'));
  const eventField = h('div', { class: 'field' }, h('label', { for: 'wl-event' }, 'Event'), eventSel, h('span', { class: 'hint' }, 'Checked on the event\'s date.'));
  const plant = h('input', { type: 'text', id: 'wl-plant', inputmode: 'numeric', autocomplete: 'off', placeholder: '093132819' });
  const plantField = h('div', { class: 'field', hidden: true }, h('label', { for: 'wl-plant' }, 'Plant DUNS'), plant, h('span', { class: 'hint' }, 'Nine digits.'));
  const date = dateField('wl-date', 'Labels in force on', 'Empty means today, or the event\'s date.');
  const run = h('button', { type: 'button', class: 'btn', 'data-qa': 'list-run' }, 'Check the list');
  const out = h('div', { class: 'out', 'aria-live': 'polite' });
  const chips = LISTS.map((l) => {
    const b = h('button', { type: 'button', class: 'preset', 'aria-pressed': 'false', 'data-qa': 'list-preset', 'data-preset': l.id }, l.title);
    b.addEventListener('click', () => {
      for (const c of chips) c.setAttribute('aria-pressed', String(c === b));
      ta.value = l.ndcs.join('\n');
      mode.querySelector(`input[value="${l.against}"]`).checked = true;
      if (l.event) eventSel.value = l.event;
      date.input.value = '';
      sync(); go(l);
    });
    return b;
  });
  const modeVal = () => mode.querySelector('input:checked').value;
  function sync() { eventField.hidden = modeVal() !== 'event'; plantField.hidden = modeVal() !== 'plant'; }
  mode.addEventListener('change', sync);

  root.replaceChildren(
    h('div', { class: 'surface check-surface' },
      h('div', { class: 'wl-form' },
        h('div', { class: 'field' }, h('label', { for: 'wl-ndcs' }, 'NDCs, one per line or separated by commas'), ta,
          h('span', { class: 'hint', id: 'wl-hint' }, 'Any common form: 0409-1141, 00409-1141-01, 0409114101. Up to 50 in one check.')),
        h('div', { class: 'wl-side' }, mode, eventField, plantField, date.el, run)),
      h('div', { class: 'presets', role: 'group', 'aria-label': 'Real lists' }, h('span', { class: 'presets-label', 'aria-hidden': 'true' }, 'Try'), ...chips)),
    out);

  async function go(preset = null) {
    const { ndcs, skipped } = readNdcs(ta.value);
    const badD = badDate(date.input);
    if (badD) { out.replaceChildren(note(badD)); return; }
    if (!ndcs.length) { out.replaceChildren(note(`Paste at least one NDC, for example 0409-1141.${skipped.length ? ` Skipped ${skipped.join('; ')}.` : ''}`)); return; }
    if (ndcs.length > 50) { out.replaceChildren(note(`That is ${ndcs.length} NDCs. One check takes up to 50; split the list and run it in parts.`)); return; }
    const args = { ndcs, on_date: date.input.value || null };
    if (modeVal() === 'event') args.event = eventSel.value;
    if (modeVal() === 'plant') {
      const d = tidy(plant.value).replace(/[\s-]/g, '');
      if (!/^\d{1,9}$/.test(d)) { out.replaceChildren(note('Type the plant\'s DUNS number, up to nine digits, for example 093132819.')); plant.focus(); return; }
      args.plant = d.padStart(9, '0');
    }
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'working' }, `Checking ${plural(ndcs.length, 'product')}...`));
    try {
      const r = await runTool('check_list', args);
      const against = r.args.event || r.args.plant;
      const counts = {};
      for (const x of r.rows) { const k = against ? x.exposure : x.status; counts[k] = (counts[k] ?? 0) + 1; }
      const exposed = r.rows.filter((x) => ['SAME_PLANT', 'SAME_REGISTRANT'].includes(x.exposure)).length;
      const onDate = longDate(r.rows[0]?.on_date ?? r.args.on_date);
      const lead = against
        ? `${plural(exposed, 'product')} of ${r.rows.length} ${exposed === 1 ? 'has a label' : 'have labels'} in force on ${onDate} that ${exposed === 1 ? 'names' : 'name'} ${r.args.event ? 'the plant the event hit' : `the plant with DUNS ${r.args.plant}`}, or a plant with the same registrant.`
        : `${r.rows.length} products checked against the labels in force on ${onDate}.`;
      const table = h('table', { class: 'rows' },
        h('caption', {}, 'One row for each product'),
        h('thead', {}, h('tr', {}, ...['#', 'NDC', 'Product', 'Labeler', against ? 'Depends on it?' : 'Label', 'Plants its label names', ''].map((c) => h('th', { scope: 'col' }, c)))),
        h('tbody', {}, ...r.rows.map((x) => {
          const draw = x.plants?.length ? h('button', { type: 'button', class: 'btn-quiet copy' }, 'Draw it') : '';
          if (draw) draw.addEventListener('click', () => app.openExplorer({
            tool: 'who_makes', args: { ndc: x.ndc, on_date: x.on_date },
            rows: x.plants.map((p) => ({ ndc: x.ndc, product: x.name, labeler: x.labeler, site_duns: p.duns, site_name: p.name, registrant: p.registrant })),
          }));
          return h('tr', {},
            h('td', {}, String(x.line)),
            h('td', { class: 'mono' }, x.ndc ?? x.input),
            h('td', {}, x.name ?? ''),
            h('td', {}, x.labeler ?? ''),
            h('td', {}, against ? verdictChip(x.exposure) : (x.status === 'NAMED' ? 'In force' : x.status === 'NOT_FOUND' ? 'Not in the store' : x.status === 'NO_LABEL_IN_FORCE' ? 'No label in force' : 'Names no plant')),
            h('td', {}, (x.plants ?? []).map((p) => `${p.name} (${p.duns})`).join('; ') || (x.status === 'NAMED' ? '' : '')),
            h('td', {}, draw));
        })));
      const missing = r.rows.filter((x) => x.status === 'NOT_FOUND').map((x) => x.input);
      const dl = h('button', { type: 'button', class: 'btn-secondary' }, 'Download as CSV');
      dl.addEventListener('click', () => {
        const cols = ['line', 'input', 'ndc', 'name', 'labeler', 'labeler_duns', 'on_date', 'status', 'exposure', 'plants'];
        download('list-check.csv', [cols.join(','), ...r.rows.map((x) => cols.map((c) => csvCell(c === 'plants' ? (x.plants ?? []).map((p) => `${p.name} ${p.duns}`).join('; ') : x[c])).join(','))].join('\n'));
      });
      out.replaceChildren(resultCard(r,
        preset?.source ? h('p', { class: 'note' }, 'The NDCs are the 14 product codes in ', h('a', { href: preset.source }, 'Pfizer\'s letter of January 17, 2024'), ', as listed in docs/sources.md.') : '',
        h('p', { class: 'lead-fact' }, lead),
        h('div', { class: 'tally' }, ...Object.keys(counts).map((v) => h('span', {}, h('b', {}, String(counts[v])), against ? verdictChip(v) : v.toLowerCase().replace(/_/g, ' ')))),
        skipped.length ? note(`Skipped ${skipped.join('; ')}.`) : '',
        missing.length ? note(`Not in the store: ${missing.join(', ')}. The store holds injectable products only; check those numbers.`) : '',
        h('div', { class: 'table-wrap', tabindex: '0', role: 'region', 'aria-label': 'One row for each product' }, table),
        h('div', { class: 'row-actions' }, dl)));
    } catch (err) {
      out.replaceChildren(note(explain(err)));
    } finally {
      run.disabled = false;
    }
  }
  run.addEventListener('click', () => { for (const c of chips) c.setAttribute('aria-pressed', 'false'); go(); });
  app.ready.then(() => chips[0].click());
}
