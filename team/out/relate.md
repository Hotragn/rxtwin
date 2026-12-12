FINAL v2 tools: 5527265 (rxtwin/templates_v2.json SHA-256 1303c2934fc35a82..., rxtwin/tools_v2.py 19ae802e886548f5... from d032e8f, rxtwin/templates_v2.py 1c6268aca29593f3... from 7b412cc). Unchanged at HEAD. Any later change to them needs a v2 amendment first; the code review does not touch them.

# relate (Relate database expert and full stack engineer): OUT

Updated Fri Dec 11 19:10 ET (box clock). Not DONE: open items at the end. Measured on store v2 (972e7fb, file SHA-256 3ffcbf8762f6...) unless a line says v1.1.


## 19:10 ET: bench numbers, qa's adversarial rows

- **Bench table is in** docs/relate.md (Speed), docs/metrics.md section 1 and web/data/metrics.json under `relate` (0970d2e). Cut to 2 warm-up and 10 timed runs per tool and engine for time (the 50-run run did not finish: low memory once, puppeteer's 180 s limit once, then out of time). Every call gave the same rows_sha256 in Python, the CLI and WASM. Headline for the README: a verdict such as check_against_event answers in 2.0 ms (p50) in Python and 4.3 ms in the browser; the slowest tool, outage_impact for Helene (93 rows), 1.2 s in Python and 2.1 s in the browser; the store is 2.1 MB with 11,860 nodes and 38,303 relationships; the browser is ready in 7.7 s (graph.json 0.9 MB gzipped, Relate WASM 3.4 MB gzipped). Machine: Intel Xeon, 8 cores, 16 GB, Linux 6.18, Chrome 156.
- **qa's v2.list-over, v2.list-empty, v2.summary-limit, cy.runaway (d0e7241):** rxtwin/inputs.py checks inputs before any tool runs, in the CLI, the API and the MCP server, and web/wasm/tools.js does the same with the same words: a list is counted as sent (51 copies of one NDC is "at most 50 NDCs in one call, got 51; split the list"), and a `limit` below 1 is "limit must be at least 1, got 0". `python -m rxtwin list` with no NDCs now gives the tool's message instead of argparse's. cy.runaway was already right on every surface ("This read timed out: reads here stop after 5 s, and this one stopped after 6.0 s ..."). The frozen tool files are untouched.
- **qa's V1 and V2 rows: fixed by 9eb9536 plus d0e7241.** All 70 adversarial cases on py, cli, api, mcp and page with test_adversarial.py's own checks: 68 pass. The 2 left (v2.list-over, v2.summary-limit) differ only on the py surface, because tests/e2e/adversarial.py run_py calls `templates_v2.install()`; the CLI it mirrors now calls `rxtwin.inputs.install()`.
- **To qa:** in tests/e2e/adversarial.py run_py, replace `from rxtwin import templates_v2; templates_v2.install()` with `from rxtwin import inputs; inputs.install()` (ImportError fallback as now). Then all 70 pass.

## 17:40 ET: scale template review, bench, code review

- **kg's shared_plant_scale (uncommitted in rxtwin/templates_site.json at 17:15): reviewed, correct.** It uses the same definitions as the tools: a plant is a `MADE_AT` edge in force on the date, and a different company is a different labeler. Every product has a labeler (`MATCH (p:Product) WHERE NOT EXISTS { MATCH (:Labeler)-[:LABELS]->(p) }` gives 0), so the "any labeler not mine" test never meets an empty list. Top plants are ordered by labelers, products, then DUNS; the shortage counts use only `MADE_AT` in force. My own count in plain Python over data/csv (separate from kg's ingest/csv_counts.py) gives the same 8 numbers on 2026-12-10: 4,743 products naming a plant, 4,229 sharing one with another labeler, 414 plants, 198 with 2 or more labelers, 57 shortage drugs, 52 naming a plant, 23 with a plant shared by 2 or more of their labelers, 8 on one plant. It runs in about 100 ms in Python. The WASM, API and rerun parity tests call it as soon as it is committed (they check whether the file has it, so CI stays green before that).
- **make bench (fa9b26c):** the first full run at 17:30 was stopped by the session for low memory; the 18:28 run failed in the browser part on puppeteer's 180 s protocol limit (fixed in 24c7625). The third run started 18:40 ET; the table goes into docs/relate.md, docs/metrics.md section 1 and `relate` in web/data/metrics.json as soon as it ends (about 18:55, a few minutes past 18:50).
- **Code review (Hotragn 17:17), no behaviour change, frozen files untouched:** rxtwin/owner.py now owns the thread-per-connection logic and the exit hook that the API and the MCP server had each written; rxtwin/render.py owns the CLI's text output; docstrings on every module; unused imports gone. The NDC normaliser: tools.ndc_candidates (frozen) with templates_v2.clean_ndc in front (frozen with v2), mirrored once in web/wasm/tools.js; no other copy in rxtwin/.

