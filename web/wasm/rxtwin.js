// RxTwin in the browser. One interface, two engines that run the same Cypher templates
// (rxtwin/templates.json plus rxtwin/templates_site.json) and return the same envelope and rows_sha256:
//
//   "wasm"  Relate WASM 1.6.0 in a module worker, on the graph rebuilt from web/data/graph.json.
//           The default: no server, no key, works from any static host or a clone.
//   "api"   the RxTwin HTTP API (rxtwin/api.py), when the site is served by `make serve` or Docker.
//
//   import { init, runTool, whatIf, readCypher, backend } from "./wasm/rxtwin.js";
//   const meta = await init({ onProgress });                  // in-tab engine (default)
//   const meta = await init({ backend: "auto" });             // the API if /api/health answers, else in-tab
//   backend();                                                // "wasm" or "api"
//   const r = await runTool("check_against_event", { ndc: "0942-0641", event: "helene-2024" });
//   const w = await whatIf({ duns: "059140764", on_date: "2024-09-26", probes: [{ tool: "outage_impact", args: { event: "whatif" } }] });
//   const c = await readCypher("MATCH (e:Event) RETURN e.id AS id");
//   // Both engines side by side (for "same hash on both"): wasm.runTool(...) and api.runTool(...).
//
// Errors are thrown as Error with .kind: "ToolInputError" for bad arguments (same text in both engines),
// "NotFound", "RateLimited", "TooLarge", "NetworkError", or the engine's own.

// ---------- in-tab engine (module worker) ----------
let worker = null;
let nextId = 1;
const pending = new Map();
let progressHandler = null;
let wasmReady = null;

function workerCall(op, payload) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, op, payload });
  });
}

function startWasm({ onProgress, graphUrl } = {}) {
  if (wasmReady) return wasmReady;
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
  wasmReady = workerCall("init", { graphUrl: url }).then((meta) => ({ ...meta, backend: "wasm" }));
  return wasmReady;
}

async function wasmAfterInit(op, payload) {
  if (!wasmReady) throw new Error("the in-tab engine is not started: call init() first");
  await wasmReady;
  return workerCall(op, payload);
}

function localToday() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export const wasm = {
  init: startWasm,
  runTool: (name, args = {}, { today } = {}) => wasmAfterInit("runTool", { name, args, today: today || localToday() }),
  whatIf: (request, { today } = {}) => wasmAfterInit("whatIf", { request, today: today || localToday() }),
  readCypher: (statement, params = {}) => wasmAfterInit("readCypher", { statement, params }),
};

// ---------- HTTP API ----------
let apiBase = "";

async function apiFetch(path, { method = "GET", body, today, timeoutMs = 30000 } = {}) {
  const url = new URL(`${apiBase}${path}`, location.href);
  if (today) url.searchParams.set("today", today);
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body === undefined ? {} : { "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: ctl.signal,
    });
  } catch (e) {
    const err = new Error(ctl.signal.aborted ? "the server did not answer in time" : "the server could not be reached");
    err.kind = "NetworkError";
    throw err;
  } finally {
    clearTimeout(timer);
  }
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    const err = new Error((data && (data.error || data.detail)) || `HTTP ${res.status}`);
    err.kind = (data && data.kind) || `HTTP${res.status}`;
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  setBase(base) { apiBase = String(base || "").replace(/\/$/, ""); },
  health: (opts) => apiFetch("/api/health", opts),
  tools: () => apiFetch("/api/tools"),
  runTool: (name, args = {}, { today } = {}) =>
    apiFetch(`/api/tools/${encodeURIComponent(name)}`, { method: "POST", body: args, today: today || localToday() }),
  whatIf: (request, { today } = {}) =>
    apiFetch("/api/what-if", { method: "POST", body: request, today: today || localToday(), timeoutMs: 60000 }),
  readCypher: (statement, params = {}) => apiFetch("/api/cypher", { method: "POST", body: { statement, params } }),
};

// Does an RxTwin API answer at this origin (or `base`)? Resolves to its health record, or null.
export async function apiAvailable({ base, timeoutMs = 1500 } = {}) {
  if (base !== undefined) api.setBase(base);
  try {
    const h = await api.health({ timeoutMs });
    return h && h.status === "ok" ? h : null;
  } catch {
    return null;
  }
}

// ---------- the active backend ----------
let active = null;     // "wasm" | "api"
let ready = null;      // promise of the active backend's meta
let lastOptions = {};

// backend: "wasm" (default), "api", or "auto" (the API when /api/health answers, else in-tab).
export function init(options = {}) {
  if (ready) return ready;
  lastOptions = options;
  const { backend: wanted = "wasm", apiBase: base } = options;
  if (base !== undefined) api.setBase(base);
  ready = (async () => {
    if (wanted === "api" || wanted === "auto") {
      const h = await apiAvailable({ timeoutMs: wanted === "auto" ? 1500 : 5000 });
      if (h) {
        active = "api";
        return { ...h, backend: "api", nodes: h.counts.nodes, relationships: h.counts.relationships };
      }
      if (wanted === "api") {
        ready = null;
        const err = new Error("the RxTwin API is not running here (start it with make serve)");
        err.kind = "NetworkError";
        throw err;
      }
    }
    active = "wasm";
    return startWasm(options);
  })();
  return ready;
}

// Switch engines after init. Starts the in-tab engine the first time it is needed.
export async function setBackend(name, options = {}) {
  if (name !== "wasm" && name !== "api") throw new Error(`unknown backend "${name}"`);
  ready = null;
  return init({ ...lastOptions, ...options, backend: name });
}

export const backend = () => active;

async function onActive() {
  if (!ready) throw new Error("call init() first");
  await ready;
  return active === "api" ? api : wasm;
}

export const runTool = async (name, args = {}, opts = {}) => (await onActive()).runTool(name, args, opts);
export const whatIf = async (request, opts = {}) => (await onActive()).whatIf(request, opts);
export const readCypher = async (statement, params = {}) => (await onActive()).readCypher(statement, params);
export const cypher = readCypher;

export function terminate() {
  if (worker) worker.terminate();
  worker = null;
  wasmReady = null;
  ready = null;
  active = null;
}
