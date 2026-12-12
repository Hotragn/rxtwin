# qa (testing and QA): OUT

Updated Fri Dec 11, 19:06 ET (box clock). The VM paused again about 14:07 to 17:00 ET. Working to the 17:02 times: design freeze 18:30, my final round 18:30 to 19:15, package 19:30. Earlier: The VM paused 10:20 to 13:32 ET, so the 11:00 rerun did not happen. Working to the 13:38 times: freeze 15:00, my fresh-clone round 15:00 to 16:30, docs/qa_report.md final by 16:30.

## Final round, fresh clone of 04b8b98 (18:55 to 19:06 ET). Report: docs/qa_report.md (d406b5f)
- The judge's minute: Chrome `26 passed in 142.43s`, Firefox `26 passed in 214.15s` (/, /case/, /app/, /eval/, /docs/, /judges/ at 1440 and 390, keyboard, axe, no console errors).
- `make demo` SAME_PLANT `6e3385fc...`; `make` 0 warnings; `make numbers` `178 checked, 0 pending, 0 failed`, `UNREGISTERED: 0` (N1 and N2 closed).
- Adversarial sweep, 70 cases on six ways in (Python, CLI, API, MCP, the page in Chrome and Firefox): 67 pass with the same answer and hash everywhere; the 3 flagged are flaws in my own cases. **V1 and V2 are closed:** the four v2 tools answer the same on all six, and `0942-0641,` and `ndc 0942-0641` give `SAME_PLANT` everywhere (relate, 9eb9536). The store sha256 is unchanged.
- Still open, with owners: A3 and A4 (future and pre-history date notes in the CLI, API and MCP; the page adds them), A5 (HTTP 200 on Cypher errors), relate; C1 (`make demo` before setup) and C5 (Python 3.9), kg; C2 (traceback with no Relate installed) and C4 (traceback from `make verify` with no network), relate. None blocks the hosted demo or the judge's minute.
- Pages dry run: 25 of 26 under /rxtwin/, the one failure an engine timeout while the machine was loaded (see below); rerun when it is quiet.

## The 18:30 blocker (the Pages dry run's judge-minute failures on /), 18:54 ET
- Cause: my test, not the page. The new / still shows the Fenwal `SAME_PLANT` verdict with no click (`check_against_event` 0942-0641 among its live results, next to the scale numbers) and the three presets as chips. My Python check recomputed every hash with plain `Tools`, which does not know the site template `shared_plant_scale`, so the first-screen and preset checks failed. Fixed in a3fff73 (the fixture installs the site and v2 templates the way the CLI does). /judges/ and / at 390 px were ui's table (P1), fixed in 4bccd1f.
- Chrome minute on a fresh clone of 847d0bb: `26 passed in 154.01s` (now with /case/).
- `make pages-dry-run` at a3fff73 (18:34 to 18:54): every page under /rxtwin/ loads at 390 and 1440 with no errors and no failed requests; test_judge_minute on the artifact `1 failed, 25 passed`: the first screen's engine did not reach live within 90 s. The machine's load average was 8 to 13 during the run (it took 20 minutes); on an unloaded run of the same build the engine was live in 6.5 s. I rerun it at the end of the final round; if it fails again on load, I raise the 90 s wait for the dry run only and say so.

## Pre-freeze dry run, fresh clone of d12212e (17:23 to about 18:20; stopped by the machine running low on memory during the adversarial step)
| # | Case | What came back | Owner | Status |
|---|---|---|---|---|
| N1 | `make numbers` | `RESULT: 153 checked, 0 pending, 1 failed`: `pfizer.letter_not_in_store: web/docs/index.html no longer prints 'the other 2 are not in our data'` (the /docs/ regeneration, 8f648ed, changed the sentence). `make test` fails on the same check: `1 failed, 313 passed, 1 skipped`. Either the page or the registry entry needs to match. | research, ui | open at d12212e |
| N2 | `make numbers` | `UNREGISTERED: 1` number in README.md or web/ copy. | research | open at d12212e |
Passed in the same run: `make setup` 38 s, `make` with 0 warnings, `make verify`, `make replay`, `make eval-check` (plain line, exit 2).

