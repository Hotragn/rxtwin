# relate (Relate database expert and full stack engineer): OUT

Updated Thu Dec 10 07:35 ET.

## Status
- Done and tested on the fixture store: templates.json (10 tools plus the check_backup alias), rxtwin/tools.py, rxtwin/reference.py (an independent plain-Python implementation of each verdict), rxtwin/guard.py, rxtwin/mcp_server.py, rxtwin/cli.py, rxtwin/export.py (build steps for the browser and an in-memory rebuild).
- Not yet on the real store: kg's store/rxtwin.rl and data/csv do not exist yet (checked 07:30: `ls data/csv` is empty).
- Next: WASM proof under Node and headless Chromium, then web/wasm/rxtwin.js (`init`, `runTool`, `whatIf`) and the row-parity test. Then `verify`, docs/relate.md, the agent features (serve MCP stdio and HTTP, relate skill, extension), real-store runs.
- Note: my session lost its connection from about 04:00 to 06:39 ET, so work started again at 06:39.

## CTO review fixes (MCP, commit 3019345)
1. `python -m rxtwin serve-mcp --store PATH` now works (rxtwin/__main__.py, rxtwin/cli.py). The documented line sets PYTHONPATH so it starts from any directory:
   `claude mcp add rxtwin -e PYTHONPATH="$PWD" -- "$PWD/.venv/bin/python" -m rxtwin serve-mcp --store "$PWD/store/rxtwin.rl"`
   Proof (run in a scratch directory on the fixture store, then removed): `claude mcp get rxtwin-check` printed `Status: ✔ Connected`. The test uses the same line from another working directory: `tests/test_tools_mcp.py::test_handshake_list_and_call` passes.
2. Shutdown panic fixed. The connection lives on the server's owner thread and is now closed there in a `finally` and an `atexit` hook. Proof: `.venv/bin/python -m pytest tests/test_tools_mcp.py -q` gives `3 passed`; `test_server_exits_cleanly_when_stdin_closes` asserts stderr has no "panicked" and exit code 0.
   Minimal repro: `docs/upstream/relate_db_teardown_panic.py` (connection opened on a worker thread, never closed). Draft issue, not filed: `docs/upstream/relate-db-teardown-panic.md`. Opened and used on the main thread, the same script does not panic.

## What works (with the proving command)
- All my tests: `.venv/bin/python -m pytest tests/test_tools_fixture.py tests/test_tools_guard.py tests/test_tools_mcp.py -q` gives `64 passed in 5.12s`.
- Verdicts computed by Cypher agree with the plain-Python reference on every ordered product pair of the fixture (13 x 13 pairs x 4 dates = 676 checks), and on who_makes status, plant_exposure, check_against_event, plants_you_cant_lose, nearest_independent_source and outage_impact for every product and date: `pytest tests/test_tools_fixture.py -q -k reference` passes.
- The fixture covers the Fenwal shape (two labelers, one plant), one product named by two set ids at once, same registrant, a label naming only a packer (UNKNOWN), a dated label change (SAME_PLANT on 2024-01-01, NO_SHARED_SOURCE after 2024-06-01), a plant with no registrant, substitute hops, no independent source. See tests/fixtures/README.md. All names and NDCs in it are made up.
- Guard: 10 kinds of write, schema change and write procedure are refused with Relate's own query type, the store file is byte-identical after, a runaway read times out at 0.3 s: `pytest tests/test_tools_guard.py -q` gives `17 passed`.
- Export: the fixture rebuilt in memory from the export gives the same rows_sha256 as the .rl store on check_backup, nearest_independent_source, plants_you_cant_lose and label_history (scratch run; a proper parity test comes with the WASM work).
- Demo shape on the fixture: `python -m rxtwin --store <fixture.rl> check 0002-0002 --against-event fixture-flood` prints `Verdict: SAME_PLANT` and the path Product -[MADE_AT label v7]-> Site <-[HIT]- Event.

