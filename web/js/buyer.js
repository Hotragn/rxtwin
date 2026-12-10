// The buyer's three checks: plants you can't lose, the backup list audit,
// and a what-if outage that runs inside a transaction and is rolled back.

import { runTool, whatIf, liveHashOf } from './engine.js';
import { h, rowsTable, verdictChip, hashBadge, hashStateFor, VERDICTS } from './ui.js';
import { pathFigure, toGraph } from './path-diagram.js';

// ---------- Plants you can't lose

export async function mountCantLose(root) {
  root.replaceChildren(h('p', { class: 'muted' }, 'Running plants_you_cant_lose in your browser...'));
  const r = await runTool('plants_you_cant_lose', { limit: 25 });
  const top = r.rows[0];
  const lead = top
    ? h('p', { class: 'lead-fact' }, `Top of the list: ${top.drug}. `, `${top.labelers} labeler${top.labelers === 1 ? '' : 's'} and ${top.products} product${top.products === 1 ? '' : 's'}, and every label that names a factory names ${top.site_name} (DUNS ${top.site_duns}).`)
    : null;
  root.replaceChildren(
    h('div', { class: 'card-head bare' }, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms })),
    lead ?? '',
    rowsTable(r.rows, { caption: 'Drugs with one named factory, most labelers first', columns: ['drug', 'labelers', 'products', 'site_name', 'site_duns'], limit: 25 }),
    r.note ? h('p', { class: 'note' }, r.note) : '',
  );
  return r;
}

// ---------- Check your backup list

const SAMPLE_LIST = 'current_ndc,backup_ndc\n14537-967,0942-0641\n43203-852,14537-820\n0942-0641,14537-967';

export function parsePairs(text) {
  const pairs = []; const bad = [];
  const ndc = /^\d{4,5}-\d{3,4}(-\d{1,2})?$/;
  text.split(/\r?\n/).forEach((line, i) => {
    const cells = line.split(/[,\t;]|\s{2,}/).map((c) => c.trim().replace(/^"|"$/g, '')).filter(Boolean);
    if (!cells.length) return;
    if (i === 0 && !ndc.test(cells[0])) return; // header row
    if (cells.length < 2 || !ndc.test(cells[0]) || !ndc.test(cells[1])) { bad.push(i + 1); return; }
    // Product NDC only: drop a package segment if one was pasted.
    const prod = (s) => s.split('-').slice(0, 2).join('-');
    pairs.push([prod(cells[0]), prod(cells[1])]);
  });
  return { pairs, bad };
}

