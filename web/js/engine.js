// One door to the graph engine.
//
// Live mode: web/wasm/rxtwin.js (built by the relate session) runs Relate 1.6.0
// compiled to WebAssembly in a worker, over the same graph as store/rxtwin.rl.
// Sample mode: only while the live engine is missing (or with ?engine=sample).
// The page then says so in a banner on every screen, and no hash badge claims a match.

import { rowsHash } from './canon.js';

let impl = null;
let info = null;

export async function connect({ onProgress } = {}) {
  const want = new URLSearchParams(location.search).get('engine');
  const liveUrl = new URL('../wasm/rxtwin.js', import.meta.url);
  let liveExists = false;
  if (want !== 'sample') {
    try {
      const head = await fetch(liveUrl, { method: 'HEAD', cache: 'no-store' });
      liveExists = head.ok;
    } catch {
      liveExists = false;
    }
  }
  if (liveExists) {
    // If the live module exists but fails, show the failure. Never fall back quietly.
    impl = await import(liveUrl.href);
    const meta = await impl.init({ onProgress });
    info = { mode: 'live', ...meta };
  } else {
    impl = await import('./sample-engine.js');
    const meta = await impl.init({ onProgress });
    info = { mode: 'sample', ...meta };
  }
  return info;
}

export function engineInfo() {
  return info;
}

// Runs a typed tool and adds the page's own hash of the rows, so a result is
// checked twice: by the engine's rows_sha256 and by this tab.
export async function runTool(name, args) {
  if (!impl) throw new Error('engine not connected');
  const t0 = performance.now();
  const result = await impl.runTool(name, args);
  const ms = performance.now() - t0;
  let pageHash = null;
  let hashError = null;
  try {
    pageHash = await rowsHash(result.rows ?? []);
  } catch (err) {
    hashError = String(err.message ?? err);
  }
  return { ...result, _page: { hash: pageHash, hashError, ms, mode: info.mode } };
}

export async function whatIf(opts) {
  if (!impl?.whatIf) throw new Error('this engine has no what-if support');
  return impl.whatIf(opts);
}

export function liveHashOf(result) {
  // Prefer the tab's own hash; the engine's is a second opinion.
  return result?._page?.hash ?? result?.rows_sha256 ?? null;
}
