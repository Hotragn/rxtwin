// Optional data files (recorded runs, the results table) appear as other sessions finish them.
// data/manifest.json lists the ones that exist, so the page never requests a missing file and the
// console stays clean. tests/web/test_manifest.py checks the list against the files on disk.

let manifest = null;

// Paths here are relative to web/, the site root. Resolving them from this module's own URL makes
// them work from any page, including the ones in sub-folders (/judges/, /eval/, /docs/).
const ROOT = new URL('../', import.meta.url);
export const site = (path) => new URL(path, ROOT).href;
// A link to a place on the site: index.html becomes the root, so a link to the story page's
// sections stays on the page when you are already there.
export const siteHref = (href) => new URL(String(href).replace(/^(\.\/)?index\.html/, ''), ROOT).href;

function load() {
  manifest ??= fetch(site('data/manifest.json'), { cache: 'no-cache' })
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
      const res = await fetch(site(path), { cache: 'no-cache' });
      return res.ok ? res.json() : null;
    }));
  }
  return cache.get(path);
}
