// Smooth scrolling on the story pages, with Lenis 1.3.30 (MIT, vendored in web/vendor/lenis).
// Off under prefers-reduced-motion, and turned off if that setting changes while the page is open.
// Anchor links and keyboard scrolling stay native: Lenis only smooths wheel and touch scrolling,
// and leaves code blocks, tables, lists and dialogs to scroll on their own.

export async function smoothScroll() {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  if (reduce.matches) return null;
  let Lenis;
  try {
    ({ default: Lenis } = await import('../vendor/lenis/lenis.mjs'));
  } catch {
    return null; // plain scrolling is fine
  }
  const lenis = new Lenis({
    autoRaf: true,
    anchors: false,
    allowNestedScroll: true,
    prevent: (node) => !!node.closest?.('pre, .rows-wrap, .table-wrap, dialog, .pick-list, .combo-list, .tape-steps'),
  });
  reduce.addEventListener('change', (e) => { if (e.matches) lenis.destroy(); }, { once: true });
  return lenis;
}
