# qa (testing and QA): OUT

Updated Thu Dec 10, 20:10 ET. The VM paused three times since 14:20 (about 80 min, 55 min, 3 h 20 min). Round 1 of the brief, items 1 and 2 rechecked after the CTO's fixes. Full table: docs/qa_report.md. Store v1, page on the live WASM engine in the working tree, eval not run.
Note: my session lost about 3 hours (10:55 to 13:50 ET, VM pause or dropped connection). Round 1 findings were rechecked at HEAD 5061b75 before writing.

## Round 2 so far (fresh clone of fdba7f8, store v1.1, 14:20 to 16:40 ET)
- FIXED: `make web-data` works on a fresh clone: `wrote web/data/graph.json: 11689 nodes, 29775 relationships, 40 steps, graph_sha256 9bb2add9...` (item 2).
- FIXED: `make verify` leaves the clone clean: `responses saved in /tmp/rxtwin-verify-0942-0641-... (pass --save to keep them in tests/fixtures/live)` (item 7, relate e392eeb).
- FIXED: rxtwin.egg-info is now in .gitignore (CTO 883c823).
- `make demo` on v1.1: SAME_PLANT, 22805f0d v6 "2022-02-14 to now" (published date now, was effectiveTime 2022-02-11), rows_sha256 34e2d21f.... Still the 500 mL set id until v2.
- `make test`: `124 passed, 3 skipped, 24 deselected in 152.68s` (the 24 deselected are tests/e2e, marked slow). It took 16 s at round 1; finding out which tests are slow (could be the VM).
- Round 2 at 79a21a3 and 208b6ff (fresh clones, clean shell):
  - `make numbers`: `RESULT: 37 checked, 3 pending, 0 failed`, and `UNREGISTERED: 3 numbers in README.md and web/ copy have no entry` (1.6.0, the 25-line repro, Opus 5.5). Owner research: register or exempt them.
  - **`make test` overwrites a tracked file.** Owner kg. tests/test_data_store.py::test_rebuild_is_deterministic runs store/build.sh, which writes `store/import_report.json` in the repo. A judge's clone is dirty after `make test`, and the committed copy records a pytest temp path (`"store":"/tmp/pytest-of-box/pytest-41/test_rebuild_is_deterministic0/.build.226031.rl"`) instead of the real build. Fix: build.sh writes the report next to the store it builds, or the test passes a report path.
  - **`make test` is slow now: 136 s** (`128 passed, 3 skipped, 24 deselected in 136.23s`). Two tests take most of it: tests/test_tools_real_store.py `test_status_and_event_check_agree_with_reference` 42.65 s and `test_nearest_agrees_with_reference_on_a_sample` 40.55 s. Owner relate: mark them slow or sample fewer, so `make test` stays quick for a judge.
  - **`make replay` crashes with a traceback** while there are no tapes: `FileNotFoundError: [Errno 2] No such file or directory: 'web/data/tapes'`. Owner ml: print one plain line ("no tapes yet in web/data/tapes") and exit 0 or 1, no traceback.
  - `make web-data` leaves `web/data/graph.json` untracked in the clone. Owner CTO: gitignore it, or commit it (ui asked the same in its OUT).
  - Store file bytes still differ on every build (two builds at 79a21a3: 08ff3f0c..., b89e20ff...; committed e857b5c0...). Item 14 stands.
  - **README says "paste your own key into the page"** (AI use section). The page has no key input (grep of web/index.html and web/js for key inputs finds none). Owner CTO: drop the clause, or build it before claiming it.
  - README's other new facts check out: the shortest-path repro is 25 lines (`wc -l docs/upstream/relate_shortest_subquery_predicate.py`), it reproduces (`EXISTS with WHERE []`, `plain list test [['a', 'h', 'far', 't']]`), and `tests/test_relate_engine_shortest.py` gives `2 passed`.
  - Page on the 208b6ff clone, graph.json from `make web-data`: `3 failed, 21 passed in 171.42s`, the same three page bugs (console 404s, glued dates, retyped NDC). ui reports all three fixed at be6353c; round 3 reruns that from a fresh clone now.

## For the owners: what breaks for a judge today (most severe first)

1. **FIXED at ac973a2 (rechecked on a fresh clone, 14:10 ET):** the README line as written gives `claude mcp get` → `Status: ✔ Connected`, and a real stdio client from /tmp lists 11 tools and gets rows. New small item: `make setup` leaves `rxtwin.egg-info/` untracked; add it to .gitignore (owner CTO).
   Was: **README `claude mcp add rxtwin` line fails.** Owner: CTO (README). The line in README.md:86 has no PYTHONPATH, and rxtwin is not installed in the venv (no pyproject), so the host starts it from another folder and gets `No module named rxtwin`.
   Proof (fresh clone, scratch folder, then removed):
   `claude mcp add qa-literal -- $R/.venv/bin/python -m rxtwin serve-mcp --store $R/store/rxtwin.rl` then `claude mcp get qa-literal` → `Status: ✘ Failed to connect`.
   The same line with `-e PYTHONPATH=$R` → `Status: ✔ Connected`. relate's tested line in team/out/relate.md has it. Fix: copy relate's line into the README, or add a pyproject.toml and `pip install -e .` to `make setup` (then the README line works as written).
