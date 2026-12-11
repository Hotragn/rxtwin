// What the page says about an input before or after a tool runs: a short, plain sentence that says
// what to type instead. The engine's own normaliser (web/wasm/tools.js) still decides what an NDC is.

import { ndcCandidates, localToday } from '../../wasm/tools.js';
import { cypher } from './cypher-door.js';
import { app } from './state.js';

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const longDate = (iso) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  return m ? `${MONTHS[Number(m[2]) - 1]} ${Number(m[3])}, ${m[1]}` : String(iso);
};

// Pasted text often brings a trailing comma, quotes or a semicolon with it.
export const tidy = (text) => String(text ?? '').replace(/^[\s,;"']+|[\s,;"']+$/g, '');

export function sameProduct(a, b) {
  if (!a || !b) return false;
  const x = ndcCandidates(tidy(a));
  return ndcCandidates(tidy(b)).some((n) => x.includes(n));
}

// The first and last label version dates in the store, read from the graph once.
let span;
export function labelSpan() {
  span ??= app.ready.then(() => cypher('MATCH ()-[m:MADE_AT|OTHER_OP]->() RETURN toString(min(m.from)) AS first, toString(max(m.from)) AS last'))
    .then((r) => r.rows?.[0] ?? null).catch(() => null);
  return span;
}

// A date input whose text is not a real date gives value '' and validity.badInput.
export function badDate(input) {
  return input?.validity?.badInput
    ? 'That is not a real calendar date. Pick one from the calendar, or type it as YYYY-MM-DD, for example 2024-09-26.'
    : null;
}

// What the store can and cannot answer for a date: one sentence, or null when there is nothing to add.
export async function dateNote(iso) {
  if (!iso) return null;
  const today = localToday();
  if (iso > today) {
    return `${longDate(iso)} is in the future. The store only knows the labels in force when it was built, so this answers with today's labels; a label that changes later will not show.`;
  }
  const s = await labelSpan();
  if (s?.first && iso < s.first) {
    return `The earliest label version in the store took effect on ${longDate(s.first)}. On ${longDate(iso)} no label in the store was in force, so a check comes back UNKNOWN.`;
  }
  return null;
}

const FRIENDLY = {
  current_ndc: 'the product you buy now', candidate_ndc: 'the backup', ndc: 'the product', text: 'a name or an NDC',
  pairs: 'the list', duns: 'the plant DUNS', event: 'the event', on_date: 'the date',
};

// The engine's input errors, said plainly.
export function explain(err) {
  const msg = String(err?.message ?? err);
  let m;
  if ((m = /^(\w+) is required/.exec(msg))) return `Fill in ${FRIENDLY[m[1]] ?? m[1]} first.`;
  if ((m = /date must be YYYY-MM-DD, got "(.*)"/.exec(msg))) return `"${m[1]}" is not a real date. Write it as YYYY-MM-DD, for example 2024-09-26.`;
  if ((m = /^at most (\d+) pairs/.exec(msg))) return `That is more than ${m[1]} pairs, the most one check takes. Split the list and run it in parts.`;
  if ((m = /^no plant with DUNS (\d+)/.exec(msg))) return `No plant with DUNS ${m[1]} is in the store. Check the number, or pick one from "Plants you can't lose".`;
  return `The page could not run this: ${msg}`;
}

// For a NOT_FOUND answer: which input the store did not have, and what to type instead.
export function notFoundNote(result) {
  const row = result?.rows?.find((r) => r.verdict === 'NOT_FOUND' || r.fact === 'NOT_FOUND') ?? result?.rows?.[0] ?? {};
  const a = result?.args ?? {};
  const which = { current: a.current_ndc, candidate: a.candidate_ndc, product: a.ndc }[row.side] ?? a.ndc ?? a.current_ndc ?? a.candidate_ndc;
  const looksLikeNdc = /^[\d\s-]+$/.test(which ?? '');
  return looksLikeNdc
    ? `No product with NDC ${which} is in the store. The store holds injectable products only. Check the number, or type the drug name and pick from the list.`
    : `"${which}" is not an NDC. Type an NDC such as 0942-0641, or a drug or labeler name and pick from the list.`;
}
