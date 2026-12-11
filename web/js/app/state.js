// Shared state between the workspace panels: the engine being ready, the last answer,
// and a way for one panel to open another (a check opens its path in the explorer).

let resolveReady;
export const app = {
  ready: new Promise((r) => { resolveReady = r; }),
  last: null,
  setLast(result) { this.last = result; },
  // Replaced by main.js once the tabs exist.
  select: () => {},
  openExplorer: () => {},
  markReady(meta) { resolveReady(meta); },
};
