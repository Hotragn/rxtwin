// The engine switch: "In this tab (WebAssembly)" by default, "Server API" when the page was served by
// the RxTwin API (make serve or Docker). Both run the same templates; a result can be rerun on the other
// engine to show the two rows_sha256 side by side.
//
// The page asks for /api/health only when its own response came from the API server, so a static host
// (GitHub Pages, python -m http.server) never sees a request that would 404.

import { app } from './state.js';

let mod = null;
const rx = async () => (mod ??= await import(new URL('../../wasm/rxtwin.js', import.meta.url).href));

async function servedByApi() {
  try {
    const res = await fetch(location.pathname, { method: 'HEAD', cache: 'no-store' });
    return res.headers.get('x-rxtwin-api') === '1' || /uvicorn/i.test(res.headers.get('server') ?? '');
  } catch {
    return false;
  }
}

export async function mountEngineSwitch({ fieldset, why, onSwitch }) {
  const radios = [...fieldset.querySelectorAll('input[name="engine"]')];
  const apiRadio = radios.find((r) => r.value === 'api');
  app.backend = 'wasm';
  if (!(await servedByApi())) {
    why.textContent = '(only with make serve or Docker)';
    return;
  }
  const m = await rx();
  const health = await m.apiAvailable({ timeoutMs: 2500 });
  if (!health) {
    why.textContent = '(not answering)';
    return;
  }
  app.apiHealth = health;
  apiRadio.disabled = false;
  why.textContent = `(running, Relate ${health.relate_version ?? ''})`.replace(' )', ')');
  fieldset.addEventListener('change', async () => {
    const want = radios.find((r) => r.checked)?.value ?? 'wasm';
    radios.forEach((r) => { r.disabled = true; });
    try {
      await m.setBackend(want);
      app.backend = m.backend();
      onSwitch?.(app.backend, health);
    } catch (err) {
      why.textContent = `(failed: ${err.message})`;
      radios.find((r) => r.value === 'wasm').checked = true;
      await m.setBackend('wasm');
      app.backend = 'wasm';
    } finally {
      radios.forEach((r) => { r.disabled = false; });
    }
  });
}

// Rerun one result on the engine it did not come from and return that engine's envelope.
export async function rerunOnOther(result) {
  const m = await rx();
  const other = app.backend === 'api' ? m.wasm : m.api;
  const today = result.params?.today;
  return { engine: app.backend === 'api' ? 'wasm' : 'api', result: await other.runTool(result.tool, result.args ?? {}, today ? { today } : {}) };
}

export const apiOn = () => Boolean(app.apiHealth);