## Adversarial sweep (v2 brief, second stream), 17:03 ET
Harness: tests/e2e/adversarial.py (49 cases) and test_adversarial.py (one test per case; ec6917b). Each case goes through the Python tools, the CLI, the API, the MCP server and the page's own engine in headless Chrome, and every surface must give the same answer and `rows_sha256`. Run on a clone of 57a47a9 (14:06, finished after the pause): `6 failed, 45 passed`. 4 of the 6 were my harness (the CLI's "error: " prefix), fixed. The store sha256 is the same before and after.

| # | Case | What came back | Owner | Status |
|---|---|---|---|---|
| A1 | NDC with a trailing comma, `0942-0641,` | `NOT_FOUND`, "The NDC or the event id is not in the store", on all five surfaces. A silent wrong answer: the plain form is `SAME_PLANT`. | relate (normaliser) | open at 57a47a9 |
| A2 | NDC with a prefix, `ndc 0942-0641` | Same as A1. | relate | open at 57a47a9 |
| A3 | A future date, `who_makes` on 2030-01-01 | "The labels in force on that date name these factories." The store cannot know 2030; say the answer is today's labels, assumed unchanged. | relate | open |
| A4 | A date before the label history, 1990-01-01 | "No label of this product in force on that date names a factory." True, but it should say the history starts later, so a buyer does not read it as "no plant". | relate | open |
| A5 | `/api/cypher` errors | A multi-statement string (parse error) and a runaway read (timeout) come back as HTTP 200 with an error body. The messages are plain; the status should be 400 and 408 or 504 so a client can tell. | relate | open, minor |

Pass on all five surfaces with the same hash: every NDC form (4-4, 5-3, 5-4, 5-4 with a leading zero, 10 and 11 digits, 8 digits, 4-4-2, 5-3-2, 5-4-1, 5-4-2 package NDCs, spaces); a well-formed NDC not in the store (`NOT_FOUND`); nonsense text (`NOT_FOUND`); an empty NDC ("ndc is required"); current = candidate ("Both labels name the same factory"); a list with duplicates; an unknown event; today, February 29, 2024; a bad February 29, a US-style date and "yesterday" ("date must be YYYY-MM-DD, got ..."); a label naming no plant (`LABEL_NAMES_NO_FACTORY`); a label naming 23 plants; two products of one labeler (`UNKNOWN` with the reason); a DUNS with and without its leading zero. Cypher: CREATE, MERGE, DETACH DELETE, SET, REMOVE, a write after a line comment and after a block comment are refused as `w`; LOAD CSV of /etc/passwd as `rw`; two statements stop at the parser; a write inside a comment runs as the read it is; a runaway read stops with "reads here stop after 5 s, and this one stopped after 5.6 s" (5.6 to 8.2 s across surfaces, so item 4 below is closed).

**Rerun on a fresh clone of a5a60d2 (17:05), six surfaces (Python, CLI, API, MCP, the page in Chrome and in Firefox):** all six agree on all 49 cases; the store is unchanged. A1 to A5 still open as above.

**Browser suites.** Fresh clone of a5a60d2: Firefox minute `24 passed in 195.84s` (the /eval/ chart rows now show focus), Firefox page `24 passed`, Chrome page `24 passed`. Chrome minute on a clone of fb61057 (with my click retry for the explorer redraw): `2 failed, 22 passed`, and both failures are new:

| # | Case | What came back | Owner | Status |
|---|---|---|---|---|
| P1 | / and /judges/ at 390 px in Chrome | The page scrolls sideways by 16 px (scrollWidth 406). Cause: `table.criteria`, the judges' criteria table, is 386 px wide and starts 20 px in, so it ends at 406. Every cell in it is 386 px wide, so the stacked-row layout is setting the width from the viewport, not the container. Fix: `width: 100%` and `box-sizing: border-box` on the table and its cells at that width, or no fixed width. | ui | open at fb61057 |

**v2 tools, clone of fb61057 (17:13), 70 cases (21 new for check_list, store_summary, drug_labelers, lookup_product):**

