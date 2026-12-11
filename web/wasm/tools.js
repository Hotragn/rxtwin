// RxTwin typed tools on Relate WASM. The same normalization, Cypher templates, canonical JSON and
// rows_sha256 as rxtwin/tools.py, so a call gives the same hash in the browser and in Python.
// Pure module: works in a module worker and under Node (tests/wasm).

export class ToolInputError extends Error {}

export function canonicalJson(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(canonicalJson).join(",") + "]";
  const keys = Object.keys(value).sort();
  return "{" + keys.map((k) => JSON.stringify(k) + ":" + canonicalJson(value[k])).join(",") + "}";
}

export async function sha256Hex(text) {
  const bytes = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

export const rowsSha256 = (rows) => sha256Hex(canonicalJson(rows));

export function ndcCandidates(text) {
  const s = String(text).replace(/\s+/g, "").toUpperCase();
  const out = [];
  const add = (labeler, product) => {
    const ndc = `${labeler}-${product}`;
    if (!out.includes(ndc)) out.push(ndc);
  };
  const variants = (labeler, product) => {
    add(labeler, product);
    if (labeler.length === 5 && labeler[0] === "0") add(labeler.slice(1), product);
    if (product.length === 4 && product[0] === "0") add(labeler, product.slice(1));
  };
  const m = s.match(/^(\d{4,5})-(\d{3,4})(?:-\d{1,2})?$/);
  if (m) {
    variants(m[1], m[2]);
  } else if (/^\d{8,11}$/.test(s)) {
    if (s.length === 11) variants(s.slice(0, 5), s.slice(5, 9));
    else if (s.length === 10) {
      add(s.slice(0, 4), s.slice(4, 8));
      add(s.slice(0, 5), s.slice(5, 8));
      add(s.slice(0, 5), s.slice(5, 9));
    } else if (s.length === 9) variants(s.slice(0, 5), s.slice(5, 9));
    else {
      add(s.slice(0, 4), s.slice(4, 8));
      add(s.slice(0, 5), s.slice(5, 8));
    }
  }
  if (s && !out.includes(s)) out.push(s);
  return out;
}

export function localToday() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function isBlank(v) {
  return v === null || v === undefined || (typeof v === "string" && v.trim() === "");
}

function requiredText(value, name) {
  if (isBlank(value)) throw new ToolInputError(`${name} is required`);
  return String(value).trim();
}

function normDate(value, dflt, today) {
  if (isBlank(value)) return dflt === "today" ? today : null;
  const text = String(value).trim();
  if (text.toLowerCase() === "today") return today;
  const m = text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (m) {
    const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
    const dt = new Date(Date.UTC(y, mo - 1, d));
    if (y >= 1 && dt.getUTCFullYear() === y && dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === d) return text;
  }
  throw new ToolInputError(`date must be YYYY-MM-DD, got "${value}"`);
}

export function normalize(spec, tool, args, today) {
  const t = spec.tools[tool] || spec.aliases[tool];
  if (!t) throw new ToolInputError(`unknown tool "${tool}"`);
  today = today || localToday();
  args = { ...(args || {}) };
  const unknown = Object.keys(args).filter((k) => !(k in t.params)).sort();
  if (unknown.length) throw new ToolInputError(`unknown argument(s) for ${tool}: ${unknown.join(", ")}`);
  const shown = {};
  const params = { today };
  for (const [name, p] of Object.entries(t.params)) {
    const value = args[name] === undefined ? null : args[name];
    if (p.required && isBlank(value)) throw new ToolInputError(`${name} is required`);
    switch (p.kind) {
      case "text": {
        const text = requiredText(value, name).toUpperCase();
        shown[name] = params[name] = text;
        params.ndcs = ndcCandidates(text);
        break;
      }
      case "ndc":
      case "ndc_text": {
        const text = requiredText(value, name).replace(/\s+/g, "").toUpperCase();
        shown[name] = text;
        params[name] = ndcCandidates(text);
        break;
      }
      case "date":
        shown[name] = params[name] = normDate(value, p.default ?? null, today);
        break;
      case "event":
        shown[name] = params[name] = isBlank(value) ? null : String(value).trim().toLowerCase();
        break;
      case "limit": {
        const raw = value === null ? p.default : value;
        let n;
        if (typeof raw === "number" && Number.isInteger(raw)) n = raw;
        else if (typeof raw === "string" && /^\s*\d+\s*$/.test(raw)) n = parseInt(raw, 10);
        else throw new ToolInputError(`${name} must be a whole number`);
        shown[name] = params[name] = Math.max(1, Math.min(n, p.max));
        break;
      }
      case "duns_or_name": {
        const text = requiredText(value, name);
        let digits = text.replace(/[\s-]/g, "");
        if (/^[Ss]\d+$/.test(digits)) digits = digits.slice(1);
        if (/^\d{1,9}$/.test(digits)) {
          const duns = digits.padStart(9, "0");
          shown[name] = duns;
          params.duns = duns;
          params.name = null;
        } else {
          shown[name] = text.toUpperCase();
          params.duns = null;
          params.name = text.toUpperCase();
        }
        break;
      }
      case "pairs": {
        if (!Array.isArray(value) || value.length === 0) throw new ToolInputError("pairs must be a non-empty list of {current, candidate}");
        if (value.length > p.max) throw new ToolInputError(`at most ${p.max} pairs`);
        const pairs = [];
        const shownPairs = [];
        value.forEach((pair, i) => {
          let cur, cand;
          if (Array.isArray(pair) && pair.length === 2) [cur, cand] = pair;
          else if (pair && typeof pair === "object") ({ current: cur, candidate: cand } = pair);
          else throw new ToolInputError(`pair ${i} must be {current, candidate} or [current, candidate]`);
          cur = requiredText(cur, `pairs[${i}].current`);
          cand = requiredText(cand, `pairs[${i}].candidate`);
          pairs.push({ current: ndcCandidates(cur), candidate: ndcCandidates(cand), current_input: cur, candidate_input: cand });
          shownPairs.push({ current: cur, candidate: cand });
        });
        shown[name] = shownPairs;
        params[name] = pairs;
        break;
      }
      default:
        throw new Error(`unknown parameter kind ${p.kind}`);
    }
  }
  return { shown, params };
}

function resolveAlias(spec, tool, shown, params) {
  const alias = spec.aliases[tool];
  if (!alias) return { template: tool, bound: params };
  const target = spec.tools[alias.of];
  const bound = { today: params.today };
  bound.pairs = alias.pairs.map(([cur, cand]) => ({
    current: params[cur], candidate: params[cand], current_input: shown[cur], candidate_input: shown[cand],
  }));
  for (const name of Object.keys(target.params)) if (name !== "pairs") bound[name] = params[name];
  return { template: alias.of, bound };
}

export async function templateId(spec, name) {
  const hex = await sha256Hex(spec.tools[name].cypher.join("\n"));
  return `${name}@${hex.slice(0, 12)}`;
}

const NOT_FOUND_EMPTY = new Set(["label_history", "plant_exposure", "find_product", "outage_impact"]);

export async function shapeResult(spec, tool, shown, template, rows) {
  const result = { tool, args: shown, template_id: await templateId(spec, template), rows, rows_sha256: await rowsSha256(rows) };
  const verdicts = [...new Set(rows.filter((r) => "verdict" in r).map((r) => r.verdict))].sort();
  if (tool === "who_makes") {
    const status = rows.length ? rows[0].status : "NOT_FOUND";
    result.status = status;
    result.note = spec.notes[status] ?? spec.notes.NOT_FOUND;
  } else if (tool === "check_backup_list") {
    result.verdicts = {};
    for (const r of rows) result.verdicts[String(r.pair)] = r.verdict;
  } else if (verdicts.length === 1) {
    result.verdict = verdicts[0];
    result.note = spec.notes_by_tool?.[tool]?.[verdicts[0]] ?? spec.notes[verdicts[0]] ?? "";
  } else if (rows.length === 0 && NOT_FOUND_EMPTY.has(tool)) {
    result.note = "No rows: nothing in the store matches.";
  }
  return result;
}

// exec(cypher, params, options) must return a parsed envelope {columns, rows, error}.
export async function runTool(spec, exec, tool, args, today) {
  const { shown, params } = normalize(spec, tool, args, today);
  const { template, bound } = resolveAlias(spec, tool, shown, params);
  const env = exec(spec.tools[template].cypher.join("\n"), bound, { readOnly: true });
  if (env.error) throw new Error(`${template}: ${env.error}`);
  const result = await shapeResult(spec, tool, shown, template, env.rows);
  // The exact parameters bound to the template, after normalizing and alias resolution, so a caller can rerun
  // the same query: relate query --database store/rxtwin.rl --read-only --param k=<JSON of v> ... '<cypher>'.
  result.params = bound;
  return result;
}

function plain(value) {
  if (Array.isArray(value)) return value.map(plain);
  if (value && typeof value === "object") {
    if (value.kind === "node" && "labels" in value) return { labels: [...value.labels].sort(), properties: plain(value.properties) };
    if (value.kind === "relationship" && "type" in value) return { type: value.type, properties: plain(value.properties) };
    if (value.kind === "path" && Array.isArray(value.nodes)) return { nodes: plain(value.nodes), relationships: plain(value.relationships) };
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, plain(v)]));
  }
  return value;
}

