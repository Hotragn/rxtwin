# Contract: the shared shapes every session builds against

Owner: CTO. Change this file only through the CTO. If your work needs a change, write the request in your OUT file under "Contract change requests" and keep going with the current version.

Product name: **RxTwin** (code and packages: `rxtwin`). Tagline: "Different company. Same plant." Python package: `rxtwin`.

## 1. Repo layout

```
ingest/            fetch and parse public data, write CSVs (owner: kg)
data/raw/          downloaded source files (gitignored except small manifests)
data/csv/          the CSVs the store is built from (committed, they are small)
store/rxtwin.rl the persistent Relate store, single file (committed)
store/build.sh     one command that rebuilds the store from data/csv
rxtwin/         Python package (owner: relate, except eval/ and agent/)
  templates.json   THE single source of every typed tool's Cypher (owner: relate)
  tools.py         typed tools over relate-db, reading templates.json
  guard.py         free-form Cypher gate (--classify must say r)
  mcp_server.py    stdio MCP server exposing the typed tools
  cli.py           `python -m rxtwin ...`
  agent/           agent loop, providers, replay recorder (owner: ml)
eval/              questions, manifests, arms, runs, scoring (owner: ml)
web/               the static judge page with Relate WASM (owner: ui, wasm worker by relate)
docs/              numbers.md, sources.md, method.md, diagrams (owner: research and CTO)
tests/             pytest and node tests (owner: each session for its code, qa audits)
team/              briefs, OUT files, STACK.md, this contract
```

## 2. Graph schema (v1)

All ids are strings. DUNS is always a 9-digit string with leading zeros, typed `:string` in every CSV header, imported with `relate import --graph-type`.

Nodes:
- `Labeler {id, name, duns}`: the company on the label (openFDA labeler / SPL author).
- `Product {id: product NDC "LLLLL-PPPP" as openFDA writes it, name, generic, setid, route, dosage_form, marketing_category}`.
- `Drug {id: "<INGREDIENT KEY>|<FORM CLASS>", name, form_class, short: boolean, shortage_status, shortage_snapshot: date}`.
- `Site {id: "S"+duns, duns, name, country}`: a factory named on a label (SPL establishment).
- `Registrant {id: "R"+duns, duns, name, masked: boolean}`: the FDA registrant of the site (DECRS). Names that look like private people are written as "(masked)" with masked=true.
- `Event {id, name, date}`: a plant loss (Helene at North Cove, the Rocky Mount tornado).
- `Source {id, title, publisher, date, url, quote}`: an outside record we cite (letters, FDA pages).

