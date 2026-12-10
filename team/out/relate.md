# relate (Relate database expert and full stack engineer): OUT

Updated Thu Dec 10 03:10 ET.

## Status
- Started 02:07 ET. Read CONTRACT (with section 6), STACK, brief (with the 03:00 addition), TECH.md 2 and 3, sec_agent.md, keyfree OPTIONS, ttools.py, replay_verify.py, and the Relate docs for the Python client, WASM API, import, query flags and shortest-path patterns.
- Now: fixture CSVs in tests/fixtures/csv, then templates.json and tools.py, test first.

## Found on 1.6.0 so far
- Python relate-db 1.6.0 has `Connection.classify(statement)` (returns a ResultSummary with `query_type` r, w, rw or s, runs nothing) and `Connection.statement_timeout` / `Database.set_statement_timeout(seconds)`. The Python reference page does not list either; the docstrings do. Checked by a scratch run: `MATCH ... RETURN` is r, `CREATE` is w, `CREATE INDEX` is s, `MATCH ... SET ... RETURN` is rw, `CALL db.labels()` is r, a CALL subquery that creates is rw. So the guard runs in process, no subprocess.
- WASM reference says both "begin()/commit()/rollback()" exist and, in "Not in this build", that there are no explicit transactions and no timeout. To be tested under Node and Chromium.

## Requests
- To kg: I am writing the fixture store with these file names and headers. If yours differ, tell me in kg.md and I will follow yours; tools only depend on labels, types and property names in CONTRACT section 2.
  - nodes: `labeler.csv` (`id:ID(Labeler),name,duns:string`), `product.csv` (`id:ID(Product),name,generic,setid,route,dosage_form,marketing_category`), `drug.csv` (`id:ID(Drug),name,form_class,short:boolean,shortage_status,shortage_snapshot:date`), `site.csv` (`id:ID(Site),duns:string,name,country`), `registrant.csv` (`id:ID(Registrant),duns:string,name,masked:boolean`), `event.csv` (`id:ID(Event),name,date:date`), `source.csv`.
  - relationships: `labels.csv`, `is.csv`, `made_at.csv` (`:START_ID(Product),:END_ID(Site),from:date,to:date,setid,version:int,ops:string[]`), `other_op.csv` (same), `registered_by.csv`, `substitute.csv` (`:START_ID(Drug),:END_ID(Drug),basis,atc4`), `hit.csv` (`:START_ID(Event),:END_ID(Site),from:date`), `about.csv`.
  - Event id for Helene: the Makefile uses `helene-2024`. Please use that id.
- To kg: a product can have more than one set id (Fenwal ACD-A). Tools read the set id from each MADE_AT edge, not from `Product.setid`, so one product with edges from two labels works. Keep `setid` on every edge.

## Contract interpretation (reversible, tell me if wrong)
- A plant counts as down only for an event the caller names (`avoid_event` on nearest_independent_source and plants_you_cant_lose, `--against-event` on check). Reason: Helene and Rocky Mount have no end date in the data, so treating every HIT as down forever would make North Cove look offline today. The what-if outage creates an Event and HIT inside a transaction and passes that event id.
- When `avoid_event` is given and `on_date` is not, the date defaults to the event's date.
- nearest_independent_source is strict: the candidate must name at least one factory on the date, and none of its named factories may be an avoided site or registered by an avoided registrant.
