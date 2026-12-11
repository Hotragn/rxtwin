# Brief: the redesign (Hotragn, Fri 17:00 ET)

Hotragn's verdict: the site and /app/ feel messy and look generated. The bar: Apple's hierarchy and breathing room, Notion's calm utility, the confident clarity of Neo4j and AWS developer pages, Canva's polish. Cut clutter, noisy boxes and generic layout habits. Sharpen type, spacing, contrast and flow so a judge enjoys using it in the first ten seconds.

Owners: **ui** owns `/` and the shared CSS (web/css/site.css, the type and spacing tokens, the nav and footer). **app** owns `/app/` (web/app/, web/css/app.css, web/js/app/). Design freeze **18:30**. qa checks from 18:30.

## What is wrong now (from qa's 1440 screenshots at 17:00)

- `/` is about 12,300 px tall at 1440: eight numbered sections, each with tables, boxes and small print. It reads like a report. Nobody scrolls that far.
- Uppercase monospace labels over almost everything ("BUYER WORKSPACE", "ENGINE", "THE ANSWER DRAWN HERE", "LINES IN VIEW"). Used everywhere they become noise, and they are a common generated-page habit.
- Hairline boxes around everything, and grid-paper backgrounds behind the graph. Nothing stands out because everything is boxed.
- Hashes, node counts and SHA-256 strings in body copy, in a status bar and in the footer. They matter to a judge who checks, not to a first look.
- On /app/ the same answer is drawn twice (result card, then "Explore the graph"), the main action (check your own) sits at the bottom, and the side nav is a numbered list.
- Too many sizes and weights. Body text in several sizes from 11 to 17 px.

## The system (shared, ui sets it first, by 17:20, and app uses it)

- **Type scale, Public Sans:** display 56/60 (one per page), h2 32/40, h3 20/28, body 17/28, small 14/20. Weights 400 and 600 only, 800 for the wordmark and the display line. IBM Plex Mono only for codes the user types or reads back: NDC, DUNS, verdict codes, hashes, Cypher. No uppercase mono labels. Where a label is needed, use small sentence-case text in the muted ink.
- **Measure:** reading text at most 640 px wide. Page content at most 1120 px.
- **Space:** an 8 px scale (8, 16, 24, 32, 48, 64, 96, 128). Sections 128 px apart on desktop, 64 on phones. Let whitespace separate things instead of lines and boxes.
- **Surfaces:** the paper background, and one raised surface (white, a 1 px border in a very light rule colour, radius 12, no shadow or a barely visible one) for things you act on: the check form, the result, the graph. No box inside a box. No grid paper.
- **Colour:** keep the palette. Red only for `SAME_PLANT` and the one circled line in the hero. Everything else in ink, muted ink and the rule colour. Check contrast with tests/web/test_contrast.py.
- **Proof on demand:** every hash, the engine status, node counts and the template id move behind one quiet "How this was answered" disclosure on each result, and to /judges/. Visible by default: the verdict, one plain sentence, the path.
- **Motion:** short (150 to 250 ms), ease-out, only on things that change (a result appearing, a node opening). Respect reduced motion. Lenis stays.
- **Controls:** one primary button style (ink, white text, radius 10, 44 px high), one secondary (text button). Inputs 48 px high, radius 10, a clear focus ring.

## `/`: four screens, not twenty-five (ui)

1. **Hero:** the wordmark nav, the display line "Different company. Same plant.", one sentence of what RxTwin does, and the Fenwal answer live on the right (or below on phones): verdict, one sentence, the three-box path. Two buttons: "Open the workspace" (to /app/) and "See the results" (to /eval/). Nothing else above the fold.
2. **How it works,** in three steps with one short line each (label in force, the plant it names, the firm that registered it), with the path drawing as the illustration. One link to docs/relate.md.
3. **Results,** told plainly, read from results.json: the three numbers, the pre-registered words, one sentence on where the gap is, a link to /eval/. Then the v2 line when it exists.
4. **For judges:** one row of three links (Try it, Check the numbers, Read the code), and a link to docs/faq.md.
- Move the long sections (the label close-up, two companies, Rocky Mount, buyer tools, the agent replay, three agents) out of `/`: the cases become presets on /app/, the agents go to /eval/. Do not delete facts from the repo; move them.
- research's numbers registry has `appears` entries on the old copy. Tell research which numbers moved or went, so `make numbers --strict` stays green.

## `/app/`: one clear workspace (app)

- **Top:** a short title ("Check a backup before you buy it") and, right under it, the main form in one raised surface: the product you buy, the backup (optional), the date, and Run. Presets become three small chips under the form ("Fenwal and Hurricane Helene", "Terumo and Arteriocyte", "Rocky Mount, July 2023").
- **Tools as a segmented control** across the top (Check, Whole list, Plants you can't lose, Take a plant offline, Lookup, Cypher), not a numbered side list. The URL hash keeps the tool.
- **One result, drawn once:** verdict, one sentence, the path. "Explore this path" opens the graph explorer in place, inside the same surface, with the date slider. "How this was answered" holds the Cypher, the template, the row count, the hash and the copyable relate command.
- **Engine:** a small quiet chip in the header ("Running in your browser"), with the WASM or API choice in its menu. The status bar with hashes goes.
- **Graph canvas:** plain background, softer node boxes, the path nodes clearly stronger than the rest. Keep the keyboard support and the text alternative.
- The "Whole list" panel uses relate's check_list when it lands, with Rocky Mount's letter as its example.

## Must not break

- Every `data-qa` hook in tests/e2e/HOOKS.md, keyboard use, axe clean, the contrast test, the 390 px layout with no sideways scroll, reduced motion, the WASM and API backends, and the presets' hashes matching Python.
- Copy rules: docs/STYLE.md (plain words, no dashes, verdict codes in code font, plant not factory). `python -m docs.style` and `make numbers --strict` green.
- Commit small and often. The VM pauses without warning.

## Addendum, Hotragn, Fri 17:12 ET

- **Real components where they help.** The site has no build step, so vendor a small, well-made library rather than hand-rolling every control: for example Open Props for tokens, or Web Awesome / Shoelace web components for the segmented control, menus, dialogs, tooltips and disclosures (pin the version, vendor the files under web/vendor/, add it to THIRD_PARTY_NOTICES.md with its licence). Only what is used; no framework rewrite.
- **Scroll motion: simpler and purposeful.** At most one entrance per section (a short fade and rise as it enters), the path drawing once in the hero, and nothing that moves while the user reads. No parallax, no scroll-jacking, no staggered cascades. Lenis can stay for smooth wheel scrolling only if it does not fight anchors and keyboard; drop it if it does.
- **A human palette and type pairing.** No gradients, glows or neon. ui chooses one pairing and one palette on purpose and writes the reason in web/IDENTITY.md: for example a quiet warm paper or near-white ground, one deep ink, one strong accent kept for `SAME_PLANT`, and muted supporting colours for the other verdicts, with every pair passing the contrast test. Keep Public Sans and IBM Plex Mono unless a better pairing is clearly worth the change (it must be an open licence, self-hosted).
- **Hero artwork from Canva is allowed.** One tasteful, original background or hero visual (for example an abstract, quiet rendering of a supply network or a label), exported from our Canva account, optimised (WebP or SVG, under 200 KB), with alt text or `aria-hidden` if decorative. Only original or properly licensed elements; note its origin in THIRD_PARTY_NOTICES.md or docs/sources.md. It must not compete with the live answer for attention.