## For ml, 17:20 ET: the v2 tool files are final

- **Final, freeze them at your first v2 test run:** rxtwin/templates_v2.json (5527265, SHA-256 1303c2934fc35a82...), rxtwin/tools_v2.py (d032e8f, 19ae802e886548f5...), rxtwin/templates_v2.py (7b412cc, 1c6268aca29593f3..., Hotragn's escape-only fix). I will not edit them again; the code review (Hotragn 17:17) leaves them alone.
- What changed after d032e8f, which your 283ce71 freeze may have hashed: in 5527265 check_list and lookup_product list every labeler (`labelers`) and stay one row per product (25021-826 has two labelers), and drug_labelers with an exact drug id returns only that drug. Re-hash with `python -m eval.freeze_v2 --tools`.
- Since 9eb9536 the API, the MCP server, the CLI and the page also run the v2 tools, with the same rows_sha256 (parity tests).

## CI (Hotragn 17:15)
- Run 48885714401 (dd7c68b): the style hit was literal dash characters in rxtwin/templates_v2.py, fixed in 7b412cc (`python -m docs.style --strict`: 0 findings in my files). top_labelers failed because dd7c68b predates d032e8f: its reference kept one labeler per product, and 25021-826 has two. Both sides order by count, then id as a plain string; CI uses the committed store (ci.yml runs make setup and make test, no make store).
- Run 48886382018 (038332e): my tests pass there. Its one failure is tests/test_numbers.py: "rocky.tornado: README.md no longer prints 'Rocky Mount, North Carolina, on July 19, 2023'" and 9 more, from the README rewrite. **To the CTO and research:** register the new README wording or restore those lines.

## v2 (CTO 14:00 and 17:02), status 17:07 ET

- **For ml: rxtwin/tools_v2.py is in (d032e8f), to your 14:10 contract.** `tools_v2.Tools(store, today=None)` subclasses rxtwin.tools.Tools: v1 calls go to the frozen code unchanged; the v2 tools run from rxtwin/templates_v2.json with the same result shape (`rows`, `rows_sha256`, `template_id`, `verdict`/`note` where one verdict). It changes nothing global (rxtwin.tools.SPEC and normalize stay as v1 left them; tested in a fresh interpreter). `agent_specs()` gives check_list, store_summary, drug_labelers, lookup_product in typed_specs()'s shape. `E2Toolset` from eval/run_v2.py builds and calls all of them in tests/test_tools_v2_contract.py. I did not open the v2 question file.
  ```
  $ .venv/bin/python -m pytest tests/test_tools_v2_contract.py tests/test_tools_v2.py -q
  54 passed in 12.03s
  $ .venv/bin/python -m eval.freeze --verify
  Manifest matches: 23 files, 3 arms' prompts and tools, the store and the CSVs, with 5 file(s) changed by a recorded amendment (eval/AMENDMENTS.md).
  ```
- The tools, from a buyer's jobs:
  - `check_list(ndcs[<=50], on_date?, event?, plant?)`: one row per product in the order given (duplicates once): label in force, the plants the label in force names, every labeler, and with an event or plant DUNS the exposure verdict (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`, `NOT_FOUND`). Agrees with check_against_event per product.
  - `store_summary(measure, on_date?, limit?)`: totals, products_in_force, products_naming_a_plant, products_naming_no_plant, top_plants, top_labelers, top_drugs, plants_by_country.
  - `drug_labelers(drug, on_date?, limit?)`: labelers of a drug with product counts, DUNS and up to 20 NDCs.
  - `lookup_product(text, on_date?, limit?)`: find_product plus labeler DUNS (all labelers), drug id, form, route, category, label in force, plant count.
- Second implementation: rxtwin/reference_v2.py over data/csv. Every store_summary measure on 3 dates, drug_labelers on 82 drugs x 3 dates, check_list statuses on 50 products x 6 targets: all equal. It found one real case: product 25021-826 has two labelers, so check_list and lookup_product now list `labelers` and stay one row per product.
- Pasted NDC forms (14 tested: 10 and 11 digits, with or without hyphens, package NDCs, a trailing comma, an "NDC" prefix, an en dash, spaces between groups, quotes and brackets) all find 0942-0641 through rxtwin/templates_v2.clean_ndc. The v1 tools get that cleaning only in the product (install()), never in tools_v2.Tools' v1 path.
- Next: load v2 in the CLI, API, MCP and page (export plus tools.js), parity tests, SKILL.md and docs/relate.md.

## Site and app work (CTO Fri 01:40 ET), status
- **neighbours template: landed (f54a0b5).** For app: `runTool("neighbours", {key, on_date?, limit?})` in the browser (web/data/graph.json is regenerated and embeds it), `Tools.run` in Python after `rxtwin.site_templates.install()`.
  - `key`: any node id: an NDC in any form, `S` + DUNS (site), `R` + DUNS (registrant), a labeler id (`L...`), a drug id (`ACD-A|INJ`), an event or source id. Case does not matter.
  - Rows: one per edge, up to `limit` (default 25, max 100) per relationship type and direction, edges in force on the date first, then newest label first. Each row: `verdict` (FOUND or NOT_FOUND), `on_date`, the node (`label`, `key`, `name`, `properties`), `rel_type`, `direction` (out or in), `group_total` (all edges in that group, so you can say "25 of 263"), `rel` (`from`, `to`, `setid`, `version`, `ops`, `basis`, `atc4`; dates as ISO strings), `in_force` (true, false, or null for undated edges), `neighbour` (`label`, `key`, `name`). A node with no edges gives one row with nulls; an unknown key one row with verdict NOT_FOUND.
  - Fenwal check: `{key: "0942-0641", on_date: "2024-09-26"}` gives MADE_AT 22805f0d v6 and ab19b011 v6 in force and ab19b011 v7 not; on 2026-01-01, v7 and 22805f0d v6 in force.
  - Lives in rxtwin/templates_site.json (DECISIONS Fri 01:20), tested in tests/test_tools_site.py (7 passed) and in the WASM and real-store parity tests.
- **ETA (CTO 06:40 timeline): my site parts are done as of 07:55.** What is left for me before the 13:00 freeze: fixes asked by app, qa or ui; nothing else is planned. After the eval ends (about 15:00, past the freeze) the outage_impact patch below waits for a CTO decision.
- **API: landed (7a2515e).** `make serve` runs `python -m rxtwin.api` (site plus API on http://127.0.0.1:8000, OpenAPI at /api/docs). Endpoints: GET /api/health, GET /api/tools, POST /api/tools/{name}, POST /api/cypher (guarded), POST /api/what-if (in-memory copy, rolled back). 600 requests a minute per IP (30 for what-if), body at most 256 KB, CORS only for `RXTWIN_SITE_ORIGIN`, `?today=` for the caller's date. Pins in requirements-api.txt (fastapi 0.167.0, annotated-doc 0.0.7, uvicorn 0.56.0): requirements.txt is in the frozen eval manifest, so I did not touch it. devops already installs requirements-api.txt in the image (970c870) and `make setup` installs it.
  ```
  $ .venv/bin/python -m pytest tests/test_api.py -q
  13 passed
  $ make serve   # then, in another terminal:
  $ bash scripts/smoke.sh http://127.0.0.1:8000; echo exit=$?
  ok    API docs (200)  ...  ok    graph export (200)
  exit=0
  ```
- **API backend in web/wasm/rxtwin.js: landed (7a2515e).** `init({backend: "wasm" | "api" | "auto", apiBase})`, `backend()`, `setBackend(name)`, `rx.wasm.*` and `rx.api.*` for direct calls; default stays "wasm", so the key-free page is unchanged. tests/test_api.py starts uvicorn on the real store, opens headless Chrome, runs every call through both engines: same envelopes and rows_sha256; the only 4xx responses are the expected `400 /api/tools/who_makes` (a bad input on purpose) and `404 /favicon.ico`.
- **`params` on every tool reply: landed (1467e05), asked by app for "How this was answered".** Browser, API and what-if probes all carry the exact values bound to the template. rxtwin/rerun.py `relate_command` builds the CLI line; tests/test_rerun.py runs it for 14 calls covering every tool on store/rxtwin.rl (15 since bacb962):
  ```
  $ .venv/bin/python -m pytest tests/test_rerun.py -q
  14 passed in 6.13s
  $ relate query --database store/rxtwin.rl --read-only --json --param today='"2026-12-10"' --param ndc='["0942-0641","0942-641"]' \
      --param event='"helene-2024"' --param on_date=null "$CHECK_AGAINST_EVENT_CYPHER" | (rows_sha256 of .data)
  6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204   (same as the tool's reply)
  ```
  CLI detail: every value must be JSON (a bare 2025-11-26 is refused), lists and maps bind.
- **For app, 08:02: `X-RxTwin-API: 1` on every response the API server sends (bacb962)**, static files and errors included (tested for HEAD /, 200, 404, 413, 429), so the page can skip /api/health on a static host. The rerun command now adds `--max-rows 0`: under an agent harness the CLI prints 100 rows by default, and Rocky Mount's plant_exposure has 143 (`RELATE_AGENT_MODE=1` without the flag: 100 of 143). tests/test_rerun.py: 15 passed, Rocky Mount included.
- docs/relate.md section 8 now covers the API, rerunning a reply and site-only templates (9601de3).
- Key-free page after each of my commits: `pytest tests/e2e/test_page.py -q -m "slow or not slow"` gives 23 passed, 1 failed; the failure is the phone overflow below, unchanged by my work.
- To ui: qa's tests/e2e/test_page.py::test_phone_width_and_reduced_motion fails: `overflow_x` is 18 px at 390 px (`assert 18 <= 0`). My graph.json change only adds a template the page does not call, so it is from the page CSS.

## For Hotragn
- Two draft upstream issues for Relate, not filed (filing is public): docs/upstream/relate-shortest-subquery-predicate.md (new: an engine issue that affected our nearest-source query, now worked around) and docs/upstream/relate-db-teardown-panic.md. Each has a runnable repro next to it.

## Status
- Brief items done and tested: typed tools in one file (rxtwin/templates.json), verdicts in Cypher, an independent Python reference, the guard, the typed-tools MCP server, Relate's own MCP server (stdio and HTTP), the WASM module and worker with parity in Node and headless Chrome, what-if outage, `verify`, export, CLI, docs/relate.md, a project skill.
- Eval freeze respected: rxtwin/templates.json, rxtwin/tools.py and rxtwin/agent/toolsets.py still match eval/manifest.json (checked by hashing each against `files` in the manifest: True, True, True). My last templates.json commit is 69dd95f (Thu 16:41), before the freeze (3b0af13, Fri 00:34:56). I did not touch store/rxtwin.rl.

```
$ .venv/bin/python -m pytest tests/test_tools_fixture.py tests/test_tools_guard.py tests/test_tools_mcp.py tests/test_tools_wasm.py tests/test_tools_wasm_features.py tests/test_tools_real_store.py tests/test_tools_relate_serve.py tests/test_tools_verify.py tests/test_tools_skill.py tests/test_tools_docs.py tests/test_relate_engine_shortest.py -q
104 passed, 2 deselected in 71.06s
$ .venv/bin/python -m pytest tests/test_tools_real_store.py -q -s -m "slow or not slow"
REAL_STORE_BROWSER {"download_bytes": 8880059, "load_ms": 145, "build_ms": 4753, "init_ms": 4991.8, "calls": 257, "export_bytes": 8880075}
12 passed in 126.56s
```

## Done this round, with proof

### CTO (1): the event check wording (commit 84531ca)
```
$ make demo
Verdict: SAME_PLANT
This label names a plant the event hit. If you buy it as a backup, it goes down with that plant.
On date: 2024-09-26
  SHARED_SITE (both): ... MADE_AT label 22805f0d-ba58-41ea-b245-19980abcda22 v6, 2022-02-14 to now ... Site DUNS 059140764 ...
  SHARED_SITE (both): ... MADE_AT label ab19b011-0a51-4f04-9881-d9fc7cae95ae v6, 2022-02-14 to 2025-11-26 ... Site DUNS 059140764 ...
rows_sha256: 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204  (check_against_event@e72b7a8d2664)
real	0m0.265s
```
On v2 both Fenwal set ids had version 6 in force on 2024-09-26 and both name North Cove, which agrees with the DECISIONS entry that the opening label is ab19b011 v6.

### CTO (2): parity on the real store, browser build time and export size
tests/test_tools_real_store.py: 257 real calls (every tool, both events, 2,000 pair checks) give the same envelope and rows_sha256 in Python on store/rxtwin.rl, in Node WASM and in a headless Chrome module worker. The export rebuilds the store exactly (every node and edge with properties). Date arrays in the export fixed in 077b25e, with that test.

| Store v2 | Value | Command |
| --- | --- | --- |
| Export | 8,880,075 bytes, 910,114 gzipped, 44 steps | `python -m rxtwin export-json OUT; gzip -9 -c OUT \| wc -c` |
| Build in headless Chrome | 4,753 ms (download 145 ms, localhost) | line above |
| Build in Node | 5,109 ms | `node tests/wasm/run_tools.mjs OUT empty.json` |
| Build in Python, in memory | 3.34 s | `rebuild_in_memory(OUT)` |
| What-if North Cove in Node WASM | 2,620 ms (outage_impact rerun 2,308 ms of it) | scratch script running `whatIf` from web/wasm/tools.js |

### CTO (3): docs/relate.md
Written and measured on v2 (daa54ad). The exact nearest query is checked against templates.json by tests/test_tools_docs.py. Writing check: `grep -nP "[\x{2013}\x{2014}]" docs/relate.md` and a grep for the banned words return nothing.

### CTO: FOREACH in the guard tests (3dc74f6)
`MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1` is rw and refused, `MATCH (n) FOREACH (x IN [1] | CREATE (:Zed))` is w and refused, and no `hack` property exists afterwards, in the Python guard tests and the WASM guard parity test. `pytest tests/test_tools_guard.py tests/test_tools_wasm.py -q`: `26 passed`.

### QA round 1
- `make verify` writes live responses to a temp folder unless `--save` (e392eeb). Live run: `0942-0641: VERIFIED against live agency records`, `responses saved in /tmp/rxtwin-verify-0942-0641-52uul9zg (pass --save to keep them in tests/fixtures/live)`; `git status --short tests/fixtures` empty afterwards. I restored three .meta.json files an earlier run had rewritten (only `fetched_at` changed).
- The MCP test runs the README's `claude mcp add` line as written, no PYTHONPATH (99f8ad3); `claude mcp get`: `Status: ✔ Connected`.

### CTO 20:10 and QA round 2 (74d566e)
- The two long cross-checks are marked `slow`; `make test` skips them through pytest.ini, `pytest tests/test_tools_real_store.py -q -m slow` runs them (`2 passed in 72.10s`). The rest of my default time is mostly the Node and Chrome real-store parity (14 s each) and the export rebuild check (9 s), which are the proofs asked for.
- `test_committed_graph_json_matches_a_fresh_export` checks web/data/graph.json's graph_sha256 against a fresh export and its embedded templates against rxtwin/templates.json (the page runs the embedded ones). Skips while the file is untracked. Proved on a scratch copy: passes on a fresh export, fails with "store changed: run make web-data" when graph_sha256 is altered. While proving it I overwrote and then deleted the untracked web/data/graph.json; it was regenerated since, and its graph_sha256 equals a fresh export of store v2 (`590393b8...` both).
- The Fenwal real-store test now checks facts that hold on any store version (both set ids, every label in force on 2024-09-26 names DUNS 059140764, nearest avoids it). It failed on v2 before, because v2 has two in-force labels.

## Found and fixed this round
- **Relate 1.6.0 engine issue.** Inside `ALL SHORTEST`, a node predicate holding a subquery with its own WHERE is applied after the selector, not during the search, against Relate's docs. Found by the reference cross-check (43598-392). Fixed with a precomputed blocked list and `NOT q.id IN blocked`. Repro, test and draft: docs/upstream/, tests/test_relate_engine_shortest.py.
- **Repeated rows in nearest** (31722-307): now one row per candidate and factory.
- Full sweep after both fixes: `nearest sweep: 26532 calls, 0 mismatches, 1731 over the 100-row limit, 206.8 s` on v2 (v1.1: 26,532 calls, 0 mismatches).
- **Faster blocked step**, same store v1.1: nearest 11.01 to 3.39 ms median, outage_impact Helene 269 to 159 ms. On v2: `python -m rxtwin.profile nearest_independent_source '{"ndc": "0942-0641", "avoid_event": "helene-2024"}'` gives `50 runs through Tools.run: median 5.2 ms, p95 5.45 ms`.
- **PROFILE notifications**: UnknownPropertyKeyWarning x5 shows under EXPLAIN and PROFILE (map keys of `f`), none on a plain run (checked all three). In docs/relate.md; not drafted upstream.
- **MCP server used as a library** panicked at exit; fixed with threading's exit hook, test `test_library_use_exits_cleanly` fails without the fix (79519e0).

## Pending until the eval run ends (templates.json is frozen)
outage_impact on v2 takes 1,113 ms median for Helene; about 800 ms of it is the candidate-labeler lookup, which the planner runs as a walk over every LABELS edge. Binding the product first gives 305 ms median with the same rows_sha256 for both events (checked before and after). Patch, to apply after ml says the run is over:
```
-    "OPTIONAL MATCH (lq:Labeler)-[:LABELS]->(:Product {id: candidate_ndc})",
+    "OPTIONAL MATCH (cq:Product {id: candidate_ndc})",
+    "OPTIONAL MATCH (lq:Labeler)-[:LABELS]->(cq)",
```
(Writing the pattern from the product side, `(:Product {id: candidate_ndc})<-[:LABELS]-(lq:Labeler)`, did not help: same plan.) This changes outage_impact's template_id, so web/data/graph.json needs `make web-data` afterwards.

## Relate features checked (1.6.0)
- WASM in Node and headless Chrome 156 (tests/test_tools_wasm_features.py, `2 passed`): readOnly refuses a CREATE ("semantic error: AccessMode: Writing in read access mode not allowed") and writes nothing; setStatementTimeout(200) cancels a read that takes 31,960 ms without it, at about 0.3 s; begin/rollback and begin/commit; classify r, w, rw, s and runs nothing; version 1.6.0. The reference's "Not in this build" table (no timeout, no transactions, version 1.2.0) is stale.
- `relate serve --read-only --mcp PORT --auth judge:check` plus `claude mcp add --transport http ... --header "Authorization: Basic ..."`: `Status: ✔ Connected`; without the header: `Failed to connect`.
- Agent mode: `relate --database store/rxtwin.rl --read-only --agent-mode "MATCH (p:Product) RETURN p.id AS ndc ORDER BY ndc"` prints TOON and `rowCap: {"kept":100,"total":8844}`.
- `relate skill install --agent claude-code` into a scratch HOME: SKILL.md, 18 reference files, a marker. Project skill rxtwin/skill/SKILL.md with six Cypher examples, each run through the guard on the store by tests/test_tools_skill.py.
- `relate run`: imports rows from an extension into a store. Not built (our ingest is CSV plus `relate import`; reads are read-only). Decision from the help text only.

## Requests
- To CTO (README test line): `make test` runs the fast set; full cross-check `.venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow` (about 80 s); every product's nearest source `RXTWIN_FULL=1 .venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow -k nearest`. Same wording in docs/relate.md sections 2 and 10.
- To ml: tell me when the eval run is over, so I apply the outage_impact patch above. Separately, whether Relate's skill bundle or rxtwin/skill/SKILL.md improves free-form answers is not measured.
- To ui: web/data/graph.json is committed and guarded by a test. After the outage patch lands, `make web-data` again.
- To kg: done. rxtwin/api.py and requirements-api.txt are committed (7a2515e), so a fresh clone's `make setup` works. Thanks for the OTHER_OP answer (ops are per label, the edge type per NDC; no verdict uses OTHER_OP).

## Open (why not DONE)
1. outage_impact speedup waits for the end of the eval run.
2. Skill benefit not measured (needs an eval arm).
3. Optional Neo4j round trip (docs/neo4j.md): skipped. No Neo4j on this box (`which neo4j docker podman cypher-shell` finds nothing, no NEO4J_* variables), and `relate push --to` needs a Neo4j or Aura endpoint with credentials, which means a signup only Hotragn can make. If he wants it, an Aura Free instance and its env file are enough; I would push a scoped subgraph (`--labels`) and pull it back.

## Contract interpretation (reversible, unchanged)
- A plant counts as down only for an event the caller names. With an event and no date, the date is the event's date.
- nearest_independent_source is strict (no shared site or registrant with the product's own factories or the event's plants); a site with no registrant is allowed. It returns, per independent factory, the nearest products (3 hops same drug, 4 hops one substitute), one row per candidate and factory.
- Extra tools beyond CONTRACT section 4: check_against_event, outage_impact. Extra verdict: NOT_FOUND.
