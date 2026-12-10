# QA report

What a judge would hit, checked from a fresh clone and a clean browser. Each row names the command that shows it. Status: pass, fail, open (waits on work in progress), or n/a.

Round 1, Thu Dec 10 2026, 14:30 ET (rows 7 and 8 rechecked 15:00 ET at HEAD ac973a2). Repo HEAD 5061b75, store v1 (`store/rxtwin.rl` sha256 7f5dbc12...b52b5b9c), Relate v1.6.0, Python 3.13.5, Chrome on Linux. The page was tested from the working tree, because the committed page cannot start its engine (row 7).

Clean shell for every make command: `env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin make <target>`, in `git clone /workspace/relate/product <scratch>/clone`.

| # | Check | Command | Result | Owner | Status |
|---|---|---|---|---|---|
| 1 | Setup from a fresh clone | `make setup` | 14.4 s, no errors | CTO | pass |
| 2 | Fenwal verdict and path | `make demo` | 0.26 s. `Verdict: SAME_PLANT`, on 2024-09-26, path to DUNS 059140764 and the HIT from helene-2024, rows_sha256 d3a66e8a... Cites set id 22805f0d v6 (500 mL); DECISIONS names ab19b011 v6 (1000 mL), which only exists from store v2 | relate, kg | pass (recheck on v2) |
| 3 | Live recheck | `make verify` | 1.4 s, `VERIFIED against live agency records`. Leaves 3 tracked files modified (tests/fixtures/live/0942-0641/*.meta.json) | relate | pass, dirties the clone |
| 4 | Every test | `make test` | ac973a2: `111 passed, 2 skipped in 15.36s` (5061b75: 93 passed) (skips: raw DECRS absent in a clone; Chrome test needs `npm ci` in tests/wasm, then 7 of 7 pass) | all | pass |
| 5 | Store rebuild | `make store` | 0.23 s, same counts (11,670 nodes, 29,534 relationships), same demo hash. The file's sha256 differs on every build (3 builds, 3 hashes); the export's graph_sha256 is the same (bf071096...) | kg | pass, store hash not repeatable |
| 6 | Other make targets | `make replay`, `make numbers`, `make eval-check` | `No module named rxtwin.agent.replay`, `docs.numbers`, `eval.run`: not committed yet. The page's judges table already points at `make replay` and `make numbers` | ml, CTO | open |
| 7 | Page from a clone | `make web`, open http://localhost:8000 | ac973a2: `make web` now runs `make web-data` first (good), but it still crashes: `TypeError: Object of type date is not JSON serializable`, `make: *** [Makefile:29: web-data] Error 1`. relate's fix in rxtwin/export.py is still uncommitted | relate | fail |
| 8 | Typed-tools MCP, README line | `claude mcp add rxtwin -- <repo>/.venv/bin/python -m rxtwin serve-mcp --store <repo>/store/rxtwin.rl`, then `claude mcp get rxtwin` | ac973a2 (pyproject, `pip install -e .`): Connected, as written. Real stdio client from /tmp: 11 tools, check_backup and check_against_event return rows, a DETACH DELETE is refused (query_type w). Was `No module named rxtwin` at 5061b75. Setup leaves `rxtwin.egg-info/` untracked: add it to .gitignore | CTO | pass |
| 9 | Relate MCP, README line | `claude mcp add rxtwin-cypher -- relate serve --database <repo>/store/rxtwin.rl --read-only --mcp stdio` | Connected. Real stdio client: `relate-mcp 1.6.0`, get_schema and read_cypher work, a DETACH DELETE is refused | relate | pass |
| 10 | Page engine, live | tests/e2e (below) | Ready in about 5.5 s at 1440 and 390 px, 11,670 nodes and 29,534 relationships | relate, ui | pass |
| 11 | Loading banner | tests/e2e | 15:10 rerun: reads "Building the graph in this tab: step 5 of 35..." and so on. Was "[object Object]" | ui | pass (fixed) |
| 12 | Hero hash equals Python | tests/e2e | Page d3a66e8ac4... = `make demo` d3a66e8ac4dc... | relate, ui | pass |
| 13 | Console clean | tests/e2e | 404s on every load: data/tapes/north-cove-typed.json, data/tapes/north-cove-arms.json, data/results.json (twice) | ui, ml | fail |
| 14 | axe-core 4.14.1 | tests/e2e | 15:10 rerun: 0 violations at 1440 px. Was 1 serious (`label-content-name-mismatch` on `.wordmark`) | ui | pass (fixed) |
| 15 | Tools by hand | tests/e2e | All 7 forms run and every page hash equals the Python hash on the same arguments (check_backup twice, check_against_event, who_makes, nearest_independent_source, label_history, plant_exposure). Path labels glue dates: "2023-08-02to 2025-01-24" | ui | pass, 1 display bug |
| 15b | Typed NDC after a pick | tests/e2e `test_typed_ndc_replaces_an_earlier_pick` | Pick 0942-0641, clear the box, type 14537-820, run who_makes: the page runs `who_makes(ndc="0942-0641")`. bench.js keeps `state.a` from the old pick; typing never clears it. A judge sees an answer for the wrong product | ui | fail |
| 16 | Backup list CSV | tests/e2e | Sample, file upload (CRLF), tab separated, header row, package NDCs, unknown NDC (NOT_FOUND), bad lines ("Skipped lines 3, 4: not two NDCs."), all bad ("No pairs found.") and the CSV download all behave. "1 PAIRS CHECKED" should be singular | ui | pass |
| 17 | What-if outage | tests/e2e | North Cove (059140764): 75 labels, 23 with no independent source; "The transaction was rolled back. plants_you_cant_lose gives the same rows as before the outage, hash for hash."; the hero tool gives the same hash afterwards. Bad DUNS and an unknown DUNS give clear messages. It runs on today's labels and the page does not say which date | relate, ui | pass |
| 18 | Deep links | tests/e2e | `?case=rocky-mount`, `?case=nonsense` (falls back), `#try`, `?engine=sample` all load without page errors. Rocky Mount hero ends "Rayner Surgical Inc.." (double period) and runs on today's date (2026-12-10) | ui | pass, 1 typo |
| 19 | Keyboard | tests/e2e | 45 tab stops, skip link first, every form control reached, focus visible on all (date segments excepted) | ui | pass |
| 20 | Phone width, reduced motion | tests/e2e | No horizontal page scroll at 390 px; nothing animates with prefers-reduced-motion | ui | pass |
| 21 | Links | script over README.md, docs/, web/ | 0 missing local files. 43 remote URLs, 35 return 200. Explained: SEC (3) blocks scripts, `research/recheck.py` passes all three; NBER refuses this machine (noted in docs/sources.md); the FDA recovery page is 404 and docs/sources.md says so; 2 are URL templates; localhost | research | pass |
| 22 | Dashes and banned words | grep over README.md, docs/, web/ | 15:10: no em or en dashes; "UNLOCK" only as entry #288's name | all | pass |
| 23 | Numbers | docs/numbers.md | File does not exist yet. No number can be traced to a query | CTO, research | open |
| 24 | Judges table | page and README | Page: 4 of 5 rows say "See the section linked." README table is empty (TODO) | CTO, ui | open |

Latest page run (15:10 ET, working tree after ui commit 3446582): `21 passed, 3 failed in 199.95s`. Failing: test_console_is_clean (row 13), test_path_diagram_has_no_null_or_glued_dates (row 15), test_typed_ndc_replaces_an_earlier_pick (row 15b).

## How to rerun

- Fresh clone and make targets: the commands in the table, in a clean shell as above.
- The page, end to end: `(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q`. It serves web/ (exporting the store into a copy first if web/data/graph.json is missing), runs tests/e2e/page.mjs in headless Chrome with a clean profile, and compares every hash on the page with the Python tools on store/rxtwin.rl.
- Screenshots: docs/img/qa/page-1440.png and page-390.png.