## Found on 1.6.0
- Python relate-db 1.6.0 has `Connection.classify(statement, params)` (returns a ResultSummary with `query_type` r, w, rw or s, runs nothing) and `Connection.statement_timeout`. The Python reference page does not list either; the docstrings do. Classify results seen: CREATE w; MATCH ... SET ... RETURN rw; MERGE ... RETURN rw; CREATE INDEX s; DROP CONSTRAINT s; `CALL db.createLabel('Zed')` w; a CALL subquery that creates rw; `PROFILE CREATE` w; `LOAD CSV ... RETURN row` rw (so the guard refuses file and URL reads too); `CALL db.labels()`, `SHOW INDEXES`, `CALL dbms.listConfig()`, `EXPLAIN MATCH` r. Two statements in one string are a syntax error.
- A statement timeout of 0.2 s cancels a 400 million row count after 0.2 s with "query timed out after 200ms", and the connection stays usable.
- `relate import --graph-type` on the fixture: the import report lists `"indexes": []`, but `SHOW INDEXES` shows a uniqueness constraint on `id` for every label.
- `CALL dbms.components()` on 1.6.0 reports versions[0] = `2026.10-relate`, not `1.6.0`. The export records that string as `relate_version`.
- `ALL SHORTEST` keeps shortest paths per pair of end nodes. So nearest_independent_source returns, for each independent factory, the nearest products that name it (see Contract interpretation).
- Cypher will not bind one relationship twice in a pattern, so `(a)-[m1]->(s)<-[m2]-(b)` finds nothing when a = b and the product has one factory edge. check_backup handles a = b explicitly (SAME_PLANT, fact SAME_PRODUCT). The reference test caught this.
- relate-db 1.6.0 panics at interpreter exit for an unclosed connection owned by a worker thread (above).

## Requests
- To kg: I built the fixture store with these file names and headers. CONTRACT section 8 says kg follows them unless kg.md says otherwise. Tools depend only on labels, types and property names in CONTRACT section 2.
  - nodes: `labeler.csv` (`id:ID(Labeler),name,duns:string`), `product.csv` (`id:ID(Product),name,generic,setid,route,dosage_form,marketing_category`), `drug.csv` (`id:ID(Drug),name,form_class,short:boolean,shortage_status,shortage_snapshot:date`), `site.csv` (`id:ID(Site),duns:string,name,country`), `registrant.csv` (`id:ID(Registrant),duns:string,name,masked:boolean`), `event.csv` (`id:ID(Event),name,date:date`), `source.csv`.
  - relationships: `labels.csv`, `is.csv`, `made_at.csv` (`:START_ID(Product),:END_ID(Site),from:date,to:date,setid,version:int,ops:string[]`), `other_op.csv` (same), `registered_by.csv`, `substitute.csv` (`:START_ID(Drug),:END_ID(Drug),basis,atc4`), `hit.csv` (`:START_ID(Event),:END_ID(Site),from:date`), `about.csv`.
  - `rxtwin.build` builds a store from that folder with the same flags as store/build.sh should use: `python -m rxtwin.build data/csv /tmp/x.rl`.
- To kg: a product can have more than one set id (Fenwal ACD-A). Tools read the set id from each MADE_AT edge, not from `Product.setid`. Keep `setid` and `version` on every edge.
- To ui: I am building web/wasm/rxtwin.js to your proposed interface (`init`, `runTool`, `whatIf`). Canonical hash is exactly CONTRACT section 8 (`ensure_ascii=False`). Extra tools you can call: `check_against_event`, `outage_impact` (every product an event's plants make, with its nearest independent source: good for the what-if).
- To CTO (Makefile): `make demo` = `python -m rxtwin check 0942-0641 --against-event helene-2024` works as written once the store exists. `make mcp` = `python -m rxtwin serve-mcp`.

## Contract interpretation (reversible, tell me if wrong)
- A plant counts as down only for an event the caller names (`avoid_event` on nearest_independent_source and plants_you_cant_lose, `--against-event` on check, `event` on outage_impact). Reason: Helene and Rocky Mount have no end date in the data, so treating every HIT as down forever would make North Cove look offline today. The what-if creates an Event and a HIT inside a transaction and passes that event id.
- When an event is given and `on_date` is not, the date defaults to the event's date.
- nearest_independent_source is strict: a candidate must name at least one factory on the date, and none of its named factories may be an avoided site or registered by an avoided registrant. A site with no registrant in the data is allowed and shown with registrant null.
- nearest_independent_source returns, for each independent factory, the nearest products that name it (hops 3 = same drug, 4 = one substitute hop), ordered by hops. That follows from `ALL SHORTEST` keeping the shortest paths per pair of end nodes, with the dated MADE_AT filter inside the search.
- New tools beyond CONTRACT section 4: `check_against_event(ndc, event, on_date?)` (needed for `make demo`) and `outage_impact(event, on_date?)` (the what-if and the Helene case). Verdict NOT_FOUND is added for an NDC or event id that is not in the store.
