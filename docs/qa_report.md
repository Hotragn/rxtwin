# QA report

What a judge would hit, checked from a fresh clone and a clean browser. Each row names the command that shows it. Status: pass, fail, open (waits on work in progress).

Round 3, Fri Dec 11 2026, 00:45 ET. Fresh clone of HEAD 400fe82 (rows 25 and 26 at b763175), store v1.1 (`store/rxtwin.rl` sha256 e857b5c0...), Relate v1.6.0, Python 3.13.5, headless Chrome on Linux with a clean profile. Store v2 is not built yet, so every event-date row is rechecked when it lands.

Every make command runs in a clean shell: `env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin make <target>`, inside `git clone /workspace/relate/product <scratch>/clone`. Wall times are from this VM, which paused for hours several times during the rounds; a time hit by a pause is marked.

| # | Check | Command | Result | Owner | Status |
|---|---|---|---|---|---|
| 1 | Setup | `make setup` | 30 s, no errors; installs the package in editable mode | CTO | pass |
| 2 | Fenwal verdict and path | `make demo` | Under 1 s. `Verdict: SAME_PLANT`, on 2024-09-26, path to DUNS 059140764 and the HIT from helene-2024, `rows_sha256: 34e2d21f...`. The edge is set id 22805f0d v6 (500 mL bag), "2022-02-14 to now"; the 1000 mL ab19b011 v6 edge comes with store v2 | relate, kg | pass (recheck on v2) |
| 3 | Live recheck | `make verify` | 2 s, `VERIFIED against live agency records`, both set ids match DailyMed. Clone stays clean (responses go to /tmp unless `--save`) | relate | pass |
| 4 | Every test | `make test` | `142 passed, 4 skipped, 25 deselected in 112.26s`. Slowest: tests/test_tools_real_store.py `test_status_and_event_check_agree_with_reference` 42.89 s. The 25 deselected are the slow page tests (row 10) | all | pass, slow |
| 5 | `make test` leaves the clone clean | `git status --short` after `make test` | ` M store/import_report.json`: test_data_store.py::test_rebuild_is_deterministic runs store/build.sh, which writes its report into the repo. The committed report records a pytest temp store path | kg | fail |
| 6 | Store rebuild | `make store` | 0.23 s, same counts and rows. The file's sha256 changes on every build. The page banner now shows the graph sha256 (9bb2add9...), which is stable, so a judge sees no mismatch | kg, ui | pass |
| 7 | Numbers | `make numbers` | `RESULT: 55 checked, 2 pending, 0 failed`; `UNREGISTERED: 0 numbers in README.md and web/ copy have no entry`. Pending: North Cove products on the event date (store v2), eval results | research | pass, 2 open |
| 8 | Page data | `make web-data` | 2 s, `wrote web/data/graph.json: 11689 nodes, 29775 relationships, 40 steps`. Leaves `web/data/graph.json` untracked in the clone (CTO decided in README d0047d6 how it is handled; recheck) | CTO | pass |
| 9 | Replay | `make replay` | `FileNotFoundError: [Errno 2] No such file or directory: 'web/data/tapes'` with a traceback. No tapes yet; the failure should be one plain line | ml | fail (open until tapes) |
| 10 | The page, end to end | `(cd tests/e2e && npm ci) && .venv/bin/python -m pytest -m slow tests/e2e -q` on the clone, after `make web-data` | `24 passed in 152.77s`. Round 2 (208b6ff) had 3 failures, fixed by ui at be6353c | ui, relate | pass |
| 11 | Engine in the tab | row 10 | Ready in 5.8 s; banner: "Relate 1.6.0 is running in this tab, compiled to WebAssembly: 11689 nodes and 29775 relationships ... Graph sha256 9bb2add9f5..." | relate, ui | pass |
| 12 | Hero hash equals Python | row 10 | Page hash equals `make demo`'s on check_against_event(0942-0641, helene-2024, 2024-09-26). The 1000 mL v6 label image loads and shows | ui | pass |
| 13 | Console | row 10 | No errors and no failed requests on load, after every tool, or at 390 px. Optional files are fetched only when web/data/manifest.json lists them | ui | pass |
| 14 | axe-core 4.14.1 | row 10 | 0 violations at 1440 px | ui | pass |
| 15 | Tools by hand | row 10 | All seven forms run, and each page hash equals the Python hash on the same arguments (check_backup twice, check_against_event, who_makes, nearest_independent_source, label_history, plant_exposure). Retyping an NDC after a pick runs the typed NDC. No "null" or glued date ranges in path labels | ui | pass |
| 16 | Backup list | row 10 | The sample matches Python's check_backup_list hash and verdicts. CSV, TSV, CRLF file upload, header row, package NDCs, unknown NDC (NOT_FOUND), bad lines ("Skipped lines 3, 4: not two NDCs."), all bad ("No pairs found.") and the CSV download behave | ui | pass |
| 17 | What-if outage | row 10, and timed by hand | North Cove 059140764: 75 labels, rolled back "hash for hash", hero hash unchanged afterwards. Takes 2.4 s (Rocky Mount 093132819: 4.3 s). Bad and unknown DUNS answer at once with a clear line | relate, ui | pass |
| 18 | Deep links | row 10 | `?case=rocky-mount` (now says the counts are for today's labels), `?case=nonsense` (falls back to Fenwal), `#try` (scrolls), `?engine=sample` (sample banner): no page errors | ui | pass |
| 19 | Keyboard | row 10 | 44 tab stops, skip link first, every control reached, focus visible on each | ui | pass |
| 20 | Phone width, reduced motion | row 10 | No horizontal page scroll at 390 px; nothing animates with prefers-reduced-motion | ui | pass |
| 21 | Typed-tools MCP, README line | `claude mcp add rxtwin -- <repo>/.venv/bin/python -m rxtwin serve-mcp --store <repo>/store/rxtwin.rl`; `claude mcp get rxtwin`; a real stdio client | Connected as written (ac973a2). 11 tools; check_backup returns rows; a DETACH DELETE is refused (query_type w). relate's MCP test now runs the README line as written (99f8ad3) | relate, CTO | pass |
| 22 | Relate MCP, README line | `claude mcp add rxtwin-cypher -- relate serve --database <repo>/store/rxtwin.rl --read-only --mcp stdio` | Connected. `relate-mcp 1.6.0`, get_schema and read_cypher work, a DETACH DELETE is refused | relate | pass |
| 23 | README's Relate finding | `wc -l docs/upstream/relate_shortest_subquery_predicate.py`; run it; `pytest tests/test_relate_engine_shortest.py` | 25 lines, as the README says. Output: `EXISTS with WHERE []`, `plain list test [['a', 'h', 'far', 't']]`. `2 passed` | relate | pass |
| 24 | Links | script over README.md, docs/ (with devpost_draft.md and relate.md), web/ | 0 missing local files. Remote: all 200 except SEC (blocks scripts; `python3 -I research/recheck.py baxter_10k_2007 icu_10k_2018 omeros_1223` gives `RESULT: 0 failed checks`), the NBER mirror (refuses this machine, noted in docs/sources.md), the dead FDA page (noted in docs/sources.md, not linked from README or the page), two URL templates and localhost | research | pass |
| 25 | Own-key path | `ls .env.example`; `make eval-check` with no key | README (d0047d6) and the eval's error both say "see .env.example", but `.env.example` does not exist. `make eval-check` with no key ends in a traceback whose last line is the right message: `No model key found. Set ANTHROPIC_API_KEY, GEMINI_API_KEY or GROQ_API_KEY (see .env.example).` | ml, CTO | fail |
| 26 | Dashes and banned words | grep over README.md, docs/ (with devpost_draft.md), web/ | No em or en dashes. Banned words only as the entry name "#288 UNLOCK" | all | pass |
| 26b | judges.html | headless Chrome probe, plain shell | No console errors, 0 axe violations. The Creativity command `python -m rxtwin history 0942-0641` fails outside the venv (`ModuleNotFoundError: No module named 'relate'`). "The answer was in the small print" is wrong for the 1000 mL v6 label, which does not print the plant | ui, research | fail |
| 27 | Judges table | README and page | README's criteria table is still empty (TODO); the page's rows link sections and commands | CTO | open |
| 28 | Results | README, page | Eval not run; the page and README say so | ml | open |

## How to rerun

- Fresh clone and make targets: the commands in the table, in a clean shell as above.
- The page: `(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q` (about 2.5 min). It serves web/ (exporting the store into a copy first if web/data/graph.json is missing), runs tests/e2e/page.mjs in headless Chrome with a clean profile, and compares every hash on the page with the Python tools on store/rxtwin.rl.
- Screenshots: docs/img/qa/page-1440.png and docs/img/qa/page-390.png.

## Earlier rounds

- Round 1 (Thu 14:00 ET, 5061b75): the README's `claude mcp add rxtwin` line failed (`No module named rxtwin`); the page in a clone could not start its engine (no graph.json, and export-json crashed on dates); banner showed "[object Object]"; 1 serious axe issue; console 404s; "to null" on path labels; `make verify` dirtied the clone. All fixed by round 3.
- Round 2 (Thu 16:40 to 20:10 ET, 79a21a3 and 208b6ff): retyped NDC ran the old pick; glued date ranges; README claimed a key box on the page. All fixed by round 3.
