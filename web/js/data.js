// Optional data files (recorded runs, the results table) appear as other sessions finish them.
// data/manifest.json lists the ones that exist, so the page never requests a missing file and the
// console stays clean. tests/web/test_manifest.py checks the list against the files on disk.

let manifest = null;

function load() {
  manifest ??= fetch('data/manifest.json', { cache: 'no-cache' })
    .then((res) => (res.ok ? res.json() : { optional: [] }))
    .then((m) => new Set(m.optional ?? []))
    .catch(() => new Set());
  return manifest;
}

export async function has(path) {
  return (await load()).has(path);
}

const cache = new Map();

// The parsed JSON of an optional file, or null when the manifest does not list it.
export function optionalJson(path) {
  if (!cache.has(path)) {
    cache.set(path, has(path).then(async (ok) => {
      if (!ok) return null;
      const res = await fetch(path, { cache: 'no-cache' });
      return res.ok ? res.json() : null;
    }));
  }
  return cache.get(path);
}