function toCsv(rows, cols) {
  const esc = (v) => { const s = v === null || v === undefined ? '' : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n');
}

export function mountBackupList(root) {
  const ta = h('textarea', { id: 'pairs', spellcheck: 'false', 'aria-describedby': 'pairs-hint' }, SAMPLE_LIST);
  const file = h('input', { type: 'file', id: 'pairs-file', accept: '.csv,.tsv,.txt,text/csv' });
  const run = h('button', { type: 'button', class: 'btn' }, 'Check every pair');
  const out = h('div', { 'aria-live': 'polite' });
  root.replaceChildren(
    h('div', { class: 'field' }, h('label', { for: 'pairs' }, 'Pairs: current product NDC, then the backup NDC'), ta,
      h('span', { class: 'hint', id: 'pairs-hint' }, 'One pair per line. A header row is fine. The list stays in this tab: nothing is uploaded.')),
    h('div', { class: 'row-actions' }, run, h('label', { class: 'file-label', for: 'pairs-file' }, 'Or load a CSV file', file)),
    out);
  file.addEventListener('change', async () => { if (file.files[0]) ta.value = await file.files[0].text(); });
  run.addEventListener('click', async () => {
    const { pairs, bad } = parsePairs(ta.value);
    if (!pairs.length) { out.replaceChildren(h('p', { class: 'note' }, 'No pairs found. Each line needs two NDCs, like 0942-0641,14537-967.')); return; }
    run.disabled = true;
    try {
      const r = await runTool('check_backup_list', { pairs });
      const counts = {};
      for (const row of r.rows) counts[row.verdict] = (counts[row.verdict] ?? 0) + 1;
      const cols = Object.keys(r.rows[0] ?? {}).filter((c) => !c.startsWith('_') && typeof r.rows[0][c] !== 'object');
      const dl = h('button', { type: 'button', class: 'btn-quiet' }, 'Download as CSV');
      dl.addEventListener('click', () => {
        const blob = new Blob([toCsv(r.rows, cols)], { type: 'text/csv' });
        const a = h('a', { href: URL.createObjectURL(blob), download: 'backup-check.csv' });
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      });
      out.replaceChildren(
        h('div', { class: 'tally' }, ...Object.keys(VERDICTS).filter((v) => counts[v]).map((v) => h('span', {}, h('b', {}, String(counts[v])), verdictChip(v)))),
        bad.length ? h('p', { class: 'note' }, `Skipped line${bad.length === 1 ? '' : 's'} ${bad.join(', ')}: not two NDCs.`) : '',
        rowsTable(r.rows, { caption: `${r.rows.length} pairs checked`, columns: cols }),
        h('div', { class: 'row-actions' }, dl, hashBadge(hashStateFor(r, null), { live: liveHashOf(r), ms: r._page?.ms })),
      );
    } catch (err) {
      out.replaceChildren(h('p', { class: 'unknown-note' }, `The check failed: ${err.message}`));
    } finally {
      run.disabled = false;
    }
  });
}

// ---------- Take a plant offline

export function mountOffline(root, { plants = [] } = {}) {
  const listId = 'offline-plants';
  const input = h('input', { type: 'text', id: 'offline-plant', list: listId, value: '059140764', 'aria-describedby': 'offline-hint' });
  const dl = h('datalist', { id: listId }, ...plants.map((p) => h('option', { value: p.duns }, p.name)));
  const run = h('button', { type: 'button', class: 'btn' }, 'Take it offline');
  const out = h('div', { 'aria-live': 'polite' });
  root.replaceChildren(
    h('div', { class: 'offline-form' },
      h('div', { class: 'field' }, h('label', { for: 'offline-plant' }, 'Factory DUNS'), input, dl,
        h('span', { class: 'hint', id: 'offline-hint' }, 'Nine digits. Suggestions come from the plants you can\'t lose list.')),
      run),
    out);

  run.addEventListener('click', async () => {
    const duns = input.value.trim();
    if (!/^\d{9}$/.test(duns)) { out.replaceChildren(h('p', { class: 'note' }, 'A DUNS number has nine digits, leading zeros included.')); return; }
    run.disabled = true;
    out.replaceChildren(h('p', { class: 'muted' }, 'Opening a transaction and marking the plant down...'));
    try {
      const exposure = await runTool('plant_exposure', { duns_or_name: duns });
      const seen = new Set();
      const hit = exposure.rows.filter((r) => { const k = r.drug_id ?? r.product; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 12);
      // "$whatif" is replaced by the engine with the id of the event it creates inside the transaction.
      const probes = [
        { tool: 'plants_you_cant_lose', args: { limit: 25, avoid_event: '$whatif' } },
        ...hit.map((r) => ({ tool: 'nearest_independent_source', args: { ndc: r.ndc, avoid_event: '$whatif' } })),
      ];
      const before = [];
      for (const p of probes) before.push(await runTool(p.tool, { ...p.args, avoid_event: undefined }));
      const res = await whatIf({ duns, probes });
      const plantName = exposure.rows[0]?.site_name ?? `DUNS ${duns}`;

      const lost = res.during.slice(1).map((d, i) => ({ product: hit[i], r: d })).filter((x) => !x.r.rows.length);
      const kept = res.during.slice(1).map((d, i) => ({ product: hit[i], r: d })).filter((x) => x.r.rows.length);
      const single = (res.during[0].rows ?? []).filter((r) => r.site_duns === duns);

      // Rolled back: every probe must give the same rows as before the outage.
      const beforeHashes = before.map((b) => liveHashOf(b));
      const afterHashes = await Promise.all(res.after.map(async (a) => a.rows_sha256));
      const same = afterHashes.every((x, i) => x === (before[i].rows_sha256 ?? beforeHashes[i]));

      out.replaceChildren(
        h('p', {}, h('strong', {}, plantName), ` is named as the factory on ${exposure.rows.length} product label${exposure.rows.length === 1 ? '' : 's'} in the graph.`),
        h('div', { class: 'broke' },
          h('h4', { class: 'mini-head' }, 'With the plant down'),
          single.length
            ? h('p', {}, `${single.length} drug${single.length === 1 ? '' : 's'} on the plants-you-can't-lose list name only this factory: ${single.map((s) => s.drug).join(', ')}.`)
            : h('p', {}, 'No drug on the plants-you-can\'t-lose list names only this factory.'),
          lost.length
            ? h('p', {}, `${lost.length} of the ${hit.length} products checked have no independent source on any label: `, lost.map((x) => `${x.product.product} (${x.product.ndc})`).join(', '), '.')
            : h('p', {}, `All ${hit.length} products checked still have an independent source.`),
          kept.length ? h('details', { class: 'rows-details' }, h('summary', {}, 'Where each product could come from instead'),
            ...kept.map((x) => h('div', { class: 'kept' }, h('p', { class: 'small' }, `${x.product.product} (${x.product.ndc})`), pathFigure(toGraph(x.r), { label: `Independent source for ${x.product.ndc}` })))) : ''),
        h('div', { class: same ? 'restored' : 'broke' },
          h('h4', { class: 'mini-head' }, res.rolled_back ? 'Rolled back' : 'Not rolled back'),
          h('p', {}, same
            ? `The transaction was rolled back. All ${probes.length} checks give the same rows as before the outage, hash for hash.`
            : 'After the rollback, some checks differ from before the outage. That is a bug: please report it.')),
      );
    } catch (err) {
      out.replaceChildren(h('p', { class: 'unknown-note' }, `The what-if failed: ${err.message}`));
    } finally {
      run.disabled = false;
    }
  });
}
