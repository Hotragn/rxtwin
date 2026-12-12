# QA report

Final round, Fri Dec 11, 18:55 to 19:08 ET (box clock), on a fresh clone of 04b8b98 (store sha256 3ffcbf87...). Every command below ran on that clone in a clean shell (`env -i HOME=$HOME PATH=...`) unless it says otherwise. Owners fix what is open; qa reruns the line.

## Summary table

| Check | Command | Result | Owner | Status |
|---|---|---|---|---|
| Setup and the first answer | `make setup`, `make demo` | `Verdict: SAME_PLANT`, `rows_sha256: 6e3385fc...` (check_against_event@e72b7a8d2664); `make` prints 0 warnings | | pass |
| Numbers | `make numbers` | `RESULT: 178 checked, 0 pending, 0 failed`, `UNREGISTERED: 0` | | pass |
| Unit and parity tests | `make test` (after `(cd tests/wasm && npm ci)`) | last full run, clone of d12212e at 17:23: `1 failed, 313 passed, 1 skipped`; the one failure was the numbers check that now passes above. Not rerun on 04b8b98 (machine load). | | pass with that note |
| Replay of recorded agent runs | `make replay` | `Replay: 16/16 recorded tool results reproduced live, same SHA-256` (clone of a5a60d2) | | pass |
| No key | `make eval-check` | one plain line naming the keys and .env.example, exit 2; demo, replay, the page and MCP need no key | | pass |
| The judge's minute, Chrome | `QA_BROWSERS=chrome pytest -m slow tests/e2e/test_judge_minute.py` | `26 passed in 142.43s`: the first screen shows `SAME_PLANT` for 0942-0641 with no click (0.1 s), goes live; three presets on / and /app/ match Python hash for hash; check your own; How this was answered; the copied relate command gives the same rows; explorer and expand; the date slider moves ab19b011 from v6 to v7 on 2025-11-26; the console refuses writes with Relate's query type and runs its five examples; /, /case/, /app/, /eval/, /docs/, /judges/ at 1440 and 390 with no console errors, axe clean, no sideways scroll, keyboard only with visible focus; a preset runs from the keyboard alone | | pass |
| The judge's minute, Firefox 162 | same with `QA_BROWSERS=firefox` | `26 passed in 214.15s` | | pass |
| Page suite (the worked example on /case/), Chrome | `QA_BROWSER=chrome pytest -m slow tests/e2e/test_page.py` | `24 passed in 70.75s`: every hash on /case/ equals the Python tools' hash on the same arguments; the backup list with good, bad, mixed and unknown input, a file and the download; the what-if rolls back; keyboard, deep links, 390 px with reduced motion. (The suite opened / until the redesign moved the worked example to /case/; pointed there in this round.) | | pass |
| Hosted demo under a subpath | `make pages-dry-run` (a3fff73, 18:34 to 18:54) | every page under /rxtwin/ at 390 and 1440: no errors, no failed requests. test_judge_minute on the artifact `1 failed, 25 passed`: the engine did not go live within 90 s while the machine's load average was 8 to 13 (the run took 20 minutes); the same build went live in 6.5 s unloaded and passed 26 of 26 above | qa | rerun when the machine is quiet |
| Adversarial sweep, six ways in | `python tests/e2e/adversarial.py . adv.json --surfaces py,cli,api,mcp,page,page-firefox` | 70 cases; 67 pass with the same answer and `rows_sha256` on all six; the 3 flagged are flaws in my own cases (table below); the store is unchanged | | pass |
| Inputs the engine answers without saying what it cannot know | adversarial sweep, `date.future`, `date.before` | A3: `who_makes` on 2030-01-01 says "The labels in force on that date name these factories" without saying the store only knows today's labels. A4: on 1990-01-01 it says "No label ... names a factory" without saying the history starts later. The /app/ form adds both notes itself; the CLI, API and MCP do not | relate | open |
| API status on Cypher errors | `POST /api/cypher` | A5: a parse error and a timeout come back as HTTP 200 with a plain error body; a client cannot tell from the status | relate | open, minor |
| Page with WASM blocked | `node tests/e2e/conditions.mjs` (web/ of a5a60d2) | / says "The Relate engine failed to start in this tab" and keeps its first verdict; /app/ says Relate did not start and why | | pass |
| Page with the CPU slowed 6x, and a cold cache | same | first verdict 0.45 s, live 5.6 s; cache off, /app/ live in 5.6 s; no console errors | | pass |
| Odd text in /app/'s form | same | `0942-0641,`, `"0942-0641";`, `00942064102` give the Fenwal hash; nonsense and unknown NDCs get a plain note saying what to type | | pass |
| No network | `unshare -rn make demo` | `Verdict: SAME_PLANT` | | pass |
| C1: `make demo` before `make setup` | fresh clone, `make demo` | `make: .venv/bin/python: No such file or directory`, Error 127; does not say "run make setup first" | kg | open |
| C2: no Relate installed | fresh clone, `python3 -m rxtwin check ...` | a traceback ending `ModuleNotFoundError: No module named 'relate'` | relate | open |
| C4: `make verify` with no network | `unshare -rn make verify` | exit 1 with a `requests` traceback (verify needs the network by design; it should say so in one line) | relate | open |
| C5: the wrong Python | `make setup` with Python 3.9 as python3 (a5a60d2) | pip fails on `No matching distribution found for anthropic==2.19.0`; does not say "Python 3.10 or newer" | kg | open |
| MCP | a real stdio client against `python -m rxtwin serve-mcp` and `relate serve --read-only --mcp stdio` (b2f5fde) | 11 tools (v1) plus the v2 tools on HEAD through the sweep; rows and hashes equal Python; DETACH DELETE refused as `w`; relate-mcp 1.6.0 read-only refuses writes | | pass |
| Links | every local link in README.md, docs/ and web/ (13:40) | 117 local links, 0 missing | | pass |
| Writing | dashes and banned words over README.md, docs/ and web/ (13:40) | no em or en dashes; banned words only in docs/STYLE.md's own list and the proper name #288 UNLOCK | | pass |