Relationships:
- `(Labeler)-[:LABELS]->(Product)`
- `(Product)-[:IS]->(Drug)`
- `(Product)-[:MADE_AT {from: date, to: date, setid, version: int, ops: string[]}]->(Site)`: the label version `version` of `setid` named this site with a manufacture operation, and that version was in force from `from` (its effective date) until `to` (the next version's effective date, or 9999-12-31 for the current one). One edge per (product, site, label version span).
- `(Product)-[:OTHER_OP {from, to, setid, version, ops}]->(Site)`: same, for sites with no manufacture operation (pack, label, analysis, API). Kept for honesty and display. No verdict uses it.
- `(Site)-[:REGISTERED_BY]->(Registrant)`
- `(Drug)-[:SUBSTITUTE {basis: "ATC4", atc4}]->(Drug)`: therapeutic class neighbour. Tools walk it at most one hop.
- `(Event)-[:HIT {from: date}]->(Site)`
- `(Source)-[:ABOUT]->(Event|Site|Product|Labeler)`

"Factory" always means MADE_AT (manufacture operation). Never MADE_AT or OTHER_OP.

## 3. Verdicts

`check_backup(current, candidate, on_date)` compares two products' factories as named by the label versions in force on `on_date` (default: today).
- `SAME_PLANT`: they share a MADE_AT site.
- `SAME_REGISTRANT`: no shared site, but a site of each is registered by the same registrant.
- `NO_SHARED_SOURCE`: both labels name at least one factory, and no site or registrant is shared.
- `UNKNOWN`: either label in force on that date names no factory. Never guess.
Each verdict returns the path that proves it (or, for UNKNOWN, which label names no factory).

## 4. Typed tools (names and return shapes are fixed; Cypher lives in templates.json)

Every tool returns JSON: `{"tool", "args" (normalized), "template_id", "rows": [...], "rows_sha256", "verdict"?, "note"?}`. `rows_sha256` is SHA-256 over the canonical JSON of `rows` (sorted keys, no whitespace, business keys only, never element ids, no timings). Inputs are trimmed; NDCs normalized to the store's format.

1. `find_product(text, limit=10)` → rows `{ndc, name, labeler, drug_id}`.
2. `who_makes(ndc, on_date?)` → rows `{ndc, labeler, site_duns, site_name, registrant, from, to, version}`, plus `status` in {NAMED, LABEL_NAMES_NO_FACTORY}.
3. `check_backup(current_ndc, candidate_ndc, on_date?)` → verdict plus path rows.
4. `plant_exposure(duns_or_name, on_date?)` → every product and labeler whose label in force names that plant (this is where Fenwal shows up behind North Cove).
5. `nearest_independent_source(ndc, on_date?, avoid_event?)` → the closest product (same drug first, then one SUBSTITUTE hop) whose label names a factory that shares neither site nor registrant with the product's own factories or the event's site. Built as a predicate-filtered shortest path (Relate 1.6.0). Returns the path and the hop count, or a clear "none found" with the reason.
6. `label_history(ndc)` → each label version with its dates and the factories it named (the path-level diff across time).
7. `read_cypher(statement)` (free-form arm and escape hatch) → refused unless `relate query --classify` reports `r`; read-only open; statement timeout.

## 5. Data rules
- Public FDA, NLM and openFDA data only. Record the URL, fetch date and licence of every source in `data/SOURCES.md`.
- No contact columns, no personal names. Mask registrant names with no company marker.
- Every number shown anywhere maps to a script or query in `docs/numbers.md` and a test.

## 6. Added Thu 03:00 ET (v1.1): four product features

8. `plants_you_cant_lose(on_date?, limit?)` → drugs where every label that names a factory names the same single plant, with how many labelers and products sell it, sorted by labeler count. Also per plant: how many drugs it is the only named factory for. This is the buyer's "single points of failure" list.
9. `check_backup_list(pairs, on_date?)` → runs check_backup over a buyer's list of (current NDC, backup NDC) pairs and returns one row per pair with the verdict and path. The page accepts a pasted or uploaded CSV. This is the buyer's real job: audit the backup plan before the plant goes down.
10. What-if outage: the templates treat any plant with an `(:Event)-[:HIT]->(:Site)` as down. In the browser, the page opens a WASM transaction with `begin()`, creates an Event and a HIT edge for a plant the judge picks, reruns nearest_independent_source and plants_you_cant_lose, shows what broke, then calls `rollback()`. In Python the same runs inside a transaction that is rolled back on a throwaway in-memory copy, never the committed store.
11. Source check: `python -m rxtwin verify <ndc>` rechecks each hop of a path at the agency that owns it, live: openFDA NDC API (labeler, set id) and the DailyMed SPL XML for that set id (the DUNS appears with a manufacture operation). It saves the responses under tests/fixtures/live/ so a test replays them offline. openFDA allows browser requests (checked: access-control-allow-origin *), DailyMed does not, so the page rechecks the openFDA hop live and links the DailyMed label.

## 7. Makefile targets (CTO owns the Makefile; you own the command it calls)
- kg: `make store` (store/build.sh), `make data` (`python -m ingest all`).
- relate: `make demo` (`python -m rxtwin check 0942-0641 --against-event helene-2024`, prints verdict and path), `make verify`, `make mcp` (`python -m rxtwin serve-mcp`).
- ml: `make replay` (`python -m rxtwin.agent.replay web/tapes`), `make eval-check` (`python -m eval.run --check 10`).
- research and CTO: `make numbers` (`python -m docs.numbers --check`).
- everyone: `make test` runs all of pytest. Keep your tests fast; mark slow or network tests with `@pytest.mark.slow` or `@pytest.mark.network` (skipped by default).
If a command signature does not fit, put a request in your OUT file and the CTO will change the Makefile.

## 8. Interfaces settled by the CTO (Thu 07:00 ET)
- Tapes: `web/data/tapes/<case>-<arm>.json` in the shape ui proposed in team/out/ui.md (`{case, arm, model, provider, recorded_at, question, store_sha256, steps: [...], final_answer}`, each tool step's `result` is the full tool JSON from section 4). ml writes them, ui reads them.
- Scoreboard: ml writes `web/data/results.json` alongside docs/results.md; the page reads the JSON.
- Browser module: relate builds `web/wasm/rxtwin.js` with `init`, `runTool`, `whatIf` exactly as ui proposed in team/out/ui.md, unless relate finds a reason to change it, in which case relate writes the change in its OUT file and tells ui.
- Canonical hash: `rows_sha256` = SHA-256 of `json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`. Dates are ISO strings, integers stay integers, no floats unless rounded in Cypher. relate confirms this in docs/relate.md and in a test; the page recomputes it with SubtleCrypto and must match byte for byte.
- CSV file names and headers: kg follows the names relate listed in team/out/relate.md ("Requests" to kg) unless kg has a reason not to, written in kg.md. Event id for Helene: `helene-2024`; for Rocky Mount: `rocky-mount-2023`.
