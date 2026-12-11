// The buyer's three checks: plants you can't lose, the backup list audit,
// and a what-if outage that runs inside a transaction and is rolled back.

import { runTool, whatIf, liveHashOf } from './engine.js';
import { h, rowsTable, verdictChip, hashBadge, hashStateFor, VERDICTS } from './ui.js';
import { pathFigure, toChains } from './path-diagram.js';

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

const SAMPLE_LIST = 'current_ndc,backup_ndc\n14537-967,0942-0641\n14537-820,43203-852\n0942-0641,14537-967';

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
      // One summary row per pair; the full path rows stay in the details.
      const byPair = new Map();
      for (const row of r.rows) if (!byPair.has(row.pair)) byPair.set(row.pair, []), byPair.get(row.pair).push(row); else byPair.get(row.pair).push(row);
      const summary = [...byPair.entries()].sort((x, y) => x[0] - y[0]).map(([pair, rows]) => {
        const f = rows[0];
        const sharedRow = rows.find((x) => x.side === 'both');
        const mid = sharedRow?.nodes?.[Math.floor(sharedRow.nodes.length / 2)];
        return {
          pair: pair + 1, current_ndc: f.current_ndc ?? f.current_input, current_labeler: f.current_labeler, candidate_ndc: f.candidate_ndc ?? f.candidate_input,
          candidate_labeler: f.candidate_labeler, verdict: r.verdicts?.[pair] ?? f.verdict, shared: mid ? `${mid.name}${/^[SR]\d{9}$/.test(mid.key) ? ` (DUNS ${mid.key.slice(1)})` : ''}` : '',
        };
      });
      const counts = {};
      for (const row of summary) counts[row.verdict] = (counts[row.verdict] ?? 0) + 1;
      const cols = ['pair', 'current_ndc', 'current_labeler', 'candidate_ndc', 'candidate_labeler', 'verdict', 'shared'];
      const dl = h('button', { type: 'button', class: 'btn-quiet' }, 'Download as CSV');
      dl.addEventListener('click', () => {
        const blob = new Blob([toCsv(summary, cols)], { type: 'text/csv' });
        const a = h('a', { href: URL.createObjectURL(blob), download: 'backup-check.csv' });
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      });
      const paths = [...byPair.entries()].slice(0, 20).map(([pair, rows]) => {
        const g = toChains({ rows, verdict: r.verdicts?.[pair] });
        return h('div', { class: 'kept' }, h('p', { class: 'small' }, `Pair ${pair + 1}: `, verdictChip(r.verdicts?.[pair] ?? rows[0].verdict)), pathFigure(g, { label: `Path for pair ${pair + 1}` }));
      });
      out.replaceChildren(
        h('div', { class: 'tally' }, ...Object.keys(VERDICTS).filter((v) => counts[v]).map((v) => h('span', {}, h('b', {}, String(counts[v])), verdictChip(v)))),
        bad.length ? h('p', { class: 'note' }, `Skipped line${bad.length === 1 ? '' : 's'} ${bad.join(', ')}: not two NDCs.`) : '',
        rowsTable(summary, { caption: `${summary.length} pair${summary.length === 1 ? '' : 's'} checked`, columns: cols }),
        h('details', { class: 'rows-details' }, h('summary', {}, 'The path behind each verdict'), ...paths),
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
      // "whatif" is the id of the event the engine creates inside the transaction. After the
      // rollback the same probes run again, when that event no longer exists.
      const probes = [
        { tool: 'outage_impact', args: { event: 'whatif' } },
        { tool: 'plants_you_cant_lose', args: { limit: 50, avoid_event: 'whatif' } },
      ];
      const before = await runTool('plants_you_cant_lose', { limit: 50, avoid_event: 'whatif' });
      const res = await whatIf({ duns, probes });
      const [impact, cant] = res.during;
      const plantName = cant.rows.find((x) => x.site_duns === duns)?.site_name ?? `DUNS ${duns}`;
      const none = impact.rows.filter((x) => x.verdict === 'NONE_FOUND');
      const found = impact.rows.filter((x) => x.verdict === 'FOUND');
      const single = cant.rows.filter((x) => x.down || x.site_duns === duns);
      const same = res.rolled_back && res.after[1]?.rows_sha256 === before.rows_sha256;

      out.replaceChildren(
        h('p', {}, h('strong', {}, plantName), ` is named as the factory on ${impact.rows.length} product label${impact.rows.length === 1 ? '' : 's'} in the graph.`),
        h('div', { class: 'broke' },
          h('h4', { class: 'mini-head' }, 'With the plant down'),
          h('p', {}, none.length
            ? `${none.length} of those ${impact.rows.length} products have no independent source on any label: no product of the same drug, or of one substitute, names a factory that shares nothing with this plant.`
            : `Every one of the ${impact.rows.length} products still has an independent source.`),
          single.length ? h('p', {}, `${single.length} drug${single.length === 1 ? '' : 's'} on the plants-you-can't-lose list name only this factory: ${single.slice(0, 8).map((x) => x.drug).join(', ')}${single.length > 8 ? ', and more' : ''}.`) : '',
          rowsTable(impact.rows, { caption: 'Each product the plant makes, and where else to get it', columns: ['verdict', 'ndc', 'product', 'labeler', 'candidate_ndc', 'candidate_labeler', 'candidate_site_name'], limit: 60 })),
        h('div', { class: same ? 'restored' : 'broke' },
          h('h4', { class: 'mini-head' }, res.rolled_back ? 'Rolled back' : 'Not rolled back'),
          h('p', {}, same
            ? 'The transaction was rolled back. plants_you_cant_lose gives the same rows as before the outage, hash for hash.'
            : 'After the rollback the rows differ from before the outage. That is a bug, and the page says so instead of hiding it.')),
        h('p', { class: 'small muted' }, `${found.length} products have a source elsewhere. Rows come from outage_impact and plants_you_cant_lose, run inside the transaction.`),
      );
    } catch (err) {
      out.replaceChildren(h('p', { class: 'unknown-note' }, `The what-if failed: ${err.message}`));
    } finally {
      run.disabled = false;
    }
  });
}
