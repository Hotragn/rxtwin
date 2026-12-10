// Usage: node tests/wasm/run_tools.mjs <graph.json> <calls.json> [today]
// Rebuilds the graph in Relate WASM from the export and runs each call through web/wasm/tools.js.
// Prints a JSON array of results (or {error}) in call order.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const vendor = path.join(here, "../../web/wasm/vendor/relate-wasm/");
const relate = await import(path.join(vendor, "relate.js"));
const { parseEnvelope } = await import(path.join(vendor, "envelope.js"));
const tools = await import(path.join(here, "../../web/wasm/tools.js"));

relate.initSync({ module: readFileSync(path.join(vendor, "relate_bg.wasm")) });
const [graphPath, callsPath, today] = process.argv.slice(2);
const graph = JSON.parse(readFileSync(graphPath, "utf8"));
const calls = JSON.parse(readFileSync(callsPath, "utf8"));
const db = new relate.RelateDb();
const exec = (q, p, o) => parseEnvelope(db.execute(q, p ? JSON.stringify(p) : null, o ?? null));
const t0 = performance.now();
tools.buildGraph(exec, graph);
const buildMs = performance.now() - t0;
const out = [];
for (const c of calls) {
  try {
    if (c.op === "whatIf") out.push(await tools.whatIf(db, graph.templates, exec, c.request, today));
    else if (c.op === "readCypher") out.push(await tools.readCypher(db, parseEnvelope, c.statement, c.params || {}));
    else out.push(await tools.runTool(graph.templates, exec, c.tool, c.args, today));
  } catch (e) {
    out.push({ error: String(e.message || e), kind: e.constructor.name });
  }
}
process.stdout.write(JSON.stringify({ build_ms: buildMs, results: out }));