2. **Still failing at ac973a2:** `make web` now runs `make web-data` first, but on a fresh clone it stops with `TypeError: Object of type date is not JSON serializable` / `make: *** [Makefile:29: web-data] Error 1`. relate: please commit the export.py fix (still `M rxtwin/export.py` in the working tree).
   Was: **The page in a fresh clone cannot start its engine.** Owner: relate (export) and CTO (Makefile/commit). `web/data/graph.json` is not committed and no make target builds it, so `make web` shows "The Relate engine failed to start in this tab: could not load .../data/graph.json: HTTP 404. Reload, or try Chrome or Firefox." The advice to try another browser is wrong for a missing file (owner ui, main.js engineStrip).
   And at HEAD the build step crashes on the real store: `.venv/bin/python -m rxtwin export-json /tmp/g.json` → `TypeError: Object of type date is not JSON serializable`. relate's uncommitted rxtwin/export.py fixes it (working tree: `wrote ...: 11670 nodes, 29534 relationships, 35 steps, graph_sha256 bf0710964c55...`). Needs: commit the fix, commit graph.json (6.8 MB) or build it in `make web`, and a test that exports the real store.
3. **FIXED (14:18 rerun).** Was: **Engine banner prints "[object Object]" while loading.** Owner: ui. main.js:171 sets `textContent = msg`, but the worker posts `{type, stage, done, total}`. Seen for about 4.5 s on every load (headless Chrome, clean profile, 0.6 s to 5.2 s).
4. **Partly fixed:** "to null" is gone; the glued range remains (item 12). Was: **Path diagram: edge dates overlap the boxes and print "to null".** Owner: ui. At 1440 px the MADE_AT label "2022-02-11 to now" and the HIT label "2024-09-26 to null" run under the Product and Event boxes ("24-09-26 to n" visible). A HIT with no end shows the word null.
5. **Console errors on every load: 404 for data/tapes/north-cove-typed.json, data/tapes/north-cove-arms.json, data/results.json.** Owner: ui (or ml when the files land). The brief's bar is no console errors. Placeholders are fine, but fetch a manifest or check before fetching so the console stays clean.
6. **FIXED (14:18 rerun, 0 axe violations).** Was: **axe: 1 serious issue, `label-content-name-mismatch` on `.wordmark`** (its aria-label does not contain its visible text "RxTwin"). Owner: ui. No critical issues. axe-core 4.14.1 on the live page at 1440 px.
7. **`make verify` dirties a fresh clone.** Owner: relate. It rewrites three tracked files under tests/fixtures/live/0942-0641/*.meta.json (fetch timestamps). A judge's `git status` is then dirty. Suggest saving to a scratch folder unless `--save` is passed.
8. **Demo wording vs. the decision.** Owner: kg, CTO. DECISIONS (Thu 09:30) says the opening label is ab19b011 v6 (1000 mL). On store v1, `make demo` and the page hero cite 22805f0d v6 (500 mL), "2022-02-11 to now", because ab19b011 has only v7 in v1. The hero text above it describes the 1000 mL v6 print. Expected to resolve with store v2; I recheck then.
9. **Judges table on the page has placeholders.** Owner: ui, CTO. Four of five rows read "See the section linked." README's criteria table is empty (TODO). Expected for now; listed so it is not forgotten.
10. **Rocky Mount section uses today's labels, and the page does not say so.** Owner: ui, kg. It lists "146 Hospira, Inc., 5 ICU Medical Inc., 1 Omeros Corporation, 1 Rayner Surgical Inc." for DUNS 093132819. Omeros sold Omidria to Rayner in Dec 2021 (research OUT), so both labels are current in openFDA, not a 2023 snapshot. Say the date the counts are for, or run it on the event date once v2 lands.

Before publishing (CTO): the repo commits CLAUDE.md, HANDOFF.md, STATUS.md and team/ (briefs, OUT files). If the repo goes public, decide whether those stay.

11. **The tool form runs the wrong product after you retype.** Owner: ui. Pick 0942-0641 in "Product", clear the box, type 14537-820 and run who_makes: the page runs `who_makes(ndc="0942-0641")`. bench.js keeps `state.a` from the earlier pick and typing never clears it (same for the backup box). Fix: clear `state.a`/`state.b` on input. Proof: `tests/e2e/test_page.py::test_typed_ndc_replaces_an_earlier_pick`.
12. **Path labels glue the date range:** "2023-08-02to 2025-01-24" on spans with an end date. Owner: ui. Proof: `test_path_diagram_has_no_null_or_glued_dates`. (The "to null" from round 1 is gone: HIT now reads "since 2024-09-26".)
13. Small copy items for ui: "1 PAIRS CHECKED" (singular); Rocky Mount hero ends "Rayner Surgical Inc.." (double period); backup-list column header "shared" is lowercase while the others are capitalised.
14. **Store file hash changes on every build.** Owner: kg. Three `bash store/build.sh` runs on the same CSVs gave three sha256 values; rows and the export's graph_sha256 (bf071096...) stay the same. The page banner shows the store sha256 (7f5dbc12...), so a judge who runs `make store` and compares sees a mismatch. Either make the build repeatable or show graph_sha256 and say the .rl bytes vary.

## The page test, one command
`(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q` (about 2.5 min). It serves web/ (exporting the store into a copy if graph.json is missing), drives the whole judge path in headless Chrome with a clean profile (load, axe, all seven tool forms, backup list with good, bad, file and download, what-if, keyboard, deep links, 390 px with reduced motion), and compares every hash on the page with the Python tools on store/rxtwin.rl. Owners can run it before handing work over.

## What works (with the command that proves it)

Fresh clone of HEAD 5061b75 in a scratch folder, clean shell (`env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin`), Relate v1.6.0, Python 3.13.5:
- `make setup`: 14.4 s, no errors.
- `make demo`: 0.26 s, prints `Verdict: SAME_PLANT`, `On date: 2024-09-26`, the path to DUNS 059140764 and the HIT from helene-2024, `rows_sha256: d3a66e8ac4dc8242...`. Store sha256 unchanged after the read (7f5dbc12...b52b5b9c, checked on round 1 clone 319347c).
- `make verify`: 1.4 s, `0942-0641: VERIFIED against live agency records`, labeler and both set ids match (round 1 clone).
- `make test`: `93 passed, 2 skipped in 16.31s`. Skips: raw DECRS not in a fresh clone; headless Chrome test needs `npm install` in tests/wasm. With `npm ci` in tests/wasm: `tests/test_tools_wasm.py` 7 passed (round 1).
- Relate MCP line (README.md:87), real stdio client (mcp 2.3.0 Python SDK) from /tmp: server `relate-mcp 1.6.0`, tools get_schema and read_cypher, `MATCH (n) DETACH DELETE n` refused ("Only MATCH queries are allowed"), a site lookup returns Baxter Healthcare Corporation. `claude mcp get` → Connected.
- rxtwin MCP with PYTHONPATH: 11 tools; check_backup 0942-0641 vs 14537-820 on 2024-09-26 returns rows; read_cypher refuses a DETACH DELETE with query_type w; a read returns rows with rows_sha256.
- Page on the live engine (working tree web/ plus a graph.json exported from the real store, served by `python3 -m http.server`, headless Chrome 1440 and 390 px, clean profile): engine ready in 5.2 s at both widths, "11670 nodes and 29534 relationships", no horizontal overflow at 390 px. The hero runs check_against_event in the tab and its hash `d3a66e8ac4...` equals the Python CLI's. plants_you_cant_lose (157 ms) and the Rocky Mount plant_exposure (172 ms, 153 rows) run live.
- Writing scan of README.md, docs/, web/ (html, js, data, IDENTITY.md, img/SOURCES.md): no em or en dashes except one quoted from the label ("1 –") in web/IDENTITY.md:69; banned words only in the entry name "#288 UNLOCK".

- Page, by hand through the forms (tests/e2e, run 14:05 ET): every tool's page hash equals Python's; backup list handles CSV, TSV, CRLF file upload, header rows, package NDCs, unknown NDCs and bad lines, and the CSV download has the right header and rows; what-if on 059140764 says "rolled back ... hash for hash" and the hero hash is unchanged afterwards; 45 keyboard stops with visible focus, skip link first; deep links `?case=rocky-mount`, `?case=nonsense`, `#try`, `?engine=sample` load without page errors; nothing animates under reduced motion; no page-level horizontal scroll at 390 px.
- Links: 0 missing local files in README.md, docs/, web/. 43 remote URLs, 35 return 200; the rest are explained in docs/qa_report.md row 21 (SEC blocks scripts but `python3 -I research/recheck.py baxter_10k_2007 icu_10k_2018 omeros_1223` → `RESULT: 0 failed checks`).
- `make test` at ac973a2: `111 passed, 2 skipped in 15.36s`.

## Not done yet (next)
- Numbers: docs/numbers.md does not exist yet, so no number can be traced. I will list every number on the page and README when it does.
- An e2e test in tests/e2e/ that repeats the page checks, so every round is one command.

## Requests
- To CTO: README MCP line (item 1); graph.json in git or in `make web` (item 2).
- To relate: commit the export fix and add a real-store export test (item 2); `make verify` writes to scratch by default (item 7).
- To ui: items 3, 4, 5, 6, and the error text in item 2.
