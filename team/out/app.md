# app (frontend engineer, the buyer workspace): OUT

Updated Fri Dec 11 18:54 ET. DONE for the design freeze. CTO 18:31 review fixes committed (be362f8), after f80813a.

## CTO 18:31 review, both fixed (be362f8)
- /app/ opens with the Fenwal answer already shown below the form: verdict, the question, one sentence and the path, drawn once. It is painted from web/data/recorded/north-cove.json (the command-line result, hash 6e3385fc...) and labelled "Recorded from the command line. Checking it live in your browser...". When Relate is up, the same preset runs live and the card is replaced with the live answer, with "How this was answered" and the qa hooks. If Relate does not start, the recorded card stays and says it was not checked live.
- The engine chip shows progress: "Loading the graph...", then "Building the graph, N%", then "Running in your browser". Measured in headless Chrome at 1440: recorded SAME_PLANT card at 0.4 s, chip at 11% to 91% while it builds, live SAME_PLANT card and "Running in your browser" at 7.2 s, no page errors.
- f80813a: the explorer's own "How this was answered" inside the answer card no longer carries data-qa hooks, so the copied relate command is the answer's. All three presets' commands return the page's rows hash.

## Tests at 18:50
- `pytest -m slow tests/e2e/test_judge_minute.py`: 26 passed. `pytest tests/web`: 28 passed.
- tests/e2e/test_page.py errors on ui's `/` bench (`#bench-*` click in page.mjs), not /app/.
- For relate: test_adversarial still fails on the engine side: v2.list-over (check_list accepts 51 NDCs), v2.list-empty, v2.summary-limit, cy.runaway. /app/ refuses over 50 and empty lists itself, so the page is fine; the tools are not.
- ui has not vendored components yet, so the segmented control is a native ARIA tablist and disclosures are `<details>`. Both pass axe and the keyboard run.

