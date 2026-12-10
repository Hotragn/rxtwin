# Brief: UI and UX designer and front-end builder (role name: ui)

Goal: the hosted, key-free judge page that a judge opens, uses, trusts and remembers. It opens on the real Fenwal ACD-A label with the factory line circled, then shows the agent's verdict and the path that proves it. Every recorded tool call re-runs live in the browser on Relate WASM and shows a hash match. Judges can also run the typed tools by hand on any product.

Your folders: web/ (except web/wasm/, which the relate session owns; you call its `runTool(name, args)`), docs/diagrams/, docs/img/, team/out/ui.md.

Read first: CONTRACT.md. HANDOFF.md sections 2 and 4. context/round4_FINAL_PLAN.md (judge-facing page, first 30 seconds, the "it was in the footnote" beat). context/keyfree/OPTIONS.md. The judge pages of the two leaders: #216 First Call and #288 UNLOCK in context/fullpack/ENTRIES_FULL.md and their READMEs in context/fullpack/REPOS_READMES.md. Look at what they do well and do better.

Taste rules: real human design. Custom elements, a clear type scale, a restrained palette taken from the subject (pharmacy labels, FDA documents, plant floors), hand-made-looking diagrams with a draw.io or Lucid feel, smooth scrolling, no stock gradients, no emoji decoration, no generic card grids, nothing that looks AI generated. Accessibility for real: semantic HTML, keyboard paths, visible focus, WCAG AA contrast, reduced motion respected, screen-reader labels on the graph. Use the design, figma, canva and modern-web-guidance skills where they help. UI copy follows /pstack:unslop and the writing rules: plain, specific, no em dashes.

Page plan (refine it, then build it):
1. First screen: the real Fenwal ACD-A label image (fetch the real label image from DailyMed for set id of NDC 0942-0641, keep the source URL and date), with the factory line circled by hand-drawn style mark. One sentence: the brand says Fenwal, the label's factory line says Baxter North Cove, the plant Helene flooded. The verdict chip SAME_PLANT and the path drawn as labeler, product, factory, registrant.
2. The recorded agent run, playing on load: each tool call card shows the arguments, the rows, "re-ran live in your browser: hash matches" or "mismatch", with the model name and date clearly labelled "recorded".
3. Side by side: the same question answered by the no-tools model, the code-sandbox agent and the typed-tools agent (from the ml session's tapes).
4. Try it: pick any product, run check_backup, plant_exposure, nearest_independent_source, label_history live in WASM. UNKNOWN shown honestly in amber with the reason.
5. The second case, Pfizer Rocky Mount.
6. Results: the three-arm scoreboard from docs/results.md, whatever it shows.
7. For judges: each criterion, its number, its click and its command (as #216 does, but cleaner).
Deep links: ?case=north-cove, ?case=rocky-mount.

Order of work: design system and static layout with realistic sample data shaped like the CONTRACT tool outputs (target Thu 12:00 ET), then wire to web/wasm and real tapes as they land. Stack choice is yours with the CTO; record it in team/STACK.md under "web". Prefer a small, fast static site with no server. It must work from `python -m http.server` and from GitHub Pages (later, after Hotragn approves). Test in headless Chromium with screenshots at desktop and mobile widths, check contrast and keyboard paths, and save screenshots to docs/img/.

Done means: the page loads cold in a clean browser, plays the Fenwal run with live hash checks, the tools work by hand, it looks hand-made and calm, and it passes your accessibility checks.

## Added Thu 03:00 ET: read CONTRACT.md section 6
Add three things to the page plan: (a) "Plants you can't lose", the list of drugs whose every named factory is one plant; (b) "Check your backup list", paste or upload a CSV of (current NDC, backup NDC) pairs and get a verdict table with paths, downloadable as CSV; (c) "Take a plant offline", pick a plant, see which backups die and which drugs lose every independent source, then it rolls back (WASM transaction). Each tool call result gets a "check at the source" control that refetches the openFDA hop live and links the DailyMed label.

## Added Thu 06:45 ET: name and visual identity (from Hotragn)
The product is RxTwin. Give it a distinctive visual identity of its own that judges remember, and that never looks like a stock AI template.
- Wordmark: "RxTwin" set by hand in the chosen type, with one small custom detail that carries the idea (two marks from one source, a label's factory line). No clip art, no emoji, no gradient blob.
- Palette: its own, drawn from the subject. Pharmacy label stock, FDA document ink, the hazard amber of a shortage notice, the green-grey of a plant floor. Pick 5 to 7 colours with names and hex values, each with a job (ink, paper, rule, SAME_PLANT, SAME_REGISTRANT, NO_SHARED_SOURCE, UNKNOWN). Every text pair passes WCAG AA. The verdict colours must also work for colour-blind readers (pair colour with shape or text).
- Type: two families at most, open licence (OFL), self-hosted. One with the plain authority of a printed label or a government form, one for data and code.
- Custom elements: the label crop with the hand-drawn circle, the path drawn as connected labelled boxes in a hand-made diagram style, verdict stamps that look printed, hash badges.
Write the identity in web/IDENTITY.md (wordmark, palette with hex and jobs, type, elements, and why) by Thu 10:00 ET and tell the CTO in your OUT file. The CTO records it in STATUS.md.
