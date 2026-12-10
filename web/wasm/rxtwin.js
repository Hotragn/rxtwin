// RxTwin in the browser: Relate WASM 1.6.0 in a module worker, running the same typed tools as the
// Python package (rxtwin/templates.json, carried inside web/data/graph.json).
//
//   import { init, runTool, whatIf, readCypher } from "./wasm/rxtwin.js";
//   const meta = await init({ onProgress });            // builds the graph in the worker
//   const r = await runTool("check_backup", { current_ndc: "0338-0081", candidate_ndc: "0942-0641" });
//   const w = await whatIf({ duns: "059140764", on_date: "2024-09-26", probes: [{ tool: "outage_impact", args: { event: "whatif" } }] });

let worker = null;
let nextId = 1;
const pending = new Map();
let progressHandler = null;
let ready = null;

function call(op, payload) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, op, payload });
  });
}

export function init({ onProgress, graphUrl } = {}) {
  if (ready) return ready;
  progressHandler = onProgress || null;
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.onmessage = (ev) => {
    const msg = ev.data;
    if (msg.type === "progress") {
      if (progressHandler) progressHandler(msg);
      return;
    }
    const p = pending.get(msg.id);
    if (!p) return;
    pending.delete(msg.id);
    if (msg.ok) p.resolve(msg.result);
    else {
      const err = new Error(msg.error);
      err.kind = msg.kind;
      p.reject(err);
    }
  };
  worker.onerror = (ev) => {
    const err = new Error(ev.message || "worker failed");
    for (const p of pending.values()) p.reject(err);
    pending.clear();
  };
  const url = graphUrl || new URL("../data/graph.json", import.meta.url).href;
  ready = call("init", { graphUrl: url });
  return ready;
}

async function afterInit(op, payload) {
  if (!ready) throw new Error("call init() first");
  await ready;
  return call(op, payload);
}

export const runTool = (name, args = {}, { today } = {}) => afterInit("runTool", { name, args, today });
export const whatIf = (request, { today } = {}) => afterInit("whatIf", { request, today });
export const readCypher = (statement, params = {}) => afterInit("readCypher", { statement, params });

export function terminate() {
  if (worker) worker.terminate();
  worker = null;
  ready = null;
}