export function timeoutMessage(limitS, elapsedS) {
  return `This read timed out: reads here stop after ${limitS} s, and this one stopped after ${elapsedS.toFixed(1)} s. `
    + "Add a LIMIT or a narrower MATCH.";
}

// The browser form of rxtwin/guard.py: Relate's classifier must say "r", the statement runs in read
// access mode, and a statement timeout stops a runaway read.
export async function readCypher(db, parse, statement, params = {}, { timeoutMs = 5000, maxRows = 200 } = {}) {
  statement = String(statement || "").trim().replace(/;+\s*$/, "").trim();
  const base = { tool: "read_cypher", args: { statement, params } };
  if (!statement) return { ...base, refused: true, reason: "empty statement" };
  const cls = parse(db.classify(statement, JSON.stringify(params)));
  if (cls.error) return { ...base, error: cls.error };
  const queryType = cls.queryType;
  if (queryType !== "r") {
    return { ...base, refused: true, query_type: queryType,
      reason: `Relate classifies this statement as '${queryType}', not a read ('r'). Only reads run here.` };
  }
  db.setStatementTimeout(timeoutMs);
  let env;
  const started = performance.now();
  try {
    env = parse(db.execute(statement, JSON.stringify(params), { readOnly: true }));
  } finally {
    db.setStatementTimeout(0);
  }
  if (env.error && /timed out/.test(env.error)) {
    // Same wording as rxtwin/guard.py: the limit, and what the read really took.
    const elapsed = performance.now() - started;
    return { ...base, query_type: queryType, error: timeoutMessage(timeoutMs / 1000, elapsed / 1000), elapsed_ms: Math.round(elapsed) };
  }
  if (env.error) return { ...base, query_type: queryType, error: env.error };
  const all = plain(env.rows);
  const rows = all.slice(0, maxRows);
  return { ...base, template_id: "read_cypher@guarded", query_type: queryType, rows, rows_sha256: await rowsSha256(rows),
    row_count: rows.length, truncated: all.length > maxRows };
}

