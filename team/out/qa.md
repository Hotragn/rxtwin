# qa (testing and QA): OUT

Updated Thu Dec 10, 14:00 ET. Round 1 of the brief. Store v1, page on the live WASM engine in the working tree, eval not run.
Note: my session lost about 3 hours (10:55 to 13:50 ET, VM pause or dropped connection). Round 1 findings were rechecked at HEAD 5061b75 before writing.

## For the owners: what breaks for a judge today (most severe first)

1. **README `claude mcp add rxtwin` line fails.** Owner: CTO (README). The line in README.md:86 has no PYTHONPATH, and rxtwin is not installed in the venv (no pyproject), so the host starts it from another folder and gets `No module named rxtwin`.
   Proof (fresh clone, scratch folder, then removed):
   `claude mcp add qa-literal -- $R/.venv/bin/python -m rxtwin serve-mcp --store $R/store/rxtwin.rl` then `claude mcp get qa-literal` → `Status: ✘ Failed to connect`.
   The same line with `-e PYTHONPATH=$R` → `Status: ✔ Connected`. relate's tested line in team/out/relate.md has it. Fix: copy relate's line into the README, or add a pyproject.toml and `pip install -e .` to `make setup` (then the README line works as written).
2. **The page in a fresh clone cannot start its engine.** Owner: relate (export) and CTO (Makefile/commit). `web/data/graph.json` is not committed and no make target builds it, so `make web` shows "The Relate engine failed to start in this tab: could not load .../data/graph.json: HTTP 404. Reload, or try Chrome or Firefox." The advice to try another browser is wrong for a missing file (owner ui, main.js engineStrip).
   And at HEAD the build step crashes on the real store: `.venv/bin/python -m rxtwin export-json /tmp/g.json` → `TypeError: Object of type date is not JSON serializable`. relate's uncommitted rxtwin/export.py fixes it (working tree: `wrote ...: 11670 nodes, 29534 relationships, 35 steps, graph_sha256 bf0710964c55...`). Needs: commit the fix, commit graph.json (6.8 MB) or build it in `make web`, and a test that exports the real store.
3. **Engine banner prints "[object Object]" while loading.** Owner: ui. main.js:171 sets `textContent = msg`, but the worker posts `{type, stage, done, total}`. Seen for about 4.5 s on every load (headless Chrome, clean profile, 0.6 s to 5.2 s).
4. **Path diagram: edge dates overlap the boxes and print "to null".** Owner: ui. At 1440 px the MADE_AT label "2022-02-11 to now" and the HIT label "2024-09-26 to null" run under the Product and Event boxes ("24-09-26 to n" visible). A HIT with no end shows the word null.
5. **Console errors on every load: 404 for data/tapes/north-cove-typed.json, data/tapes/north-cove-arms.json, data/results.json.** Owner: ui (or ml when the files land). The brief's bar is no console errors. Placeholders are fine, but fetch a manifest or check before fetching so the console stays clean.
6. **axe: 1 serious issue, `label-content-name-mismatch` on `.wordmark`** (its aria-label does not contain its visible text "RxTwin"). Owner: ui. No critical issues. axe-core 4.14.1 on the live page at 1440 px.
7. **`make verify` dirties a fresh clone.** Owner: relate. It rewrites three tracked files under tests/fixtures/live/0942-0641/*.meta.json (fetch timestamps). A judge's `git status` is then dirty. Suggest saving to a scratch folder unless `--save` is passed.
8. **Demo wording vs. the decision.** Owner: kg, CTO. DECISIONS (Thu 09:30) says the opening label is ab19b011 v6 (1000 mL). On store v1, `make demo` and the page hero cite 22805f0d v6 (500 mL), "2022-02-11 to now", because ab19b011 has only v7 in v1. The hero text above it describes the 1000 mL v6 print. Expected to resolve with store v2; I recheck then.
9. **Judges table on the page has placeholders.** Owner: ui, CTO. Four of five rows read "See the section linked." README's criteria table is empty (TODO). Expected for now; listed so it is not forgotten.
10. **Rocky Mount section uses today's labels, and the page does not say so.** Owner: ui, kg. It lists "146 Hospira, Inc., 5 ICU Medical Inc., 1 Omeros Corporation, 1 Rayner Surgical Inc." for DUNS 093132819. Omeros sold Omidria to Rayner in Dec 2021 (research OUT), so both labels are current in openFDA, not a 2023 snapshot. Say the date the counts are for, or run it on the event date once v2 lands.

Before publishing (CTO): the repo commits CLAUDE.md, HANDOFF.md, STATUS.md and team/ (briefs, OUT files). If the repo goes public, decide whether those stay.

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

## Not done yet (next)
- Tools by hand on the page, deep links, what-if rollback, backup-list CSV good and bad input, keyboard-only path, focus, reduced motion, contrast.
- Links in README, docs, web.
- Numbers: docs/numbers.md does not exist yet, so no number can be traced. I will list every number on the page and README when it does.
- An e2e test in tests/e2e/ that repeats the page checks, so every round is one command.

## Requests
- To CTO: README MCP line (item 1); graph.json in git or in `make web` (item 2).
- To relate: commit the export fix and add a real-store export test (item 2); `make verify` writes to scratch by default (item 7).
- To ui: items 3, 4, 5, 6, and the error text in item 2.
