// Module worker: owns the one Relate WASM handle. The page talks to it through rxtwin.js.
import init, { RelateDb } from "./vendor/relate-wasm/relate.js";
import { parseEnvelope } from "./vendor/relate-wasm/envelope.js";
import { buildGraph, readCypher, runTool, sha256Hex, whatIf } from "./tools.js";

let db = null;
let spec = null;
let meta = null;

const exec = (cypher, params, options) =>
  parseEnvelope(db.execute(cypher, params ? JSON.stringify(params) : null, options ?? null));

async function start({ graphUrl }) {
  const t0 = performance.now();
  await init({ module_or_path: new URL("./vendor/relate-wasm/relate_bg.wasm", import.meta.url) });
  postMessage({ type: "progress", stage: "fetch", done: 0, total: 1 });
  const res = await fetch(graphUrl);
  if (!res.ok) throw new Error(`could not load ${graphUrl}: HTTP ${res.status}`);
  const text = await res.text();
  const graph = JSON.parse(text);
  spec = graph.templates;
  db = new RelateDb();
  const t1 = performance.now();
  buildGraph(exec, graph, (p) => { if (p.done % 5 === 0 || p.done === p.total) postMessage({ type: "progress", ...p }); });
  const t2 = performance.now();
  const counts = exec("MATCH (n) WITH count(n) AS nodes OPTIONAL MATCH ()-[r]->() RETURN nodes, count(r) AS relationships").rows[0];
  const version = exec("CALL dbms.components() YIELD name, versions WHERE name = 'Relate' RETURN versions[0] AS v").rows[0].v;
  meta = {
    relate_version: version,
    store_sha256: graph.store_sha256,
    graph_sha256: graph.graph_sha256,
    templates_sha256: graph.templates_sha256,
    export_relate_version: graph.relate_version,
    nodes: counts.nodes,
    relationships: counts.relationships,
    expected_nodes: graph.counts.nodes,
    expected_relationships: graph.counts.relationships,
    download_bytes: text.length,
    load_ms: Math.round(t1 - t0),
    build_ms: Math.round(t2 - t1),
    tools: Object.keys(spec.tools).concat(Object.keys(spec.aliases)).sort(),
  };
  if (meta.nodes !== meta.expected_nodes || meta.relationships !== meta.expected_relationships) {
    throw new Error(`rebuilt graph has ${meta.nodes} nodes and ${meta.relationships} relationships, export says ${meta.expected_nodes} and ${meta.expected_relationships}`);
  }
  return meta;
}

const ops = {
  init: start,
  runTool: async ({ name, args, today }) => {
    const t = performance.now();
    const result = await runTool(spec, exec, name, args, today);
    const template = (spec.tools[name] || spec.tools[spec.aliases[name]?.of]);
    return { ...result, cypher: template.cypher.join("\n"), elapsed_ms: Math.round((performance.now() - t) * 10) / 10 };
  },
  whatIf: ({ request, today }) => whatIf(db, spec, exec, request, today),
  readCypher: ({ statement, params }) => readCypher(db, parseEnvelope, statement, params),
  sha256: ({ text }) => sha256Hex(text),
};

onmessage = async (ev) => {
  const { id, op, payload } = ev.data;
  try {
    if (!ops[op]) throw new Error(`unknown op ${op}`);
    if (op !== "init" && !db) throw new Error("not initialized: call init() first");
    postMessage({ type: "reply", id, ok: true, result: await ops[op](payload || {}) });
  } catch (e) {
    postMessage({ type: "reply", id, ok: false, error: String(e && e.message ? e.message : e), kind: e?.constructor?.name });
  }
};
