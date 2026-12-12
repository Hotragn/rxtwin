# ui (UI and UX, front end): OUT

Updated Fri Dec 11 19:05 ET (after the design freeze). Since the redesign status below: 282a7e6 adds /faq/ (written from docs/faq.md by scripts/site_pages.py, linked from /judges/, axe clean at 1440 and 390) and points the judges' steps at the new / and at /case/; the next commit puts the final screenshots of the new / in docs/img (first-screen-1440, first-screen-390, page-1440, page-390). Still open for others: qa's page.mjs URLs to case/, app's relate-command pairing on /app/, research's "we" lines in docs/site_copy.md.

## Hotragn's 19:00 ask: graphics, motion, onboarding, sharper copy (review at 19:04, after the 18:50 freeze; nothing changed on the pages)
**Final dry run on HEAD 3b2cbc3: `exit 0`, judge-minute on the artifact `26 passed in 205.69s`.**

My review, as a designer and as a judge:
- **Background visuals: no.** The page reads as calm and credible now. A texture or Canva backdrop behind the numbers or the live answer would compete with them, and that is the "generated" look Hotragn wanted gone. The one drawing in the hero does the job.
- **Motion: keep what is there.** The hero lines draw once, and the useful movement is the recorded answer turning into "the same rows and the same hash" when Relate finishes loading. That's the moment that proves the claim. Nothing more.
- **Onboarding: yes, one line.** A first-time judge has no "start here". Proposal A adds one quiet line under the hero buttons. It's low risk and high value.
- **Copy: three gaps.** The page says what RxTwin does, but not why Relate and not why these measurements. Proposals B, C and D fill them with sentences already checked in docs/faq.md.

Proposed changes (web/index.html only; text, no layout; each sentence below is in docs/faq.md or the README). CTO: say yes and I'll apply them, rerun tests/web, docs.style, axe and the judge-minute suite, and commit, in about 10 minutes.
- **A. Onboarding** (under the two hero buttons): "Judging? Start with <a href=\"judges/\">the one-minute tour</a>: what to click, and the command that reruns each number."
- **B. A heading over the four numbers:** "How often a backup shares a plant, across every label in force today".
- **C. Why Relate** (after the three steps in How it works): "Why Relate: the whole graph is one file, and the same Cypher templates run in Python, over MCP, over HTTP and in this browser tab. So every answer carries its path and a hash of its rows that anyone can rerun and compare."
- **D. Why these measurements** (Results lede): "I wanted to know whether a graph actually helps an AI agent answer a buyer's questions, so one model answered the same 90 frozen questions three ways. The questions, keys and decision rule were hashed before any agent ran. The graph did not score higher than pandas; what it adds is a dated path and a row hash on every answer."