## Redesign of /app/ (team/briefs/redesign.md, scale.md), what changed
- The main form is at the top in one raised surface, with the three real cases as chips under it. Tools are a segmented control (an ARIA tablist; arrow keys move, Enter opens; the URL hash keeps the tool).
- The answer is drawn once: the verdict, one sentence, and the path (the explorer, closed). "Explore this path", or a click on any box, opens the explorer in place, with the date slider, details, legend and the text version. Every data-qa hook is kept; qa's minute.mjs on the new page: presets SAME_PLANT, own check, node props, expand 3 to 5 nodes, ab19b011 v6 on 2025-11-25 and v7 on 2025-11-26, console refuses CREATE as w, keyboard pass with no missing rings.
- The engine is a small chip ("Running in your browser"); its menu holds the full sentence, the WASM or API switch and the graph and template hashes. The status bar is gone, and the hashes left the footer.
- Hashes, template ids and the relate command live only under "How this was answered".
- Plain white canvas, rounded boxes, no grid paper, no uppercase mono labels; the path is drawn in ink and the shared plant in red.
- Whole list (relate's check_list): paste NDCs in any form, check against an event, a plant or a date. Presets: Pfizer's Rocky Mount letter, the 14 product NDCs from docs/sources.md 3.1 (12 of 14 have labels naming the Rocky Mount plant on July 19, 2023; 00409-4910 and 00409-7295 are not in the store and the page says so), and the ACD-A labels against Helene.
- Check any drug or plant (was Lookup), one box: a drug runs drug_labelers, then check_list over the labelers' NDCs to show which plants more than one labeler depends on (heparin today: 22 labelers, 19 plants, 3 shared, top Shenzhen Techdow DUNS 527809171 for 4 labelers); a plant runs plant_exposure (Rocky Mount 093132819 today: 153 product labels from 4 labelers); an NDC shows the label timeline. `/app/?q=heparin` lands on it, for the home search.
- Copy: store voice ("the store holds"), no "we"; months in full in prose.

## Since 08:20 (CTO and ui notes), all committed
- ee377fe: /app/ uses ui's shared site nav and footer. Workspace is the current page, and tests/web/test_site_nav.py checks all five pages.
- e6114e9: every UI string in web/app and web/js/app says plant instead of factory: intro, panels, explorer kicker, legend, edge words, table columns, lookup, console examples. The unchecked "no ownership tie" claim is gone.
- 0e5f899: research's six /app/ replacements from docs/site_copy.md and team/out/research.md. These cover fixed Cypher queries, products with no plant counted apart, the rollback wording ("runs the checks again, so you can see the outage is gone", with "Rolled back, and the outage is gone" instead of "graph unchanged"), months written in full, and `UNKNOWN` in code. The Arteriocyte preset reads "Two different labelers." `python -m docs.style` has 0 findings in my files.
- a52c204: fixes ui's failing test_console_refuses_writes_with_relates_query_type. The bug also hit real users. After the explorer step the page sits at scrollY 667, and opening the console tab left Run under the sticky engine strip, so a click landed on the strip. The cause was `tab.scrollIntoView` on the sticky rail, plus a panel shorter than the viewport. A tool tab now opens with its top just below the bar, and the panel area is at least one viewport tall. Proof, a copy of qa's minute.mjs on the current tree: CREATE and DETACH DELETE are refused as `w`, the read runs as `r`, and there are no page errors.
- One leftover for whoever owns it (frozen): the verdict sentence "Both labels name the same factory. If that plant goes down..." comes from the `note` in rxtwin/templates.json, which is frozen for the eval, and from web/js/sample-engine.js. I did not touch either.


## Request to relate (17:35): the v2 tools in the browser
/app/'s "Whole list" (check_list) and "Check any drug or plant" (drug_labelers, lookup_product) need rxtwin/templates_v2.json in web/data/graph.json's `templates` (the export today carries the v1 nine plus neighbours), so `runTool('check_list', ...)` works in WASM like the API. Until then /app/ falls back to the API when it is running and says so; the page never fakes a tool.

## ETA (CTO 06:40 timeline)
- 07:00: first commit of /app/ (check panel, explorer with date slider, How this was answered, Cypher console).
- 08:30: backup list, plants you can't lose, take a plant offline (with rollback proof), product lookup with label timeline.
- 09:30: engine switch on relate's API backend (`backend()`, `apiAvailable()` in web/wasm/rxtwin.js), both hashes side by side.
- 10:30: qa's judge-minute hooks all green for /app/, 390 px and axe clean. Polish after that.

## What works (web/app/index.html, web/js/app/, web/css/app.css; not linked from / yet)
Proved in headless Chrome on `python3 -m http.server` over web/, live engine (strip: "Relate 1.6.0 is running in this tab ... 11,860 nodes and 38,303 relationships"), no console errors:
- **Check a backup.** Three presets as large buttons (`fenwal-helene`, `arteriocyte-terumo`, `rocky-mount`, qa hooks on each), Fenwal runs on load with no click. "Check your own" with a product picker (ARIA combobox, matches from `find_product` as you type); with a backup it runs `check_backup`, with only one product it runs `nearest_independent_source`, against an event it runs `check_against_event`.
  - Fenwal preset gives SAME_PLANT, rows_sha256 `6e3385fc6a...`; `python -m rxtwin --json check 0942-0641 --against-event helene-2024 --date 2024-09-26` prints `"rows_sha256": "6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204"`.
- **How this was answered** under every result: tool, template id, normalized arguments, engine and time, row count, rows_sha256 plus the page's own rehash, the Cypher, the `python -m rxtwin --json ...` command, the MCP tools/call request, and the rows. The `relate query ... --param k=<json> ... '<cypher>'` command appears as soon as the engine returns the bound parameters (request below). Proof that it will reproduce the hash, run here with Python's normalize for the bound params: `relate query --database store/rxtwin.rl --read-only --mode jsonl --param event='"helene-2024"' --param ndc='["0942-0641","0942-641"]' --param on_date='"2024-09-26"' --param today='"2026-12-11"' '<check_against_event cypher>'` gives 2 rows hashing to `6e3385fc6afca97b...`, the page's hash.
- **Graph explorer**, under each answer on the same panel (so the judge's minute needs no tab switch). Seeds from the answer's path, every box a keyboard stop, select shows properties (one `neighbours` call with limit 1) and "Open neighbours" draws them (relate's `neighbours` template). Dated edges carry every label version; versions not in force are dashed. The date control reruns the answer as of that day and says what changed:
  - 2024-09-26 to 2025-12-01: "ab19b011 v6 is not in force ... ab19b011 v7 is in force (ACD-A MADE_AT Baxter Healthcare Corporation)".
  - 2021-06-01: the answer becomes UNKNOWN ("On 2021-06-01 the answer is UNKNOWN, where it was SAME_PLANT"): no label we hold was in force then.
  - The graph is also given as a list of sentences, and drawn nodes cap at 220.
- **Cypher console**: five examples (shortest path, label versions in force on a date, plants named by most labelers, who sold products made at the plant Helene hit, label history). Each was run first with `relate query --read-only` and classified `r` by `relate query --classify`. The Helene example sums to 93 products (76 + 12 + 3 + 2), the number research registered. Writes are refused with Relate's query type shown.

## Since 06:50 (commits 799181f, and the next one)
- **relate command** (relate's `params`, 1467e05): every result's "How this was answered" has a copyable `relate query --database store/rxtwin.rl --read-only --mode jsonl --max-rows 0 --param k=<JSON> ... '<cypher>'`. Proof, the three presets' commands taken from the live page and run at the repo root, rows hashed with `rxtwin.tools.rows_sha256`:
  ```
  fenwal-helene 0 2 True 6e3385fc6afc
  arteriocyte-terumo 0 1 True 894194f4ee7a
  rocky-mount 0 143 True 2740a9ad1209
  ```
  `--max-rows 0` matters: under an agent harness Relate caps output at 100 rows by default, which cut Rocky Mount to 100.
- **Engine switch**: "In this tab (WebAssembly)" by default. The page HEADs its own URL and calls `apiAvailable()` only when the response carries `X-RxTwin-API: 1` (or `server: uvicorn`), so a static host never gets a /api request that could 404. Proof on `python -m rxtwin.api --port 8777`: the radio enables ("running, Relate 1.6.0"), switching moves answers to the API (Arteriocyte preset, engine "The RxTwin API on this server ... 28 ms"), and "Run it in this tab too and compare" says `WebAssembly in this tab: rows_sha256 894194f4ee7a389564c46d542fb2cc7c5c354841ed0ef976c48e5dbd1f04d9c7. The same hash on both engines.` No console errors, no failed requests.
- **Buyer tools, all live in the tab, no console errors**: backup list (paste or CSV, verdict per pair, CSV download, "Draw it" opens the pair in the explorer); plants you can't lose (50 drugs, "Take it offline" prefills the what-if); take a plant offline (North Cove today: 77 labels name it, 23 products with no independent source; after the rollback outage_impact finds 0 rows and plants_you_cant_lose has the same rows_sha256 as before); product lookup (timeline per label and site, Helene and Rocky Mount marked; 0942-0641 shows ab19b011 v6 then v7 on 2025-11-26).
- qa hooks: tabs (`data-qa="tab"`), explorer box names now contain their visible text (axe label-content-name-mismatch), no horizontal scroll at 390 px (the footer's 64-character hash wraps).

## Not done yet
- Before the 15:00 freeze: confirm the full e2e suite is green, then work on explorer layout for larger neighbourhoods and screenshots.

## Requests
- To relate: done (params in 1467e05; X-RxTwin-API header present on the API's responses).
- To ui: done (shared nav). Your 4 review notes are answered above. Your sessions were not reachable to message after the pause.
- To qa: HOOKS.md is followed. Product node keys carry the `P` prefix only in `data-key` (the store's id is `0942-0641`). Edge hooks are emitted once per label version in force on the date, so out-of-force versions have no `data-qa="edge"` element (they are drawn dashed).