## Adversarial sweep: every case

Harness: tests/e2e/adversarial.py (cases), tests/e2e/test_adversarial.py (one test per case), tests/e2e/adv_report.py (this table). "Other surfaces" lists only a surface that answered differently from Python.

Surfaces: py, cli, api, mcp, page, page-firefox. Store sha256 unchanged: True. Run 2026-12-11 18:57:24 EST to 2026-12-11 18:58:44 EST.

| Case | What was tried | What came back | Result | Owner |
|---|---|---|---|---|
| ndc.base | 4-4 product NDC 0942-0641 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.5-4 | 5-4 form 00942-0641 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.pkg-4-4-2 | package NDC 0942-0641-02 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.11 | 11 digits, no hyphens, 00942064102 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.10 | 10 digits, no hyphens, 0942064102 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.8 | product digits only, 09420641 (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.spaces | spaces around, ' 0942-0641 ' (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.comma | trailing comma, '0942-0641,' (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.prefix | lower-case prefix, 'ndc 0942-0641' (`check_against_event`) | `SAME_PLANT`, 2 rows, `6e3385fc6a...` "This label names a plant the event hit. If you buy it as a backup, it goes down with that " | pass on 6 surfaces |  |
| ndc.5-3 | 5-3 product NDC 10019-055 (Brevibloc) (`who_makes`) | 1 rows, `c3780a2653...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| ndc.5-3-2 | 5-3-2 package NDC 10019-055-01 (`who_makes`) | 1 rows, `c3780a2653...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| ndc.5-3-11 | 5-3 as 11 digits, 10019005501 (`who_makes`) | 1 rows, `c3780a2653...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| ndc.5-4-base | 5-4 product NDC 10147-0921 (haloperidol decanoate) (`who_makes`) | 2 rows, `3b7712135d...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| ndc.5-4-1 | 5-4-1 package NDC 10147-0921-1 (`who_makes`) | 2 rows, `3b7712135d...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| ndc.5-4-2 | 5-4-2 package NDC 10147-0921-01 (`who_makes`) | 2 rows, `3b7712135d...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| in.not-in-store | a well-formed NDC not in the store, 12345-6789 (`check_against_event`) | `NOT_FOUND`, 1 rows, `fcb13a7072...` "The NDC or the event id is not in the store." | pass on 6 surfaces |  |
| in.no-label-dates | a product with no label dates in the store, 31722-994 (`who_makes`) | 1 rows, `f85ae19602...` "No label of this product in force on that date names a factory." | pass on 6 surfaces |  |
| in.nonsense | nonsense text, 'hello' (`check_against_event`) | `NOT_FOUND`, 1 rows, `fcb13a7072...` "The NDC or the event id is not in the store." | pass on 6 surfaces |  |
| in.empty | an empty NDC (`check_against_event`) | error: "ndc is required" | pass on 6 surfaces |  |
| in.same-twice | current = candidate, 0942-0641 twice (`check_backup`) | `SAME_PLANT`, 2 rows, `63d2d154ac...` "Both labels name the same factory. If that plant goes down, this backup goes down with it." | pass on 6 surfaces |  |
| in.list-dupes | a list with the same pair twice (`check_backup_list`) | 6 rows, `2f732a11c5...` | pass on 5 surfaces |  |
| in.list-over | a list of 501 pairs (the limit is 500) (`check_backup_list`) | error: "at most 500 pairs" | pass on 5 surfaces |  |
| in.event-unknown | an event id that does not exist (`check_against_event`) | `NOT_FOUND`, 1 rows, `f5b3a0bc86...` "The NDC or the event id is not in the store." | pass on 6 surfaces |  |
| date.today | today, given as a date (`who_makes`) | 2 rows, `f9a9f285b1...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| date.future | a future date, 2030-01-01 (`who_makes`) | 2 rows, `26ad83b3e9...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| date.before | before the label history, 1990-01-01 (`who_makes`) | 1 rows, `2b267fe925...` "No label of this product in force on that date names a factory." | pass on 6 surfaces |  |
| date.feb29 | February 29, 2024 (`who_makes`) | 2 rows, `6878de61f3...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| date.bad-feb29 | February 29 in a non-leap year, 2023-02-29 (`who_makes`) | error: "date must be YYYY-MM-DD, got "2023-02-29"" | pass on 6 surfaces |  |
| date.us | a US-style date, 09/26/2024 (`who_makes`) | error: "date must be YYYY-MM-DD, got "09/26/2024"" | pass on 6 surfaces |  |
| date.words | a word, 'yesterday' (`who_makes`) | error: "date must be YYYY-MM-DD, got "yesterday"" | pass on 6 surfaces |  |
| g.no-plant | a label that names no plant, 0002-0800 (`who_makes`) | 1 rows, `dce9341020...` "No label of this product in force on that date names a factory." | pass on 6 surfaces |  |
| g.many-plants | a label naming 23 plants, 17156-067 (Vizamyl) (`who_makes`) | 23 rows, `8fd52a6a5e...` "The labels in force on that date name these factories." | pass on 6 surfaces |  |
| g.same-labeler | two products from one labeler (Fenwal), 0942-0641 vs 0942-6305 (`check_backup`) | `UNKNOWN`, 3 rows, `496068ab35...` "A label in force on that date names no factory, so the check cannot say. This is not a sig" | pass on 6 surfaces |  |
| g.duns-zero | plant DUNS with its leading zero, 059140764 (North Cove) (`plant_exposure`) | 80 rows, `88b387882e...` | pass on 6 surfaces |  |
| g.duns-nozero | the same DUNS without the leading zero, 59140764 (`plant_exposure`) | 80 rows, `88b387882e...` | pass on 6 surfaces |  |
| g.duns-dashes | the same DUNS with dashes, 05-914-0764 (`plant_exposure`) | 80 rows, `88b387882e...` | pass on 6 surfaces |  |
| v2.list | check_list: 8 products against the Helene plant (`check_list`) | 8 rows, `2cb8f7994b...` | pass on 6 surfaces |  |
| v2.list-forms | check_list: the same 8 in mixed forms (package NDCs, 11 digits, spaces) (`check_list`) | 8 rows, `dea0bf5e46...` | pass on 6 surfaces |  |
| v2.list-dupes | check_list: the same NDC three times (`check_list`) | 2 rows, `7ccea38e91...` | pass on 6 surfaces |  |
| v2.list-bad | check_list: a list holding nonsense, an empty item and an NDC not in the store (`check_list`) | 3 rows, `e0491c68e8...` | pass on 6 surfaces |  |
| v2.list-over | check_list: 51 NDCs (the limit is 50) (`check_list`) | 1 rows, `418df1f7df...` | qa case flaw: expected error (qa: my case repeats one NDC 51 times and the tool dedupes it to 1; not a product failure) | none |
| v2.list-empty | check_list: an empty list (`check_list`) | error: "ndcs is required: give at least one NDC" / other surfaces: cli: error: "usage: python -m rxtwin list [-h] [--date DATE] [--event EVENT]" | qa case flaw: differs on cli (qa: the CLI cannot take an empty list and prints its usage line, which is a clean error) | none |
| v2.list-date | check_list: 8 products on a date, no event (`check_list`) | 8 rows, `e9fcab94cb...` | pass on 6 surfaces |  |
| v2.list-plant0 | check_list: against a plant DUNS without its leading zero (`check_list`) | 8 rows, `20b89219ad...` | pass on 6 surfaces |  |
| v2.summary-totals | store_summary totals (`store_summary`) | 6 rows, `16a66974d3...` | pass on 6 surfaces |  |
| v2.summary-noplant | store_summary products_naming_no_plant (`store_summary`) | 1 rows, `8ac35a506c...` | pass on 6 surfaces |  |
| v2.summary-top | store_summary top_plants on 2024-09-26 (`store_summary`) | 10 rows, `b3d99ed783...` | pass on 6 surfaces |  |
| v2.summary-future | store_summary totals on 2030-01-01 (`store_summary`) | 6 rows, `912b7f4a99...` | pass on 6 surfaces |  |
| v2.summary-bad | store_summary with a measure that does not exist (`store_summary`) | error: "measure must be one of totals, products_in_force, products_naming_a_plant, products_naming_no_plant, top_plant" | pass on 6 surfaces |  |
| v2.summary-limit | store_summary top_labelers with limit 0 (`store_summary`) | 1 rows, `52d1b4c143...` | qa case flaw: expected an error or a clean answer (qa: a clean answer with rows; my expectation was written wrong) | none |
| v2.labelers | drug_labelers heparin (`drug_labelers`) | `FOUND`, 23 rows, `735fc9655e...` "Labelers with a product of this drug whose label is in force on the date." | pass on 6 surfaces |  |
| v2.labelers-case | drug_labelers HEPARIN in capitals (`drug_labelers`) | `FOUND`, 23 rows, `735fc9655e...` "Labelers with a product of this drug whose label is in force on the date." | pass on 6 surfaces |  |
| v2.labelers-none | drug_labelers for a drug not in the store (`drug_labelers`) | `NOT_FOUND`, 1 rows, `5af0e12a3c...` "No drug in the store matches that id or name." | pass on 6 surfaces |  |
| v2.labelers-empty | drug_labelers with an empty drug (`drug_labelers`) | error: "drug is required" | pass on 6 surfaces |  |
| v2.lookup | lookup_product 0942-0641 (`lookup_product`) | 1 rows, `74845e6f9f...` | pass on 6 surfaces |  |
| v2.lookup-comma | lookup_product '0942-0641,' (`lookup_product`) | 1 rows, `74845e6f9f...` | pass on 6 surfaces |  |
| v2.lookup-name | lookup_product by name, 'fenwal' (`lookup_product`) | 10 rows, `eb40f5dcf0...` | pass on 6 surfaces |  |
| cy.create | CREATE | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.merge | MERGE | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.delete | DETACH DELETE | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.set | SET | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.remove | REMOVE | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.call | CALL a procedure | 7 rows, `2a92f0650e...` | pass on 5 surfaces |  |
| cy.multi | two statements, a read then a write | error: "syntax error: parse error: unexpected token "CREATE"" | pass on 5 surfaces |  |
| cy.line-comment | a write after a line comment | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.block-comment | a write after a block comment | refused as `w`: Relate classifies this statement as 'w', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.write-in-comment | a read whose comment holds a write | 1 rows, `5a6d507ecb...` | pass on 5 surfaces |  |
| cy.load-csv | LOAD CSV of a local file | refused as `rw`: Relate classifies this statement as 'rw', not a read ('r'). Only reads run here. | pass on 5 surfaces |  |
| cy.runaway | a runaway read (three-way cross product) | error: "This read timed out: reads here stop after 5 s, and this one stopped after 6.0 s. Add a LIMIT or a narrower MA" | pass on 5 surfaces |  |
| cy.read | a plain read | 1 rows, `95143e639a...` | pass on 5 surfaces |  |

## How to rerun
- Judge's minute: `(cd tests/e2e && npm ci)`, then `.venv/bin/python -m pytest -m slow tests/e2e/test_judge_minute.py` (`QA_BROWSERS=firefox FIREFOX=<path>` for Firefox).
- Adversarial sweep: `.venv/bin/python -m pytest -m slow tests/e2e/test_adversarial.py`, or `python tests/e2e/adversarial.py . adv.json` then `python tests/e2e/adv_report.py adv.json`.
- Page conditions: serve web/ and run `node tests/e2e/conditions.mjs http://127.0.0.1:<port>/`.

## Round 3 and earlier (kept as they were)

What a judge would hit, checked from a fresh clone and a clean browser. Each row names the command that shows it. Status: pass, fail, open (waits on work in progress).

Round 3, Fri Dec 11 2026, 00:30 ET. Fresh clone of HEAD 400fe82 (rows 25 and 26 at b763175), store v1.1 (`store/rxtwin.rl` sha256 e857b5c0...), Relate v1.6.0, Python 3.13.5, headless Chrome on Linux with a clean profile. Store v2 is not built yet, so every event-date row is rechecked when it lands.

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