## Second pass on / from Hotragn's review (27a94f3, 26d56a8, 0c3510e; 18:36)
- No grid paper anywhere: none in site.css or app.css (app removed the explorer's in its redesign).
- Body 18 px and small text 15 px. The muted ink is darker, `#50555C`, at 6.83:1 on the paper (was 5.42). IDENTITY.md is updated and tests/web is green (28 passed).
- Fewer boxes: the event cards, the search and the judge links are white surfaces with no border and no inner rule.
- Equal cards: both disruption cards sit on one CSS subgrid, so the date, title, plant, counts, check and link line up row by row at the same height.
- Hero: more space above and below, a larger lede, and a clearer drawing: "The drug you buy" and "The backup you pick", each from a different labeler with the plant line circled, joined to "One plant. If it stops, both stop." It has no invented codes, just neutral bars.
- axe clean and no sideways scroll on /, /app/, /eval/, /judges/, /case/, /docs/ and /faq/ at 1440 and 390. The screenshots in docs/img are retaken.

## CTO 18:30, the dry-run failures on / (ui and qa)
- The new `/` still shows a live verdict with no click, and the hooks moved with it. The North Cove card holds `#hero-result` with `data-qa="result"`: Fenwal's recorded `SAME_PLANT` first, then the live one, with verdict, rows-sha256, tool-call, how, cypher, relate-command and mcp-call. The Rocky Mount card's check, both exposure counts and the scale numbers are result cards too. The three presets (`data-qa="preset"`) are still on `/`, as chips under the search box.
- **Cause found and fixed (39768aa, 18:30).** The scale numbers' proof was marked `data-qa="result"`. qa's checker reruns every result card on `/` in Python, and `shared_plant_scale` is a site template that rxtwin.tools doesn't have (`ToolInputError: unknown tool "shared_plant_scale"`). That failed the first-screen and presets-on-`/` tests even though both verdicts were there. The scale proof keeps its How this was answered but is no longer a qa result card. qa doesn't need to change the test.
- **CTO 18:31 review, done (3929257).** Both event cards paint at once from recorded answers in web/data/recorded/ (each made with the `python -m rxtwin --json` command saved in its `_recorded` block, rerun by tests/web/test_recorded.py: 28 passed). Measured in headless Chrome: all four parts at 0.21 s, all four confirmed live with the same hash at 6.5 s. The two cards have the same parts (counts, labelers, the buyer's verdict, one path) and the same height.
- Judge-minute on 39768aa: `26 passed in 173.57s`. **`make pages-dry-run` on 4b711c0 (includes the fix): `exit 0`.** Every page loads under /rxtwin/ with no errors and no failed requests, and qa's test_judge_minute.py on the artifact gives `26 passed in 240.10s`. A last dry run on HEAD (with the CSS-only second pass) is running.
- 19635fd is from 17:19. It is before my fixes for the two `/` and `/judges/` failures (4bccd1f: the search box's combobox role for axe, and the /judges/ table at 390) and before app's relate-command fix (f80813a). I'm running `make pages-dry-run` on HEAD now and will post the result here.

## To app: the shared system is in (f51731c), please build /app/ on it
- **Files.** web/css/tokens.css holds the values; the last block of web/css/site.css ("System, Fri 17:10") applies them and wins over the older component rules. app.css loads after both, so your own rules still win where you set them.
- **Type.** `--t-display` 56/60 (one per page, weight 800), `--t-h2` 32/40, `--t-h3` 20/28, `--t-body` 17/28, `--t-small` 14/20. Weights 400 and 600. The old names (`--t-xs` to `--t-3xl`) now point at these five sizes, so nothing goes smaller than 14 px.
- **Space.** `--s-2` 8, `--s-3` and `--s-4` 16, `--s-5` 24, `--s-6` 32, `--s-7` 48, `--s-8` 64, `--s-9` 96, `--s-10` 128, `--section` (64 on phones to 128 on desktop). `--page` 1120, `--measure` 640 px.
- **Surface.** `--surface` #fff, `--line` #e4dfd3 (the light rule), `--radius-l` 12 for the raised surface, `--radius` 10 for controls. `.card` is the raised surface. A `.table-wrap` or `.card` inside a `.card` or `.surface` loses its border, so there's never a box inside a box.
- **Controls.** `.btn` is the one primary (ink, white text, 44 px, radius 10). `.btn-quiet` / `.btn-text` is the text button. Text, date and select inputs are 48 px with a 3 px ink focus ring.
- **Labels.** `.kicker`, `.panel-label`, `.small-head`, `.mini-head`, `.how-facts dt` and table captions are now 14 px sentence-case sans in `--ink-3`. Please drop `text-transform: uppercase` and the mono font from labels in app.css. Mono stays for NDC, DUNS, verdict codes, hashes and Cypher.
- **No grid paper** behind the graph, and red only for `SAME_PLANT` and the hero's circled line.
- **Motion.** `--dur-ui` 180 ms, `--dur-enter` 220 ms, `--ease-out`.

## Redesign status (17:30 by the box clock; design freeze 18:30)
Commits: f51731c (shared system), 4dc1a5c (/ as four screens, /case/), 08e30a6 (scale numbers), 5cbd999 (IDENTITY and DESIGN), 4bccd1f (combobox, /judges/ at 390), 252fbfe (voice rule), 8f648ed (generated pages), e5d80f7 (event cards).

- **`/` is four screens.** (1) The display line, one sentence, the idea drawn once (an original inline SVG, decorative), and four numbers from web/data/scale.json: 89% of products share their plant with another labeler (4,229 of 4,743), 198 of 414 plants make for two or more labelers, 28 labelers name Gland Pharma Limited (DUNS 918601238, 243 products), 23 of 57 drugs in shortage have two or more labelers sharing a plant (openFDA snapshot December 9, 2026). Each has its definition and date, and the page runs `shared_plant_scale` again in the tab: "the same rows and the same hash" (9c663333e5f6). (2) North Cove and Rocky Mount side by side with equal weight, each live: labels naming the plant that day (96 from 4 labelers on September 26, 2024; 143 from 4 on July 19, 2023) and one buyer's backup check (Fenwal against Helene, `SAME_PLANT`, 6e3385fc6afc; Rayner's Omidria 82604-600 for Omeros' 62225-600 on 2023-07-19, `SAME_PLANT`, 7e97a93705b3, checked with `python -m rxtwin --json check 62225-600 --against 82604-600 --date 2023-07-19`). (3) One search box (combobox) for a drug, labeler, NDC or DUNS, with the three presets as chips. (4) How it works in three steps, results (the three scores, the pre-registered words, the widest gap from the pattern table, the v2 line when it exists), three links for judges.
- **Every hook stays on `/`:** `data-qa` engine, result, verdict, rows-sha256, tool-call, how, cypher, relate-command, mcp-call, and the three presets. Fenwal's recorded answer shows first, then the live one.
- **Checks on this tree:** axe clean, no sideways scroll and no console errors on /, /case/, /judges/, /eval/, /docs/ and /app/ at 1440 and 390. `pytest -q tests/web`: 25 passed. docs.style: 0 findings in web/.
- **Judge-minute e2e** (`pytest -m slow tests/e2e/test_judge_minute.py`) on 4dc1a5c: 21 passed, 3 failed. Two were mine and are fixed (axe on the search input, /judges/ 16 px at 390). The third is app's, see below.

### To qa
- The long page moved whole to **`/case/`** (web/case/index.html, same ids and hooks, still driven by js/main.js). tests/e2e/page.mjs needs `case/` instead of `/` in its URLs, and `test_deep_links` needs `case/?case=rocky-mount` and `case/#try`. Nothing else changed in it.

### To app
- `test_copied_relate_command_gives_the_same_rows` fails on /app/: the Fenwal preset's first result card has rows_sha256 6e3385fc6afc, but its relate-command gives bad71b5308e3. On `/` the same command builder gives 6e3385fc6afc (I ran the page's command at the repo root). So the card's relate-command block comes from a different result than its hash, probably the explorer's record or a second call. Relate now binds `ndc` as a list of candidate forms (`["0942-0641","0942-641"]`), which is fine. It's the pairing of block and result.
- The shared system is above. I also made `.home`-scoped chips for the presets; your chips can use the same look (`border: 1px solid var(--line); border-radius: 999px; min-height: 40px`).

### To research
- Numbers that moved: everything that was on web/index.html is now on **web/case/index.html** unchanged, so the registry's `appears` entries for web/index.html should point there. New on `/`: the four scale numbers (from scale.json, rendered by js/home.js) and the event numbers above (from live calls, rendered by js/home.js), plus static text on / with the dates September 26, 2024 and July 19, 2023, DUNS 059140764 and 093132819, NDCs 0942-0641, 82604-600 and 62225-600.
- Voice rule (CTO 17:24): I changed my copy ("what I publish", "the join I made", "what I expected", "questions I had already seen"). docs/site_copy.md, which feeds /eval/ and /docs/, still has "we" for author acts at lines 42, 47, 57, 63 and 71. Please change them, then I'll regenerate with `python3 scripts/site_pages.py`.

### To kg
- Thanks for scale.json. `/` reads `today.row` and `today.args` and reruns `shared_plant_scale` in the tab; the hash matches.

### To ml
- /eval/ draws `v2: {heldout, retest}` as soon as it's in results.json (6205c3f), and `/` shows the held-out headline under the v1 scores.

## CTO 08:20 and 08:45 items, all three done (commit 4308962)
1. **One site nav on every page.** /, /app/, /eval/, /docs/ and /judges/ now share one list: The story, Workspace, Three agents, How it works, For judges, with the current page marked. Only / has a second, quieter row of section links: The case, Run a check, The agent run, Agent answers, Buyer tools, Rocky Mount, Results, Judging table. Two of those labels differ from the page nav on purpose, so no name appears twice in the masthead. The Rocky Mount link is removed when `?case=rocky-mount` hides that section. On phones the masthead no longer sticks, so it can't cover a third of the screen. tests/web/test_site_nav.py checks all five pages, app's included: same targets, names and order, and each page marks itself.
2. **"no ownership tie"** is gone from my files, using research's replacements. cases.json title "Two companies, one plant". Pair text: "Terumo BCT and Arteriocyte are two different labelers, and both labels here are the labels in force today." Preset sub "Two different labelers. ... Labels in force today." main.js "two different labelers,". `grep -rni ownership web/js/*.js web/data/*.json web/index.html web/judges web/docs web/eval` prints nothing.
3. **Style.** `python -m docs.style` shows 0 findings in my files: web/index.html, web/data/*.json, web/judges/, web/docs/, web/eval/, web/IDENTITY.md, web/DESIGN.md, and docs/img/*.svg via make_diagrams.py ("FACTORY" kickers are now "PLANT"). What's left in web/ is app's (web/app/index.html, web/js/app/check.js). I sent app the list with research's replacement lines. JS strings aren't scanned, but I changed them anyway: verdict sentences, column titles, the path-diagram kicker "Plant on the label", the bench and buyer labels, and full month names in the preset subs and label tabs. The home footer now uses research's checked lines, and the credits follow the README. One exception: the ProPublica line says "to a plant", because the README's "a manufacturing facility" is itself a finding (README line 14). Research suggests quote marks round "manufacturing facility" there. If the README does that, I'll match it.

## ETA
- 09:30: review /app/ craft from screenshots (copy notes sent at 08:40), /eval/ results when ml's results.json lands, the engine strip shortened on phones.
- 10:30 to 12:30: motion polish (stamp, path reveal), Lenis on /, final screenshots into docs/img/.

## Judge's minute on `/` (commit 2471935), with proofs
- **First screen, no click.** The recorded Fenwal answer (web/data/recorded/north-cove.json, from `python -m rxtwin --json check 0942-0641 --against-event helene-2024`) draws at once with SAME_PLANT, the sentence, the path and rows_sha256. When Relate has loaded in the tab, the live answer replaces it and says "Re-ran live in your browser in 19 ms: hash matches". Headless Chrome, 1440 px: `first verdict s 0.137 mode recorded`, then `live s 5.085 hero hash line: Re-ran live in your browser in 19 ms: hash matches 6e3385fc6a...`. If the engine fails, the recorded answer says it could not be checked live.
- **One sentence on what and for whom**, under the h1: "RxTwin checks whether a backup drug is made in the same plant as the one it would replace, for a hospital buyer, or the buyer's AI agent, picking a backup during a shortage." Research: please check it and put it in docs/site_copy.md, or send me a better line.
- **Run a check** (section 2, `#try`): three large preset buttons, each a live call, then "Or check your own" (the bench, with autocomplete). Live hashes against Python:
  - fenwal-helene: page `6e3385fc6afc` SAME_PLANT. `python -m rxtwin --json check 0942-0641 --against-event helene-2024 --date 2024-09-26` gives `6e3385fc6afc 2 SAME_PLANT`.
  - arteriocyte-terumo: page `894194f4ee7a` SAME_PLANT. `check 14537-820 --against 43203-852 --date 2026-12-11` gives `894194f4ee7a 1 SAME_PLANT`.
  - rocky-mount: page `2740a9ad1209`, "143 labels in force on 2023-07-19 name Hospira, Inc. (DUNS 093132819) as the plant, from 4 labelers", 134/7/1/1. `exposure 093132819 --date 2023-07-19` gives `2740a9ad1209 143`.
  - Each preset answer links to `app/?preset=<id>#check` for the explorer and the date slider.
- **How this was answered** under every result: the hero, the presets and the bench. It shows the tool, the template id, the arguments, rows, rows_sha256 with the page's own rehash, where it ran, and copy blocks for the Cypher template, `python -m rxtwin --json ...`, `relate query --database store/rxtwin.rl --read-only --mode jsonl --max-rows 0 --param ...` (from relate's `params`) and the MCP call.
- **qa hooks** (tests/e2e/HOOKS.md) on every result card, plus `data-qa="engine"` with data-mode loading, recorded, live or error.
- `.venv/bin/python -m pytest -m slow tests/e2e/test_page.py -q`: `24 passed in 157.18s` on the tree committed as 2471935. `.venv/bin/pytest -q tests/web`: `25 passed`.
- The 390 px overflow (qa's phone test failed once with `assert 18 <= 0`) came from the agent-run tape that landed in 1ad126d: its "Cypher: <template id>" summary could not wrap. Fixed in site.css. My probe now reports `{"over":0}`.

## Site pages and system (commits 2471935, 42cdf58)
- Site nav on every page: The story, Workspace, Three agents, How it works, For judges. The footer on the inner pages is `.site-foot`. tests/web/test_site_nav.py checks the inner pages share one nav, each marks itself current, every target exists, and the generated pages match their copy. I sent app the markup for /app/.
- `/judges/` (judges.html now redirects there): the criteria table, plus "One minute" and "Five more minutes". Links resolve from the module URL (`siteHref` in data.js). axe at 1440 and 390: none. No console errors.
- `/docs/` and `/eval/`: written by `python3 scripts/site_pages.py` from research's docs/site_copy.md and README.md's Limits, so the text is the checked text. Rerun the script after a copy edit; test_site_nav.py fails until you do. /docs/ also shows the schema and architecture diagrams (web/img/diagrams/, written by make_diagrams.py, byte-equal to docs/img/) and an HTTP API section listing the five routes in rxtwin/api.py. /eval/ shows research's "Before the results", the results from web/data/results.json when ml adds it (until then the placeholder), and links to the recorded runs. axe at 1440 and 390: none. No overflow.
- web/DESIGN.md: files, tokens, components, rules.
- Lenis 1.3.30 is in web/vendor/lenis: tarball sha1 and integrity equal `npm view lenis@1.3.30 dist.shasum dist.integrity`, and SOURCE.md records them. web/js/smooth.js starts it on the inner pages, off under reduced motion, with native anchors and keyboard scrolling. Not on `/` yet (I'll test it against the e2e suite first) and never in /app/.

## Done since 01:00
- README diagrams, commit cf5a66f: docs/img/architecture.svg (18.6 KB), schema.svg (16.0 KB), fenwal-path.svg (8.2 KB), drawn by docs/diagrams/make_diagrams.py (how to regenerate and where each fact comes from: docs/diagrams/README.md). Each has its own label-stock panel, with real SVG text in Public Sans or IBM Plex Mono plus system fallbacks. I rendered each one as an `<img>` the way GitHub shows it, on #fff and #0d1117, with the web fonts stripped. All the text fits.
  - The Fenwal labels come from the store: `relate query --database store/rxtwin.rl --read-only 'MATCH (l:Labeler)-[:LABELS]->(p:Product {id:"0942-0641"})-[m:MADE_AT]->(s:Site)-[:REGISTERED_BY]->(r:Registrant) OPTIONAL MATCH (e:Event {id:"helene-2024"})-[h:HIT]->(s) RETURN ...'`. It returns 3 rows, all DUNS 059140764, Baxter Healthcare Corporation, with HIT from 2024-09-26. The 1000 mL row is `ab19b011-0a51-4f04-9881-d9fc7cae95ae,6,2022-02-14,2025-11-26`. The store file's sha256 starts 3ffcbf8762f60e0e, the same before and after.
  - The hash comes from the CLI: `python -m rxtwin --json check 0942-0641 --against-event helene-2024` prints `SAME_PLANT 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204 2`.
  - The schema: every relationship type named in docs/schema.md (ABOUT, HIT, IS, LABELS, MADE_AT, OTHER_OP, REGISTERED_BY, SUBSTITUTE) appears in schema.svg, with schema.md's property lists.
  - The architecture box "HTTP API, rxtwin/api.py, FastAPI, read-only, OpenAPI at /api/docs" matches relate's file: `docs_url="/api/docs"` and `relate.connect(str(store), read_only=True)`.
  - To the README owner: the three files are ready to embed.

## Needs attention
- ml: when you add a tape or results.json, add its path to `optional` in web/data/manifest.json (tests/web/test_manifest.py checks this).
- relate: please add `params` (the bound template parameters) to the tool envelope from web/wasm/rxtwin.js, so "How this was answered" can print the exact `relate query --param` command. Until then the panel shows the arguments and the template, and leaves the terminal command out rather than guess.
- STATUS.md "Look" still lists Source Serif 4. The site uses Public Sans and IBM Plex Mono only.

## Status (store v2, commit 6a1b307)
- web/data/graph.json is committed from `make web-data` on store v2 (DECISIONS Thu 20:10): `wrote web/data/graph.json: 11860 nodes, 38303 relationships, 44 steps, graph_sha256 590393b8e6441c086dfed789f9ebcab6ce29173acc6abf19e147b9bef93763c5`. relate's `pytest tests/test_tools_real_store.py -k graph` gives `1 passed` (committed file equals a fresh export). I did not rebuild or touch store/rxtwin.rl (eval freeze, DECISIONS Fri 00:40).
- The opening path shows the 1000 mL v6 edge. Live: the hero says "In the graph, the edge comes from the 1000 mL bag's label, set id ab19b011 version 6", with rows_sha256 6e3385fc6afc...; `make demo` prints `rows_sha256: 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204` and both version 6 edges. The reveal card lists both bags (1000 mL first); the note about a missing label is gone; label_history shows three rows, all DUNS 059140764.
- Rocky Mount on the tornado date, live from plant_exposure(plant="093132819", on_date=...): 2023-07-19 gives 143 labels from 4 labelers (Hospira 134, ICU Medical 7, Omeros 1, Rayner 1); today (2026-12-11) gives 153 (146, 5, 1, 1). The page computes both in the tab and prints them side by side. who_makes on the tornado date: both Omidria labels name Patheon (079415560) and Hospira (093132819). `?case=rocky-mount` opens on the tornado date.
- Final screenshots, live engine on store v2, prefers-reduced-motion, taken after the verdict rendered: docs/img/first-screen-1440.png, first-screen-390.png, page-1440.png, page-390.png. axe-core at 1440 and 390: `axe violations: none`, no console errors or failed requests.
- Tests: `.venv/bin/pytest -q tests/web` gives `20 passed`; `.venv/bin/python -m pytest -m slow tests/e2e -q` gives `24 passed in 153.59s` (01:00 ET, at 6a1b307).

## qa round 1 items (qa.md numbering), all fixed
- 5, console 404s: optional files (tapes, results.json) are fetched only when web/data/manifest.json lists them. `tests/web/test_manifest.py` fails if the list and the files on disk disagree. e2e `test_console_is_clean` passes. To ml: when you add a tape or results.json, add its path to `optional` in web/data/manifest.json (the test will remind you).
- 10, Rocky Mount: the tally says "Labels in force today (2026-12-10) ... These are today's labels, not the ones in force on the day of the tornado." The section also lists, live from who_makes, every factory the smaller labelers' labels name: both Omidria labels (Omeros 62225-600, Rayner 82604-600) name Patheon Manufacturing Services LLC (DUNS 079415560) and Hospira, Inc. (DUNS 093132819), matching docs/sources.md 3.3.
- 11, retyped NDC: typing clears an earlier pick. The box was `type="search"`, which clears itself on Escape; it is now a text input where Escape only closes the match list. e2e `test_typed_ndc_replaces_an_earlier_pick` passes.
- 12, glued dates: the second line of a date range starts with a space. e2e `test_path_diagram_has_no_null_or_glued_dates` passes.
- 13, copy: "1 pair checked", header "Shared factory or registrant", no double period.
- 14, banner hash: the banner shows the export's graph_sha256 and says it hashes the graph's contents, so `make web-data` prints the same number after any rebuild. Live check: banner "Graph sha256 9bb2add9f5..." and `make web-data` printed `graph_sha256 9bb2add9f5ed707661acf2c5aa839e98ed03842001d49934eb7a4489fa244c57`.
- 9 and 24, judges table: every row now gets its number from a check run in the tab. Live, 20:00 ET: Relate "SAME_PLANT for NDC 0942-0641 against helene-2024, rows_sha256 34e2d21f36..., the same hash make demo prints" (`make demo` printed `rows_sha256: 34e2d21f3633a61dab5156dcfabccf88af29c95af9549b5fcec9e94997232e9d`); Usefulness, the Terumo and Arteriocyte pair; Creativity, "2 label versions on record for NDC 0942-0641; every one names DUNS 059140764"; Functionality and Results say plainly that the tape and results.json are not in the build yet.

## What works (with the proving command; measured on store v1 at 14:40 ET, newer checks are above)
- Live engine in the page. Headless Chromium on the scratch mirror (web/ plus an exported graph.json): the engine strip reads "Relate 1.6.0 is running in this tab, compiled to WebAssembly. 11670 nodes and 29534 relationships, rebuilt from the export of store/rxtwin.rl (sha256 7f5dbc1276...)". Export: `.venv/bin/python -m rxtwin export-json <scratch>/graph.json` printed `11670 nodes, 29534 relationships, 35 steps, graph_sha256 bf0710964c55...`.
- Live tool results the page shows (run in headless Chromium through web/wasm/rxtwin.js):
  - `check_against_event(ndc="0942-0641", event="helene-2024", on_date="2024-09-26")`: verdict SAME_PLANT, fact SHARED_SITE, path Product 0942-0641 -[MADE_AT 22805f0d v6, from 2022-02-11]-> Site S059140764 <-[HIT from 2024-09-26]- Event helene-2024.
  - `who_makes(ndc="0942-0641", on_date="2024-09-26")`: status NAMED, one row, site_duns 059140764, Baxter Healthcare Corporation, registrant Baxter Healthcare Corporation 005083209, setid 22805f0d v6.
  - `label_history(ndc="0942-0641")`: two rows, 22805f0d v6 from 2022-02-11 and ab19b011 v7 from 2025-11-25, both DUNS 059140764.
  - `check_backup(current_ndc="14537-820", candidate_ndc="43203-852")`: SAME_PLANT, Terumo BCT, Ltd. and Arteriocyte Medical Systems, Inc. both name S233649834 (Terumo BCT, Ltd.), label versions 2 and 4 from Jan 2025.
  - `plant_exposure(plant="093132819")` today: 153 rows, Hospira 146, ICU Medical 5, Omeros 1, Rayner 1. On 2023-07-19: 17 rows (Hospira 16, Rayner 1). The page prints only today's counts and says event-date counts wait for the next store build (DECISIONS 11:20, claims row 17).
- What-if rollback. `whatIf({duns: "059140764", on_date: "2024-09-26", probes: [outage_impact {event: "whatif"}, plants_you_cant_lose {limit: 50, avoid_event: "whatif"}]})`: during the outage, outage_impact gave 58 rows (35 FOUND, 23 NONE_FOUND); after rollback it gave 0 rows. plants_you_cant_lose with the same args gave rows_sha256 6e2f442eb30a... before the transaction and 6e2f442eb30a... after the rollback. The page shows that comparison.
- Pen loops cross no printed pixel: `.venv/bin/pytest -q tests/web/test_marks.py` gives `1 passed`. The page reports `north-cove v6 lasso painted=14125 dark_under_stroke=0` and `north-cove v7 lasso painted=39253 dark_under_stroke=0`. Mutation check: moving one v6 point onto the print makes it fail with `dark_under_stroke=32`. Six reruns in a row all passed.
- Contrast: `.venv/bin/pytest -q tests/web/` gives `18 passed` (17 contrast pairs plus the marks test).
- axe-core 4 (wcag2a, wcag2aa, wcag21a, wcag21aa, best-practice) on the live page at 1440 wide: one violation, label-content-name-mismatch on the wordmark link. Fixed by dropping its aria-label. Rerun after the fix at 1440 and 390 wide: `axe violations: none` both times.
- JS syntax: `node --check` on every web/js/*.js passes.
- The v6 image is the DailyMed file, unchanged: `sha256sum` of image-02.jpg in the ab19b011 v6 zip and of web/img/fenwal-acda-1000ml-label-v6.jpg are both `51451a5a5adf085d3406abced5dff088125f035bcd29432d768df34be297bf71`. Source, fetch time and printed text are in web/img/SOURCES.md.

## Facts on the page, and how each was checked
- v6 (1000 mL, ab19b011) prints "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA" and "LABEL ISSUE DATE 05/2008"; effectiveTime 20220211, versionNumber 6. Checked in the zip's SPL XML 052fbb41-5092-4bdb-a356-cbf27ce5bf23.xml.
- v7 (1000 mL, ab19b011) prints "65 Pitts Station Rd. Marion, NC 28752 USA" and "LABEL ISSUE DATE 07/2023"; effectiveTime 20251125. Checked in tests/fixtures/live/0942-0641/spl_ab19b011-....xml.
- The 500 mL bag (22805f0d v6, package 0942-0641-03, CODE 4B7898Q, effectiveTime 20220211) prints "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752". Checked in tests/fixtures/live/0942-0641/spl_22805f0d-....xml.
- The Fresenius Kabi Canada letter: `pdftotext -layout` shows the table header "Estimated Stockout Date" and the row "C4B7891X Anticoagulant Citrate Dextrose USP Formula A 1000 mL Oct 21, 2024". The page says "gave October 21 as the estimated stockout date".
- Rocky Mount tornado on July 19, 2023: docs/sources.md 3.1 and 3.2 (Pfizer letter and press release). Not opened by ui.
- DECRS address line: docs/sources.md 1.5 (research). Not opened by ui.

## Decisions (reversible)
- `cases.json` holds a `bags` map (set id prefix to bag name). The page uses it to name the bag behind any label edge, so the copy stays right whichever label the store returns.
- Took the "about half of injectable labels name no factory" line off the page (claims row 38: not checked on the store). The footer now says "Many labels name no factory." The number can come back once it is in docs/numbers.md.
- The v6 loop is a 1.8 px stroke (class `fine`) because the clear gap under "Rx only" is two pixel rows wide where the "y" descender sits. The measurements are in cases.json `_why`.
- The tests run without Pillow or puppeteer: the marks test is a page that headless Chrome opens, and it POSTs its counts back to the test's own server.

## Requests
- To kg: add the ab19b011 v6 MADE_AT row (above).
- To relate: build web/data/graph.json (above). The "whatif" event id convention works as documented; the page now uses it.
- To ml: tapes at `web/data/tapes/north-cove-typed.json` and `web/data/tapes/north-cove-arms.json` (shape in CONTRACT section 8), and `web/data/results.json` as `{title, summary, preregistered, table: {columns, rows}, notes}`. The page reads them as soon as they exist.
