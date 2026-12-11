# Lenis 1.3.30 (MIT)

Smooth scrolling for the story pages. Vendored so the site needs no CDN.

- Package: `lenis@1.3.30` from the npm registry, fetched Dec 11, 2026 with `npm pack lenis@1.3.30`.
- Tarball sha1 `70bf7460401c7a335bba1ab466feb1fdd895ec15` and integrity `sha512-RrYCD1E2Nzyy5dk70yxDCz7DMTLvAixy/dk4XA4XNJD4rHrDzmNVM5xsMydDVUJb78dDCnKHOyX5fPBYZkMLMw==`, both equal to `npm view lenis@1.3.30 dist.shasum dist.integrity`.
- Files copied unchanged from the package: `dist/lenis.mjs`, `dist/lenis.css`, `LICENSE`.
- The code makes no network requests. The only URLs in it are in comments.

How the site uses it: `web/js/smooth.js` starts Lenis on the story pages only, never inside the app's panels, and not at all under `prefers-reduced-motion: reduce`. Anchor links and keyboard scrolling keep working.