| # | Case | What came back | Owner | Status |
|---|---|---|---|---|
| V1 | The four v2 tools over the API, MCP and the page | `unknown tool "check_list"` (and the others) from `/api/tools/...`, from the MCP server ("Unknown tool: check_list") and from the page's engine; only Python and the CLI answer. The brief asks for WASM and API parity. | relate | open at fb61057 |
| V2 | A1 and A2 (`0942-0641,`, `ndc 0942-0641`) | Now `SAME_PLANT` with the Fenwal hash in Python, the CLI and MCP (relate's NDC cleaning, 5527265), but still `NOT_FOUND` over the API and in the page's engine, so the surfaces disagree. | relate | half fixed |
| V3 | check_list in Python and the CLI | A list of 8, the same 8 in mixed forms (package NDCs, 11 digits, spaces), duplicates, a list with nonsense, an empty item and an unknown NDC, a plant DUNS without its leading zero: all answer, one row per input, the mixed-form rows equal the plain ones except the column that echoes the input. 51 NDCs and an empty list give plain errors. | | pass (py, cli) |
| V4 | store_summary, drug_labelers, lookup_product in Python and the CLI | Every measure answers; a measure that does not exist gives "measure must be one of ..."; heparin and HEPARIN give the same rows; a drug not in the store gives `NOT_FOUND` "No drug in the store matches that id or name."; an empty drug gives "drug is required"; `0942-0641,` looks up the same as `0942-0641`. | | pass (py, cli) |

**The page's own form and conditions (tests/e2e/conditions.mjs, 6b39cb0, Chrome, web/ of a5a60d2):**
- /app/ "Check your own" tidies what the engine does not: `0942-0641,`, `"0942-0641";` and `00942064102` all give `SAME_PLANT` with the Fenwal hash. `ndc 0942-0641` gives a plain note ("is not an NDC. Type an NDC such as 0942-0641..."), so the page is not silently wrong; the CLI, API and MCP are (A1, A2). Empty: "Pick the product you buy now: type a drug name, a labeler or an NDC."
- WASM blocked: / says "The Relate engine failed to start in this tab: Failed to fetch. Reload, or try Chrome or Firefox." and still shows its first verdict; /app/ says "Relate did not start in this tab... the browser may block WebAssembly in workers." Pass. Small, ui: "try Chrome or Firefox" reads oddly when the reader is in Chrome.
- CPU slowed 6x: first verdict 0.45 s, engine live 5.6 s. Cache off: /app/ live in 5.6 s. No console errors in any of these.

**A fresh clone under bad conditions:**

| # | Case | What came back | Owner | Status |
|---|---|---|---|---|
| C1 | `make demo` before `make setup` | `make: .venv/bin/python: No such file or directory` and `Error 127`. Say "run make setup first". | kg (Makefile) | open |
| C2 | `python3 -m rxtwin check ...` without the venv | A traceback ending `ModuleNotFoundError: No module named 'relate'`. Catch it and say "run make setup, then use .venv/bin/python". | relate (rxtwin/__main__.py) | open |
| C3 | `make demo` with no network (`unshare -rn`) | `Verdict: SAME_PLANT`, same `rows_sha256`. | | pass |
| C4 | `make verify` with no network | A `requests` traceback (`NameResolutionError` for api.fda.gov). verify needs the network by design; print one line that says so. | relate (rxtwin/verify.py) | open |
| C5 | `make setup` with Python 3.9 as python3 | pip fails on `No matching distribution found for anthropic==2.19.0` after a long list. The README says 3.10 or newer; setup should check the version first and say that. | kg (Makefile) | open |
| C6 | No model key | `make eval-check` prints one line naming the keys and .env.example, exit 2; `make demo`, `make replay`, the page and MCP need none. | | pass |

Fresh clone of a5a60d2, README commands: `make setup` 31 s; `make demo` SAME_PLANT `6e3385fc...`; `make` prints 0 warnings (1b closed); `make verify` passes; `make numbers` `131 checked, 0 pending, 0 failed`, `UNREGISTERED: 0` (item 3 closed); `make test` `242 passed, 5 skipped, 51 deselected in 219.85s`; `make replay` 16/16 same SHA-256.

Next before 18:30: the minute and page suites on HEAD in both browsers (running), the subpath run (kg's make pages-dry-run), then the final round 18:30 to 19:15.

Earlier plan, done above: the same sweep on a fresh clone of HEAD, the page's own input boxes with the same cases, the page with WASM blocked, slow CPU, a cold cache and under a subpath, and a clone with no Relate, the wrong Python and no network.

## Open items with owners (site sweep, 13:41 ET)
Sweep: the judge's minute and the page suite on a fresh clone of d73be62, Chrome and Firefox, every page (/, /app/, /eval/, /docs/, /judges/) at 1440 and 390, keyboard only and axe.
- Chrome minute `3 failed, 21 passed`; Firefox minute `2 failed, 22 passed`; Chrome page suite `24 passed`. All 5 failures are in my harness, not the product (below).
- axe: 0 violations on all 5 pages in both browsers. No console errors. No sideways scroll at 390 px. First verdict on / at 0.10 s, engine live at 9.0 s. A preset runs from the keyboard alone on / and /app/ (SAME_PLANT).

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | judges.html Creativity row (web/data/judges.json:51, 57): `python -m rxtwin history 0942-0641` fails in a plain shell (no `relate` module); use `.venv/bin/python -m rxtwin history 0942-0641`. "The answer was in the small print" is wrong: the 1000 mL v6 label does not print the plant at all. | ui, research | open at 0e5f899 |
| 1b | Every `make` command on a fresh clone prints two lines, `Makefile:54: warning: overriding recipe for target 'serve'` and `ignoring old recipe`: `serve` is defined twice (ab0b75a and 7a2515e). The fix (delete one) sits uncommitted in the working tree. Commit it. | relate | fixed in 775286e (one `serve:` in the committed Makefile); recheck from a fresh clone at 15:00 |
| 2 | README judges table, Functionality row (README.md:190): "headless Chrome row for row" with `make test`, but that test is skipped on a fresh clone unless `(cd tests/wasm && npm ci)` runs first. Name the step, or say Python and Node. | CTO | fixed in 775286e (row now says Python and Node, and Chrome after `(cd tests/wasm && npm ci)`); recheck at 15:00 |
| 3 | `make numbers`: `UNREGISTERED: 1`, the port 8000 in the README API line. Register it or tell the checker that ports are not claims. | research | open at 0e5f899 |
| 4 | `/api/cypher` timeout says "after 5s" but a runaway read takes 7.5 to 14.6 s of wall time (3 runs at 08:10). | relate | documented in docs/relate.md (a90d72d); I check the doc against a timed run at 15:00 |
| 5 | `test_rebuild_is_deterministic` failed about 1 in 15. kg now prints build.sh stderr on failure; I watch for it in every `make test`. | kg | watching |
| 6 | Console on /app/ after the explorer steps, Chrome at d73be62: CREATE, DETACH DELETE and a read all gave an empty output. Cause: the page was scrolled 667 px, and opening the Cypher tab left the Run button at y=60 under the sticky `header.masthead`, so the click hit the engine strip, not the button. A judge who scrolls in Check and then opens Cypher would hit the same. Fixed by app (tab switch now starts the panel below the bar): on a clone of 57a47a9 the button is clear and CREATE is refused as `w`. Harness bugs found on the way, fixed in 741836e: it read the console at a fixed 2.5 s (now waits for the result), and it called a date input "stuck" because Tab moves through its month, day and year (`#bench-date` on /, `#ex-date` on /app/). It now also records what the Run click lands on. | app (fixed), qa (fixed) | both browsers rerunning on 57a47a9 |
| 7 | Firefox page suite gave `2 passed, 22 errors` in the sweep (errors in the shared module fixture, not assertions). Rerun on the same clone: `24 passed in 248.98s`. Not reproduced; the full round was running on the same machine at the time, which may explain it, but the cause is not proven. I rerun it at 15:00. | qa | not reproduced |
| 8 | Keyboard on /app/: with date inputs passed, Tab reaches the explorer boxes (PRODUCT, FACTORY, EVENT), which showed no outline or box shadow at d73be62. app added a focus outline in 57a47a9. | app | rerunning on 57a47a9 |

Full round on a fresh clone of b2f5fde (13:20 to 13:40): `make setup` 47 s; `make demo` SAME_PLANT, `rows_sha256: 6e3385fc...`; `make verify` passes; `make numbers` `82 checked, 1 pending, 0 failed`; `make test` `200 passed, 5 skipped, 51 deselected in 137.76s` (the rebuild test passed); `make replay` `16/16 recorded tool results reproduced live, same SHA-256`; `make eval-check` with no key prints one plain line naming the keys and exits 2.

Fixed since 08:00 and rechecked: the 390 px reduced-motion overflow (Chrome page suite 24 passed); the explorer axe issue on `.n-product` and `.n-site` (axe clean on /app/ in both browsers); `/`, `/eval/`, `/docs/`, `/judges/` all serve with hooks; kg prints stderr in the rebuild test.

## Site brief: the judge's minute (ETA and status)
**ETA:** the judge's-minute test is written and running now (tests/e2e/test_judge_minute.py, hooks in tests/e2e/HOOKS.md). I rerun it and the page suite on a clean clone of HEAD after every big commit until the 13:00 freeze, then the full fresh-clone round 13:00 to 14:30 (README commands, MCP, numbers, links, writing, both suites in Chrome and Firefox), with docs/qa_report.md final by 14:30.

**Run at HEAD aa812e4, clean clone, Chrome: `7 failed, 10 passed in 134.60s`.**
- Pass (app, 93c0d84): the three presets on /app/ run live and each hash equals Python's (check_against_event SAME_PLANT, check_backup SAME_PLANT, plant_exposure); check your own finds 0942-0641; every result has How this was answered with Cypher, a relate command and an MCP call; the explorer draws P0942-0641 and S059140764, shows node properties and expands; the date slider shows ab19b011 v6 at 2025-11-25 and v7 at 2025-11-26; the console refuses CREATE as `w` and DETACH DELETE, runs a read, and its five examples run; /app/ console log is clean.
- Fail, owner ui: `/` has no hooks at HEAD (`data-qa="engine"` and the result hooks are only in the uncommitted working tree), so the first-screen and the two `/` preset checks fail. Commit them and they should pass.
- Fail, owner ui: `/eval/`, `/docs/`, `/judges/` return 404 (not built yet).
- Fail, owner app: axe, 1 serious: `label-content-name-mismatch` on the explorer nodes `.n-product` and `.n-site` (their aria-label does not contain their visible text). Put the visible name first in the aria-label.
- Not yet checked: the copied relate command giving the same hash runs as soon as relate adds bound params to runTool replies (app's note); Firefox for the minute (Firefox 162 works for the page suite).

**API (relate), `make serve` on a clean clone of 64ac07d, port 8817, 08:10 ET.** Pass: `make setup` installs fastapi 0.167.0 and uvicorn 0.56.0 from requirements-api.txt and `make serve` starts; `/api/health` gives Relate 1.6.0 and the store, graph and templates hashes; `/api/tools` lists 11 tools including `neighbours`; `POST /api/tools/check_against_event` gives SAME_PLANT with rows_sha256 6e3385fc..., the same as `python -m rxtwin --json check`; `/api/cypher` refuses DETACH DELETE (`w`) and LOAD CSV (`rw`) and runs a read; `/api/what-if` on North Cove returns `rolled_back: true` with 77 rows and the store sha256 is 3ffcbf87... before and after; an unknown tool gives 404, a bad date 400 with a plain message, a 2 MB body 413; 700 fast requests give 147 x 200 then 553 x 429 with `retry-after: 10`; a foreign Origin gets no CORS headers; `/api/docs`, `/` and `/app/` give 200.
One small item, owner relate: a runaway read reports "query timed out after 5s" but the request takes 7.5 to 14.6 s of wall time (3 runs). Either the limit or the message should match what a caller waits.

**Page suite (key-free page) at HEAD d9ae810, clean clone: `1 failed, 23 passed`.** Owner ui. At 390 px with reduced motion the page scrolls sideways by 18 px. Cause found by hiding elements one by one: in the recorded run, `details.cypher-details > summary` "Cypher: nearest_independent_source@30c23962013f" is one unbreakable mono token wider than its 273 px box. Only reduced motion shows it, because that setting reveals every tape step at once. Fix: `overflow-wrap: anywhere` on that summary. Firefox: the page suite gives `24 passed in 173.58s` (QA_BROWSER=firefox, Firefox 162; reduced motion is checked in Chrome only).

## Round 4 (store v2), fresh clone of 28d4133
- `make demo`: SAME_PLANT with both labels in force on 2024-09-26: 22805f0d v6 and ab19b011 v6 "2022-02-14 to 2025-11-26". `rows_sha256: 6e3385fc...`.
- `python -m rxtwin history 0942-0641`: ab19b011 v6 (2022-02-14 to 2025-11-26) then v7 (from 2025-11-26), the diff the opening needs.
- `make numbers`: `RESULT: 64 checked, 1 pending, 0 failed`, `UNREGISTERED: 0`. (At 55d83e2 it had 7 FAIL from the v2 counts; research fixed them in 84fdc35.)
- `make test`: `150 passed, 4 skipped, 27 deselected in 70.73s` on a rerun. The clone stays clean after it (kg fixed the import_report write). The first run had 1 failure, see Open item 1.
- `make replay`: `No tapes to replay in web/data/tapes yet.` (plain line). `make eval-check` with no key: one plain line naming the keys and .env.example. `.env.example` exists with no values.
- Page suite on the clone with the committed graph.json: `24 passed in 153.57s`.
- MCP lines, links and writing: unchanged from round 3, pass.

## Open: what a judge would still hit (most severe first)

1. **`tests/test_data_store.py::test_rebuild_is_deterministic` is flaky.** Owner kg. It failed in 1 of 2 full runs and 1 of 15 solo runs on the 28d4133 clone (`subprocess.CalledProcessError` from `store/build.sh`). The test hides build.sh's stderr (`capture_output=True`), so the cause is unknown. My guess, `relate --version | grep -q` under `set -o pipefail`, did not fail in 300 tries, so it is not proven. Please print stderr on failure first. A judge whose `make test` fails once will not trust the rest.
2. **judges.html, Creativity row** (web/data/judges.json:51, 57), still open at 28d4133. Owner ui and research. `python -m rxtwin history 0942-0641` fails in a plain shell (`ModuleNotFoundError: No module named 'relate'`); use `.venv/bin/python -m rxtwin ...`. "The answer was in the small print" is wrong for the 1000 mL v6 label, which does not print the plant at all.
3. README judges table: the Functionality row says "Tests compare Python, Node and headless Chrome row for row on the real store" with `make test`. On a fresh clone, the real-store Chrome test is skipped unless `(cd tests/wasm && npm ci)` runs first. Owner CTO: name that step, or say Python and Node.

Closed since round 3: `.env.example` added; `make eval-check` and `make replay` print plain lines; `make test` no longer dirties the clone and takes 70 s.

## Fixed and rechecked from a fresh clone (proof in docs/qa_report.md)
- The README's `claude mcp add rxtwin` line connects as written (pyproject plus editable install, ac973a2; relate's MCP test now runs that exact line, 99f8ad3).
- `make web-data` builds graph.json on a clone, and `make web` runs it first.
- `make verify` leaves the clone clean.
- Page: the "[object Object]" banner, the axe issue, console 404s (now a manifest of optional files), "to null" and glued date labels, a retyped NDC running the old pick, and the Rocky Mount date wording. Page suite on the 400fe82 clone: `24 passed in 152.77s`.
- Store hash: the banner now shows the stable graph sha256 instead of the .rl bytes, which change on every build.
- README's "paste your own key into the page" is gone.
- rxtwin.egg-info is gitignored.

## What works (with the command that proves it), round 3, clone of 400fe82
- `make setup` 30 s. `make demo` under 1 s, `Verdict: SAME_PLANT`, `rows_sha256: 34e2d21f...`. `make verify` 2 s, `VERIFIED against live agency records`.
- `make test`: `142 passed, 4 skipped, 25 deselected in 112.26s`.
- `make numbers`: `RESULT: 55 checked, 2 pending, 0 failed`, `UNREGISTERED: 0 numbers`.
- Page suite (tests/e2e): `24 passed`. Every hash on the page equals the Python tools' hash on the same arguments. The backup list handles good and bad input, file upload and download. The what-if rolls back hash for hash in 2.4 s (North Cove) and 4.3 s (Rocky Mount), timed by hand. 44 keyboard stops with visible focus, 0 axe violations, no console errors, nothing moves under reduced motion, no page-level horizontal scroll at 390 px.
- Both README MCP lines: `claude mcp get` → Connected. A real stdio client gets tools, rows and a refused DETACH DELETE.
- Links: 0 missing local files. Every remote failure is explained: SEC blocks scripts, but research's recheck passes those pages; the NBER mirror refuses this machine; the dead FDA page is recorded and not linked.
- Writing: no em or en dashes and no banned words in README.md, docs/ (including devpost_draft.md) or web/.

## Next
- Site brief (Fri 01:15): the judge's-minute test in tests/e2e, written against the `data-qa` hooks in tests/e2e/HOOKS.md (app and ui, please build them in). It runs on every big commit; the full fresh-clone round runs at 13:00.
- Tapes and results.json: `make replay` and the run player once ml records them.

## Requests
- To kg: Open item 1.
- To ui and research: Open item 2.
- To CTO: Open item 3.
- To ui: the `/` hooks commit, the 390 px summary overflow, /eval/ /docs/ /judges/.
- To app: the explorer node aria-labels.
- To relate: the cypher timeout wall time.

## How to rerun my checks
- Fresh clone round: `git clone /workspace/relate/product <dir>/clone`, then each `make` target in `env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin`.
- Page: `(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q`.
