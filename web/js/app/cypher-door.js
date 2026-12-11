// Guarded reads for the workspace. The page engine door (../engine.js) runs typed tools; this adds
// readCypher from the same module instance of web/wasm/rxtwin.js, so it is the same worker and graph.
// readCypher runs Relate's classifier first (only 'r' runs), then the statement in read-only mode with
// a statement timeout and a 200-row cap.

import { rowsHash } from '../canon.js';
import { engineInfo } from '../engine.js';

let mod = null;

export async function cypher(statement, params = {}) {
  if (engineInfo()?.mode === 'sample') throw new Error('The sample engine has no Cypher. Open the page without ?engine=sample.');
  mod ??= await import(new URL('../../wasm/rxtwin.js', import.meta.url).href);
  const t0 = performance.now();
  const r = await mod.readCypher(statement, params);
  const ms = performance.now() - t0;
  let hash = null;
  let hashError = null;
  try {
    if (r.rows) hash = await rowsHash(r.rows);
  } catch (err) {
    hashError = String(err.message ?? err); // a float Python and JavaScript would write differently
  }
  return { ...r, _page: { hash, hashError, ms, mode: engineInfo()?.mode } };
}