// Rebuild the graph from the export's steps (python -m rxtwin export-json).
export function buildGraph(exec, graph, onProgress) {
  const total = graph.steps.length;
  graph.steps.forEach((step, i) => {
    const env = exec(step.cypher, step.rows === null ? {} : { rows: step.rows });
    if (env.error) throw new Error(`build step ${i}: ${env.error}`);
    if (onProgress) onProgress({ stage: "build", done: i + 1, total });
  });
}

export const WHATIF_EVENT = "whatif";

// Take a plant offline inside a transaction, run the probes, roll back, run them again.
export async function whatIf(db, spec, exec, { duns, on_date, probes = [] }, today) {
  const date = normDate(on_date, "today", today || localToday());
  const plant = String(duns || "").replace(/[\s-]/g, "").replace(/^[Ss]/, "").padStart(9, "0");
  if (!/^\d{9}$/.test(plant)) throw new ToolInputError("duns must be a DUNS number");
  const during = [];
  db.begin();
  try {
    const env = exec(
      "MATCH (s:Site {duns: $duns}) CREATE (e:Event {id: $id, name: $name, date: date($d)})-[:HIT {from: date($d)}]->(s) RETURN count(s) AS n",
      { duns: plant, id: WHATIF_EVENT, name: `What if plant ${plant} went offline on ${date}`, d: date });
    if (env.error) throw new Error(env.error);
    if (!env.rows.length || env.rows[0].n === 0) throw new ToolInputError(`no plant with DUNS ${plant} in the store`);
    for (const probe of probes) during.push(await runTool(spec, exec, probe.tool, probe.args, today));
  } finally {
    db.rollback();
  }
  const after = [];
  for (const probe of probes) after.push(await runTool(spec, exec, probe.tool, probe.args, today));
  return { event: WHATIF_EVENT, duns: plant, on_date: date, during, after, rolled_back: true };
}
