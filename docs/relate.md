# How RxTwin uses Relate 1.6.0

RxTwin answers one question for a hospital buyer or their agent: if I buy this product as a backup, does it come from the same plant as what I buy now? The answer comes from one Relate graph of FDA labels, the plants they name, the firms that registered those plants, and plant events. This page lists each Relate 1.6.0 feature we use, why, and the command that shows it working. Every number here comes from a command on this page. The store measured is store v2, the one the eval is frozen on (11,860 nodes, 38,303 relationships, file SHA-256 starting `3ffcbf8762f6`). A few comparisons were measured on the earlier store v1.1 and say so.

Versions, checked on this machine:

```
$ relate --version
Relate v1.6.0
$ .venv/bin/pip show relate-db | head -2
Name: relate-db
Version: 1.6.0
$ grep '"version"' web/wasm/vendor/relate-wasm/package.json
  "version": "1.6.0",
```

The browser engine reports the same version: `CALL dbms.components()` returns `Relate ["1.6.0"]` in Node and in headless Chrome (tests/test_tools_wasm_features.py).

## 1. One store file, nine typed tools, three surfaces

The graph lives in one file, `store/rxtwin.rl`, built by `relate import --graph-type` from the CSVs in data/csv (kg owns the build; `make store`). Every question is a Cypher template in one file, `rxtwin/templates.json`. The same template text runs:

- from Python on the .rl file (relate-db), behind the CLI `python -m rxtwin` and the RxTwin MCP server;
- in the browser, in Relate WASM, on a graph rebuilt from a JSON export (section 8).

The tools: `find_product`, `who_makes`, `check_backup_list` (and its one-pair alias `check_backup`), `check_against_event`, `plant_exposure`, `label_history`, `nearest_independent_source`, `outage_impact`, `plants_you_cant_lose`.

Each result carries the template id (tool name plus the first 12 hex digits of the SHA-256 of its Cypher) and a hash of its rows, so a recorded answer can be rerun and compared.

```
$ make demo
.venv/bin/python -m rxtwin check 0942-0641 --against-event helene-2024
Verdict: SAME_PLANT
This label names a plant the event hit. If you buy it as a backup, it goes down with that plant.
On date: 2024-09-26
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label 22805f0d-ba58-41ea-b245-19980abcda22 v6, 2022-02-14 to now]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label ab19b011-0a51-4f04-9881-d9fc7cae95ae v6, 2022-02-14 to 2025-11-26]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
rows_sha256: 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204  (check_against_event@e72b7a8d2664)
real	0m0.265s
```

## 2. Verdicts come from Cypher, and a second implementation checks them

The model never decides a verdict. Each template computes it (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`, `NOT_FOUND`; `FOUND` or `NONE_FOUND` for the nearest source) and returns the path that justifies it.

`rxtwin/reference.py` computes the same verdicts in plain Python straight from the CSVs, with no Relate involved. The tests compare the two:

- On the 42-node fixture: every ordered pair of products on four dates, and every product for each other tool (tests/test_tools_fixture.py).
- On the real data (tests/test_tools_real_store.py), on three dates (2023-07-19, 2024-09-26, 2026-12-10): 13,744 same-drug pairs per date (up to 6 products per drug), the plant status and event check for all 8,844 products, the exposure of all 976 sites, `plants_you_cant_lose`, both outages, and `nearest_independent_source` on every tenth product under three conditions.
- A full sweep of `nearest_independent_source` on every product (`RXTWIN_FULL=1` with `-m slow`): 26,532 calls (8,844 products, each for today, for Helene and for Rocky Mount), 0 disagreements, 206.8 s on store v2 (the same sweep on v1.1: 26,532 calls, 0 disagreements).

This cross-check found two real problems, both fixed: a product checked against itself returned `NO_SHARED_SOURCE` (one relationship cannot bind twice in a pattern, so the a = b case now has its own branch), and the Relate filter issue in section 4.

The status and event check for every product, and the nearest sample, take about 40 s each, so they are marked `slow`: `make test` skips them (pytest.ini sets `-m "not slow and not network"`), and this runs them:

```
$ .venv/bin/python -m pytest tests/test_tools_fixture.py tests/test_tools_real_store.py -q             # default set
$ .venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow                               # the slow cross-checks
$ RXTWIN_FULL=1 .venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow -k nearest      # every product
```

## 3. Dated label edges

A label names its plants, and labels change. Each `MADE_AT` edge is one label version naming one site, with `from` and `to` dates (the current version has `to = 9999-12-31`). A tool asks for the edges in force on a day `d` with `m.from <= d AND m.to > d`. The date defaults to the event's date when an event is named, else today.

That is how the demo above finds the labels in force on 2024-09-26. The NDC sits on two set ids. On that date version 6 of each was in force, and both name North Cove; version 7 of ab19b011 replaced its version 6 on 2025-11-26:

```
$ .venv/bin/python -m rxtwin history 0942-0641
  setid                                 version  from        to          role     site_duns  site_name
  22805f0d-ba58-41ea-b245-19980abcda22  6        2022-02-14  9999-12-31  factory  059140764  Baxter Healthcare Corporation
  ab19b011-0a51-4f04-9881-d9fc7cae95ae  6        2022-02-14  2025-11-26  factory  059140764  Baxter Healthcare Corporation
  ab19b011-0a51-4f04-9881-d9fc7cae95ae  7        2025-11-26  9999-12-31  factory  059140764  Baxter Healthcare Corporation
```

## 4. nearest_independent_source: a filtered shortest path

The question: where else can I get this drug, from a plant that shares neither a site nor a registrant with mine, and is not a plant the event hit? We walk from the product to its drug, optionally one hop to a substitute drug (same ATC level 4 code), down to another product, and to a plant named by a label in force on the date. `ALL SHORTEST` keeps every shortest such path to each plant, so the same drug (3 hops) wins over a substitute (4 hops) for any given plant.

The exact query, from rxtwin/templates.json (template id `nearest_independent_source@30c23962013f`):

```cypher
OPTIONAL MATCH (x:Product) WHERE x.id IN $ndc
WITH collect(x.id) AS found
WITH [c IN $ndc WHERE c IN found][0] AS pid
OPTIONAL MATCH (start:Product {id: pid})
OPTIONAL MATCH (e:Event {id: $avoid_event})
WITH start, e, CASE WHEN $on_date IS NOT NULL THEN date($on_date) WHEN e IS NOT NULL THEN e.date ELSE date($today) END AS d
CALL (start, d) {
  OPTIONAL MATCH (start)-[m:MADE_AT]->(s:Site) WHERE m.from <= d AND m.to > d
  RETURN collect(DISTINCT s.id) AS own_sites
}
CALL (e) {
  OPTIONAL MATCH (e)-[:HIT]->(s:Site)
  RETURN collect(DISTINCT s.id) AS event_sites
}
WITH start, e, d, own_sites, event_sites, own_sites + [x IN event_sites WHERE NOT x IN own_sites] AS avoid_sites
CALL (avoid_sites) {
  OPTIONAL MATCH (s:Site)-[:REGISTERED_BY]->(g:Registrant) WHERE s.id IN avoid_sites
  RETURN collect(DISTINCT g.id) AS avoid_regs
}
CALL (d, avoid_sites, avoid_regs) {
  OPTIONAL MATCH (bs:Site) WHERE bs.id IN avoid_sites
  WITH d, avoid_regs, collect(bs) AS by_site
  OPTIONAL MATCH (g:Registrant)<-[:REGISTERED_BY]-(bs:Site) WHERE g.id IN avoid_regs
  WITH d, by_site, collect(bs) AS by_reg
  UNWIND by_site + by_reg AS bs
  MATCH (bs)<-[mb:MADE_AT]-(b:Product) WHERE mb.from <= d AND mb.to > d
  RETURN collect(DISTINCT b.id) AS blocked
}
OPTIONAL MATCH path = ALL SHORTEST (start)-[:IS]->(:Drug)-[:SUBSTITUTE]-{0,1}(:Drug)<-[:IS]-(q:Product WHERE q <> start AND NOT q.id IN blocked)-[m:MADE_AT WHERE m.from <= d AND m.to > d]->(s:Site)
WITH start, e, d, avoid_sites, avoid_regs, own_sites, path, q, m, s
ORDER BY q.id, s.id, m.from DESC, m.setid
WITH start, e, d, avoid_sites, avoid_regs, own_sites, q, s, collect(path)[0] AS path
OPTIONAL MATCH (lq:Labeler)-[:LABELS]->(q)
OPTIONAL MATCH (s)-[:REGISTERED_BY]->(gs:Registrant)
WITH start, e, d, avoid_sites, avoid_regs, own_sites, path, q, s, lq, gs,
     CASE WHEN start IS NULL OR ($avoid_event IS NOT NULL AND e IS NULL) THEN 'NOT_FOUND' WHEN size(own_sites) = 0 THEN 'UNKNOWN' END AS early
WITH start, e, d, avoid_sites, avoid_regs, early, collect(CASE WHEN early IS NULL AND path IS NOT NULL THEN {path: path, q: q, s: s, lq: lq, gs: gs} END) AS found
WITH start, e, d, avoid_sites, avoid_regs, coalesce(early, CASE WHEN size(found) > 0 THEN 'FOUND' ELSE 'NONE_FOUND' END) AS verdict, found
UNWIND CASE WHEN verdict = 'FOUND' THEN found ELSE [null] END AS f
WITH start, e, d, avoid_sites, avoid_regs, verdict, f
ORDER BY length(f.path), f.q.id, f.s.id
LIMIT $limit
RETURN start.id AS ndc, toString(d) AS on_date, e.id AS avoid_event, avoid_sites, avoid_regs AS avoid_registrants, verdict,
       f.q.id AS candidate_ndc, f.q.name AS candidate_name, f.lq.name AS candidate_labeler,
       f.s.duns AS site_duns, f.s.name AS site_name, f.gs.name AS registrant,
       CASE WHEN f IS NULL THEN null ELSE length(f.path) END AS hops,
       CASE WHEN f IS NULL THEN null ELSE length(f.path) = 3 END AS same_drug,
       CASE WHEN f IS NULL THEN [] ELSE [n IN nodes(f.path) | {label: labels(n)[0], key: n.id, name: n.name}] END AS nodes,
       CASE WHEN f IS NULL THEN [] ELSE [r IN relationships(f.path) | {type: type(r), from: toString(r.from), to: toString(r.to), setid: r.setid, version: r.version}] END AS rels
```

Both filters sit inside the pattern, so they apply during the search: the date test on the `MADE_AT` edge, and the blocked list on `q`. A path to a blocked product never wins, so a longer path to an allowed one comes back instead. One row comes back per candidate and plant, with the newest label in force as the evidence; without that step, a product on three set ids that name the same plant filled three rows and pushed real candidates past the row limit.

On the opening case:

```
$ .venv/bin/python -m rxtwin nearest 0942-0641 --avoid-event helene-2024
Verdict: FOUND
On date: 2024-09-26. Avoided plants: S059140764. Avoided registrants: R005083209.
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 0942-9001, ACD Blood-Pack Units (PL 146 PLASTIC)) -[MADE_AT label ba894daa-688e-4a9e-bd74-e71797f951bb v9, 2022-04-28 to now]-> (Site DUNS 091164590, Fenwal International, Inc.)
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 14537-817, ACD A) -[MADE_AT label 395aec48-198a-4aed-8e38-7accfb3232f9 v4, 2019-02-01 to 2025-01-24]-> (Site DUNS 233649834, Terumo BCT, Ltd.)
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 14537-820, Anticoagulant Citrate Dextrose (ACD-A)) -[MADE_AT label 0130d7c8-d067-4528-beb7-166559c33be9 v1, 2023-08-02 to 2025-01-24]-> (Site DUNS 233649834, Terumo BCT, Ltd.)
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 14537-967, ACD A) -[MADE_AT label 570770de-9b48-4fc1-a1ee-06002ca9504f v4, 2019-01-16 to 2025-01-24]-> (Site DUNS 233649834, Terumo BCT, Ltd.)
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 23731-6051, Anticoagulant Citrate Dextrose A) -[MADE_AT label 5bcd261e-ebba-4ecb-af22-e5aaeb04499b v5, 2023-02-15 to now]-> (Site DUNS 962863838, Citra Labs, LLC)
  3 hops: (Product 0942-0641) -[IS]-> (Drug ...) <-[IS]- (Product 43203-852, Anticoagulant Citrate Dextrose A ACD-A) -[MADE_AT label b850deac-161f-4bb0-ac7f-bceac2a230c0 v3, 2019-02-01 to 2025-01-27]-> (Site DUNS 233649834, Terumo BCT, Ltd.)
rows_sha256: fb4c7f183a6077caecc1f3aeafeb867d58ae312d0008e805aa792149dfbf9c22  (nearest_independent_source@30c23962013f)
```

(Shortened here: the command prints every node of the path in full, with each candidate's labeler.) On store v2 there are six candidate products of the same drug, at three independent plants (Fenwal International, Terumo BCT, Citra Labs), all at 3 hops.

### PROFILE and timings

`python -m rxtwin.profile` runs the template once under `PROFILE`, prints Relate's operator tree, then times 50 plain runs through the same `Tools.run` the CLI and MCP server use:

```
$ .venv/bin/python -m rxtwin.profile nearest_independent_source '{"ndc": "0942-0641", "avoid_event": "helene-2024"}' --today 2026-12-10
PROFILE nearest_independent_source {"ndc": "0942-0641", "avoid_event": "helene-2024"}: 6 rows, 6.00 ms under PROFILE
operator                                        rows  own ms  details
ProduceResults                                     6    0.21  16 item(s)
 Projection                                        6   0.057  7 item(s), ordered, limit
  Unwind                                           6   0.006  AS f
   Projection                                      1   0.022  7 item(s)
    EagerAggregation                               1    0.03  7 item(s), keys: start, e, d, avoid_sites, avoid_regs, early, aggregation
     Projection                                    6   0.103  12 item(s)
      Optional(Expand)                             6   0.027  (s)-[:REGISTERED_BY]->(gs:Registrant), optional, strategy: Walker
       Optional(Expand)                            6   0.052  (q)<-[:LABELS]-(lq:Labeler), optional, strategy: Walker
        EagerAggregation                           6   0.091  9 item(s), keys: start, e, d, avoid_sites, avoid_regs, own_sites, q, s, aggregat
         Projection                                6   0.026  10 item(s), ordered
          Optional(Expand)                         6   0.233  path = (start)-[:IS]->(:Drug)-[:SUBSTITUTE*0..1]-(:Drug)<-[:IS]-(q:Product)-[m:M
           CallSubquery                            1   2.062
            CallSubquery                           1   0.553
             Projection                            1   0.038  6 item(s)
              CallSubquery                         1   0.022
               CallSubquery                        1   0.092
                Projection                         1   0.004  3 item(s)
                 Optional(NodeIndexSeek)           1   0.016  RANGE INDEX e:Event(id) WHERE id = $avoid_event, optional, strategy: Walker
                  Optional(NodeByLabelSeek)        1   0.046  RANGE INDEX start:Product(id), optional, strategy: Walker
                   Projection                      1   0.013  1 item(s)
                    EagerAggregation               1   0.018  1 item(s), aggregation
                     Optional(NodeByLabelSeek)     1   0.136  RANGE INDEX x:Product(id), optional, WHERE filter, strategy: Walker
notifications: EstimationMiss, UnknownPropertyKeyWarning x5
50 runs through Tools.run: median 5.2 ms, p95 5.45 ms, max 5.51 ms
```

Timings change from run to run (on store v1.1 the same call had a 3.6 ms median, 3.76 ms in the CTO's rerun). The first version of the `blocked` step (commit 077b25e) read every `MADE_AT` edge. Timed on store v1.1, plain runs, that version had a median of 11.01 ms for this call (50 runs) and 269 ms for `outage_impact` on Helene (10 runs); the current one, which seeks the avoided sites through the id index, 3.39 ms and 159 ms. On store v2, where 93 products name North Cove on the Helene date (14 on v1.1), `outage_impact` for Helene takes 1,113 ms median. Most of that (about 800 ms) is one `OPTIONAL MATCH` for the candidate's labeler, which the planner turns into a walk over every `LABELS` edge; binding the candidate product first brings it to 305 ms with the same rows_sha256 on both events. That change waits until the eval run ends, because rxtwin/templates.json is in the eval's frozen manifest.

About the notifications. `UnknownPropertyKeyWarning` (five of them, for `gs`, `lq`, `path`, `q` and `s`) appears under `EXPLAIN` and `PROFILE` only; a plain run returns no notifications. These are keys of the map `f`, read as `f.q`, `f.s` and so on, not store properties: the planner cannot tell a map key from a property at plan time. They change nothing in the result. `EstimationMiss` says the planner's row estimate was ten times or more above the actual rows on one operator; it is a planner note, not an error.

### A Relate 1.6.0 issue I found and work around

Relate's patterns reference says a condition inside the pattern is applied "during the search, under every selector". In 1.6.0 that holds for a plain predicate on a node, but not when the node predicate holds a subquery with its own `WHERE` (`EXISTS { ... WHERE ... }`, `COUNT { ... WHERE ... }`, or a pattern comprehension with `WHERE`). Then the shortest path is selected first and the predicate drops it afterwards, so a valid longer path is lost. Our first version wrote the "not made at an avoided plant" test as such a subquery, and the cross-check caught it on product 43598-392: the nearest product at one plant was itself blocked, and the four-hop alternatives at that plant disappeared.

The fix is the `blocked` list computed in its own `CALL` and tested with the plain `NOT q.id IN blocked`. The same behaviour shows in Relate WASM 1.6.0. A 6-node repro is in docs/upstream/relate_shortest_subquery_predicate.py, a draft issue in docs/upstream/relate-shortest-subquery-predicate.md (not filed: filing is public and waits for Hotragn's approval), and tests/test_relate_engine_shortest.py pins the behaviour, so a Relate upgrade that fixes it shows up as a failing test.

```
$ .venv/bin/python docs/upstream/relate_shortest_subquery_predicate.py
plain list test      [['a', 'h', 'far', 't']]
pattern predicate    [['a', 'h', 'far', 't']]
EXISTS with WHERE    []
COUNT with WHERE     []
```

## 5. The canonical row hash

`rows_sha256` is the SHA-256 of the rows serialised as `json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`, as CONTRACT section 8 sets. `rxtwin/tools.py` (`canonical_json`, `rows_sha256`) and `web/wasm/tools.js` (`canonicalJson`, `sha256Hex`) implement it; tests/test_tools_fixture.py recomputes it from the rows with exactly that call, and the parity tests in section 8 compare the Python and JavaScript hashes on every call.

## 6. Free-form Cypher behind a guard

Questions no tool covers go through `rxtwin/guard.py` (the MCP tool `read_cypher`):

1. `Connection.classify(statement, params)` asks Relate what the statement would do without running it. Anything but `r` is refused with the query type and a reason.
2. The store is opened with `read_only=True`, so a write that got past step 1 would still fail.
3. `Connection.statement_timeout` bounds each statement (5 s by default), and results are capped at 200 rows with `truncated` set. Relate checks the timeout between steps of the plan, so a read can run a little past it: five runaway reads on store v2 stopped after 5.0 to 6.2 s. The error says both numbers ("reads here stop after 5 s, and this one stopped after 5.4 s") and the reply carries `elapsed_ms`.

What Relate 1.6.0 classifies, as the tests check it: `CREATE` and `DETACH DELETE` are `w`; `SET`, `MERGE`, `LOAD CSV`, a writing `CALL` subquery and `FOREACH (... | SET ...)` are `rw`; `FOREACH (... | CREATE ...)` and `CALL db.createLabel` are `w`; `CREATE INDEX` and `DROP CONSTRAINT` are `s`; a read-only `CALL` subquery is `r`. Two statements in one string fail to parse. The store file's SHA-256 is unchanged after the refused statements.

```
$ .venv/bin/python -m pytest tests/test_tools_guard.py -q
```

## 7. Two MCP surfaces

**Typed tools** (`rxtwin/mcp_server.py`, built on the official `mcp` Python SDK): 11 tools, all marked read-only: the nine typed tools, the `check_backup` alias, and `read_cypher` through the guard. After `make setup` (which installs rxtwin editable), from the repo root:

```
claude mcp add rxtwin -- "$PWD/.venv/bin/python" -m rxtwin serve-mcp --store "$PWD/store/rxtwin.rl"
```

tests/test_tools_mcp.py starts that exact command from another folder with no `PYTHONPATH`, lists the tools over a real stdio client, checks the rows equal the Python tools' rows, and checks the server exits with no panic when stdin closes. `claude mcp get` on it printed `Status: ✔ Connected` (registered in a scratch folder, then removed).

relate-db 1.6.0 panics at interpreter exit if a connection opened on a worker thread is left open. The server closes its connection on its owner thread before exit. Repro and draft issue: docs/upstream/relate-db-teardown-panic.md (not filed).

**Relate's own server**, for free-form reads: `relate serve --read-only` with `--mcp stdio` or `--mcp PORT`. It offers `read_cypher` and `get_schema`, reports `relate-mcp 1.6.0`, and has no `write_cypher` when read-only.

```
claude mcp add rxtwin-cypher -- relate serve --database "$PWD/store/rxtwin.rl" --read-only --mcp stdio
```

Over HTTP, with basic auth:

```
relate serve --database store/rxtwin.rl --read-only --mcp 8766 --auth judge:check
claude mcp add --transport http rxtwin-cypher-http http://127.0.0.1:8766/ --header "Authorization: Basic $(printf 'judge:check' | base64)"
```

`claude mcp get` printed `Status: ✔ Connected` for the HTTP line with the header, and `Failed to connect` without it. tests/test_tools_relate_serve.py runs both transports with a real client: tool list, a read, a `CREATE` refused, and HTTP 401 without credentials. (Pick a free port: 8766 is an example.)

## 8. The browser: Relate WASM

The judge page runs the same templates in Relate WASM in a module worker (`web/wasm/worker.js`, page API `web/wasm/rxtwin.js`: `init`, `runTool`, `whatIf`, `readCypher`). WASM cannot open a .rl file, so `python -m rxtwin export-json web/data/graph.json` (`make web-data`) writes the graph as build steps: one Cypher statement per batch of up to 2,000 rows, dates as ISO strings turned back into dates by the statement. Python rebuilds the same steps in memory, and a test checks the rebuild equals the store node for node and edge for edge. Once web/data/graph.json is committed (after store v2, team/DECISIONS.md), a test checks its `graph_sha256` equals a fresh export of store/rxtwin.rl and its embedded templates equal rxtwin/templates.json, so a store or template change without `make web-data` fails the tests.

On store v2:

| Measure | Value | Command |
| --- | --- | --- |
| Export size | 8,880,075 bytes (910,114 gzipped) | `python -m rxtwin export-json OUT; gzip -9 -c OUT \| wc -c` |
| Build steps | 44 | same |
| Rebuild in headless Chrome (module worker) | 4,753 ms build, 145 ms download from localhost | `pytest tests/test_tools_real_store.py -s` (line `REAL_STORE_BROWSER`) |
| Rebuild in Node | 5,109 ms | `node tests/wasm/run_tools.mjs OUT empty.json` |
| Rebuild in Python, in memory | 3.34 s | `rebuild_in_memory(OUT)` |

**Parity.** tests/test_tools_wasm.py (fixture) and tests/test_tools_real_store.py (real store, 257 calls: every tool, both events, 2,000 pair checks) run each call in Python on the .rl file, in Node WASM and in a headless Chrome module worker, and require the same envelope and the same `rows_sha256`. They also check the what-if result equals the Python version and that the guard refuses the same statements.

**Features the docs list as missing.** The WebAssembly API reference has a "Not in this build" table that says there is no statement timeout ("None; a page that runs the engine in a worker ends a statement with `worker.terminate()`"), no explicit transactions ("Each statement commits on its own"), and gives the version as `1.2.0`. In @relate/relate-wasm 1.6.0 all of these work. tests/test_tools_wasm_features.py checks, in Node and in headless Chrome 156:

- `execute(q, null, {readOnly: true})` refuses a `CREATE` with `semantic error: AccessMode: Writing in read access mode not allowed` and writes nothing. The refusal comes back as an error envelope, not an exception, so the code checks `error` on every envelope.
- `setStatementTimeout(200)` cancels a read that runs about 32 s without it, with `query timed out after 200ms`, about 0.3 s in; `setStatementTimeout(0)` clears it.
- `begin()` then `rollback()` leaves no trace; `begin()` then `commit()` keeps the write.
- `classify(q)` returns `queryType` `r`, `w`, `rw` or `s` and runs nothing.
- `dbms.components()` reports `Relate ["1.6.0"]`.

**What-if outage.** `whatIf` takes a plant offline on a date inside a transaction (create an `Event`, add a `HIT` edge), reruns `outage_impact`, `plants_you_cant_lose` and `nearest_independent_source`, then rolls back. In Python the same runs on a throwaway in-memory copy, so the committed store is never opened for writing:

```
$ .venv/bin/python -m rxtwin whatif 059140764 --date 2024-09-26
What if plant 059140764 went offline on 2024-09-26 (rolled back afterwards):
93 products name it as a factory. 23 have no independent source.
```

In Node WASM on store v2 the what-if takes 2,620 ms, nearly all of it the `outage_impact` rerun (2,308 ms for the 93 products); see the pending speedup in section 4.

### The same calls over HTTP

`make serve` starts `python -m rxtwin.api`: FastAPI on uvicorn, serving the site and a read-only API on the same store at http://127.0.0.1:8000 (the Docker image runs the same entry point). The Python packages for it are in requirements-api.txt, kept apart from requirements.txt because that file is part of the frozen eval manifest.

| Endpoint | What it does |
| --- | --- |
| `GET /api/health` | Relate version, store file SHA-256, graph, template and site-template hashes, node and edge counts |
| `GET /api/tools` | every tool with its JSON input schema, template id and Cypher |
| `POST /api/tools/{name}` | run one tool; the body is its arguments; the reply is the same envelope as the browser and Python |
| `POST /api/cypher` | read-only Cypher through the guard (section 6) |
| `POST /api/what-if` | take a plant offline on an in-memory copy, run up to 6 probes, roll back |
| `/api/docs` | the OpenAPI page |

Tool calls run on one read-only connection. Free-form Cypher gets two more, and a Cypher call never waits in line: when both are busy with other reads, it gets 503 with `Retry-After: 5` at once, so no caller waits longer than their own read's timeout (three runaway reads sent together used to take 5, 10 and 15 s; tests/test_api.py checks the new behavior). What-if runs on a separate in-memory copy rebuilt from the export, inside a transaction that is always rolled back. Every response, static files included, carries `X-RxTwin-API: 1`, so the page can tell this server from a static host with one HEAD request before it asks for /api/health. Each IP gets 600 requests a minute (30 for what-if), a body is at most 256 KB, and CORS is off unless `RXTWIN_SITE_ORIGIN` names the site's origin. An optional `?today=YYYY-MM-DD` makes the server answer for the caller's date, so the page and the server agree when their clocks are on different days.

```
$ curl -s -X POST localhost:8000/api/tools/check_against_event -H 'content-type: application/json' \
    -d '{"ndc":"0942-0641","event":"helene-2024"}'
verdict SAME_PLANT, rows_sha256 6e3385fc6afca97b..., params {"today": "2026-12-11", "ndc": ["0942-0641", "0942-641"],
"event": "helene-2024", "on_date": null}, elapsed_ms 4.0
$ curl -s -X POST localhost:8000/api/cypher -H 'content-type: application/json' -d '{"statement":"CREATE (:X) RETURN 1"}'
{"tool": "read_cypher", ..., "refused": true, "query_type": "rw",
 "reason": "Relate classifies this statement as 'rw', not a read ('r'). Only reads run here."}
```

(The first reply is shortened to the fields shown.) `bash scripts/smoke.sh http://127.0.0.1:8000` checks a running server and exits 0 against `make serve`.

`web/wasm/rxtwin.js` can send the same calls to either engine: `init({backend: "wasm" | "api" | "auto"})`, `backend()` and `setBackend(name)`, with `rx.wasm.*` and `rx.api.*` for direct calls. "auto" picks the API when `/api/health` answers within 1.5 s. tests/test_api.py starts a real uvicorn server on store/rxtwin.rl, opens the page in headless Chrome, and runs every call through both engines: same envelopes and same rows_sha256.

**Rerunning a reply.** Every tool reply, in the browser and from the API, carries `params`: the exact values bound to the template after the inputs are normalized (an NDC becomes the list of its spellings, a missing date stays null, the day is `today`). With the reply's `cypher` that is enough to rerun it with the Relate CLI, every value written as JSON:

```
relate query --database store/rxtwin.rl --read-only --json --max-rows 0 \
  --param today='"2026-12-10"' --param ndc='["0942-0641","0942-641"]' --param event='"helene-2024"' --param on_date=null \
  '<the cypher from the reply>'
```

tests/test_rerun.py builds that command for 15 calls covering every tool (rxtwin/rerun.py `relate_command`), runs it on the real store, and the `data` rows hash to the reply's rows_sha256 in every case. A bare date such as `--param d=2025-11-26` is refused by the CLI ("invalid parameter JSON"), so it must be quoted as a JSON string. Lists and maps bind, although `relate query --help` says "JSON scalar". `--max-rows 0` matters when the command runs under an AI agent: the CLI then prints at most 100 rows by default, and the Rocky Mount plant_exposure answer has 143 (with `RELATE_AGENT_MODE=1` and no `--max-rows`, 100 of 143 come back).

### Site-only templates

The explorer on /app/ needs a query the eval does not use, and rxtwin/templates.json is frozen with the eval. Site queries live in rxtwin/templates_site.json, with the same id and hash rules, merged into the tool list at load (a name clash fails). The first is `neighbours`: one node by any id (NDC in any spelling, `S`/`R` plus DUNS, labeler, drug, event or source id), its edges up to `limit` per type and direction (default 25, at most 100), each edge marked in force or not on a date, and `group_total` so the page can say "25 of 263". It looks the node up through one index seek per label joined with UNION ALL, because a dynamic label (`MATCH (n:$($label))`) scans every node. web/data/graph.json embeds the merged templates, and tests check its `site_sha256` against the file.

### The v2 tools (rxtwin/templates_v2.json)

The eval showed where the nine tools fall short of a buyer's day: a supplier letter with a dozen products, store-wide counts, and who sells a drug (docs/results.md). Four tools answer those jobs. They live in rxtwin/templates_v2.json, with the same rules as templates.json (fixed, parameterized, read-only Cypher; rows and `rows_sha256`), because templates.json and rxtwin/tools.py are frozen with v1. `rxtwin.templates_v2.install()` loads them next to the site templates for the CLI, the MCP server, the API and the browser export; `rxtwin.tools_v2.Tools` gives them to the v2 eval's agent without changing what a v1 call returns.

| Tool | What a buyer gets |
| --- | --- |
| `check_list` | Up to 50 NDCs in one call, against a date, an event or a plant DUNS: per product, the label in force, the plants it names, every labeler, and the exposure verdict (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`, `NOT_FOUND`), one row each in the order given |
| `store_summary` | One named count over the whole store on a date: `totals`, `products_in_force`, `products_naming_a_plant`, `products_naming_no_plant`, `top_plants`, `top_labelers`, `top_drugs`, `plants_by_country` |
| `drug_labelers` | Every labeler with a product of a drug whose label is in force, with the product count, DUNS and up to 20 NDCs |
| `lookup_product` | `find_product` plus the labeler's DUNS (all labelers when there are two), drug id, form, route, category, label in force and plant count |

Definitions, the same as the v1 tools: a label is in force on day `d` when one of the product's label versions has `from <= d < to`; a plant is a `MADE_AT` edge in force on `d`. "In force" and "names a plant" are separate, so `products_naming_a_plant + products_naming_no_plant = products_in_force` (a test checks it).

Second implementation: rxtwin/reference_v2.py recomputes the counts and statuses in plain Python over data/csv. tests/test_tools_v2.py compares every `store_summary` measure on 3 dates, `drug_labelers` for 82 drugs on 3 dates, and `check_list` statuses and verdicts for 50 products against 6 targets; all agree. The check found one product with two labelers (25021-826), which is why `check_list` and `lookup_product` list `labelers` and stay one row per product. `check_list` gives the same verdict as `check_against_event` product by product.

Input cleaning: `rxtwin.templates_v2.clean_ndc` (and `cleanNdc` in web/wasm/tools.js) turns what a buyer pastes into an NDC: Unicode dashes, an "NDC" or "NDC:" prefix, spaces between digit groups, quotes, brackets and a trailing comma or full stop. Then the frozen `ndc_candidates` tries the 4-4, 5-3 and 5-4 readings. Fourteen pasted forms of 0942-0641 all find it (tests/test_tools_v2.py), and the WASM parity calls include seven of these shapes, where the browser returns the same envelope as Python. A list is split on new lines, commas and semicolons, repeats are checked once, and more than 50 gives "at most 50 NDCs in one call, got 51; split the list".

Parity: the WASM tests run every v2 tool on the fixture store in Node and headless Chrome and compare the whole envelope with Python; tests/test_rerun.py reruns each through the `relate query` CLI on the real store and gets the same `rows_sha256`.

### Speed (make bench)

`make bench` (rxtwin/bench.py) runs every tool with the page's preset arguments in Python, in the relate CLI and in Relate WASM in headless Chrome: 5 warm-up runs, then 50 timed runs each, p50 and p95. All three engines must return the same `rows_sha256` for every call or the run fails. It also records the store size, cold start to the first answer, the browser's load time and download sizes, and the machine, under `relate` in web/data/metrics.json.

Measured on December 11, 2026 with 2 warm-up and 10 timed runs per tool and engine (`python -m rxtwin.bench --warmup 2 --runs 10`; the default is 5 and 50, cut for time). Times in ms. Python is `Tools.run` on an open store; the CLI is a new `relate query` process per run (whole process, and the query time the CLI reports); WASM is the page's module in headless Chrome, worker round trip included. Every call returned the same `rows_sha256` in all three.

| Tool | Rows | Python p50 / p95 | CLI, whole process p50 / p95 | CLI, query only p50 / p95 | WASM in Chrome p50 / p95 |
|---|---|---|---|---|---|
| `find_product` | 10 | 55.5 / 67.9 | 262 / 288 | 51.7 / 55.7 | 105 / 113 |
| `who_makes` | 2 | 0.5 / 0.6 | 235 / 281 | 1.6 / 2.6 | 2.2 / 5.1 |
| `check_backup` | 2 | 2.6 / 2.8 | 225 / 296 | 3.9 / 4.6 | 9.0 / 10.9 |
| `check_backup_list` | 12 | 3.7 / 3.8 | 212 / 251 | 5.0 / 8.9 | 8.8 / 17.1 |
| `check_against_event` | 2 | 2.0 / 2.4 | 211 / 226 | 3.0 / 3.2 | 4.3 / 8.5 |
| `plant_exposure` | 143 | 3.9 / 4.5 | 214 / 250 | 4.3 / 8.7 | 10.4 / 11.6 |
| `nearest_independent_source` | 6 | 5.1 / 5.3 | 207 / 230 | 6.3 / 11.4 | 11.2 / 14.5 |
| `label_history` | 3 | 0.3 / 0.4 | 199 / 227 | 1.5 / 1.7 | 0.9 / 1.1 |
| `plants_you_cant_lose` | 50 | 66.9 / 70.1 | 300 / 318 | 73.8 / 88.7 | 115 / 191 |
| `outage_impact` | 93 | 1,179 / 1,282 | 1,382 / 1,476 | 1,167 / 1,228 | 2,149 / 2,670 |
| `neighbours` | 5 | 5.2 / 8.0 | 223 / 238 | 4.3 / 7.9 | 3.4 / 4.5 |
| `check_list` | 12 | 3.1 / 5.0 | 226 / 233 | 5.1 / 10.0 | 6.4 / 10.4 |
| `store_summary (top_plants)` | 10 | 19.9 / 26.9 | 213 / 251 | 22.9 / 23.1 | 40.4 / 51.1 |
| `store_summary (products_naming_no_plant)` | 1 | 36.4 / 40.5 | 259 / 292 | 39.1 / 45.5 | 274 / 278 |
| `drug_labelers` | 23 | 3.3 / 3.4 | 230 / 250 | 5.3 / 8.9 | 6.5 / 9.8 |
| `lookup_product` | 1 | 175 / 218 | 427 / 450 | 186 / 194 | 438 / 501 |
| `shared_plant_scale` | 1 | 161 / 184 | 408 / 451 | 167 / 181 | 297 / 310 |

- Store: store/rxtwin.rl is 2.1 MB (2,146,304 bytes), 11,860 nodes and 38,303 relationships.
- Cold start to the first answer (`who_makes` 0942-0641 in a new process, median of 5): Python 285 ms, relate CLI 197 ms.
- The browser: loading Relate WASM and building the graph from web/data/graph.json took 7.7 s, and the first answer came 7.9 s after the page started the module (one run, served from localhost). It downloads graph.json, 8.9 MB (0.9 MB gzipped), and the Relate WASM binary, 9.5 MB (3.4 MB gzipped).
- Machine: Intel(R) Xeon(R) Processor, 8 cores, 16,002 MB RAM, Linux-6.18.67+-x86_64-with-glibc2.41, Python 3.13.5, Relate v1.6.0, headless Chrome/156.0.8078.47. Measured 2026-12-11 19:01 (UTC-0500), 2 warm-up and 10 timed runs per tool and engine.

## 9. Agent features of the Relate CLI

**Agent mode.** For an agent that runs `relate` directly, `--agent-mode` (on by default under a detected agent harness) prints TOON and caps rows:

```
$ relate --database store/rxtwin.rl --read-only --agent-mode "MATCH (p:Product) RETURN p.id AS ndc ORDER BY ndc"
warning: result truncated to 100 rows (the statement returned 8844); pass --max-rows 0 for all rows, or page with SKIP/LIMIT
rows[100]{ndc}:
...
rowCap:
  {"kept":100,"total":8844}
```

The RxTwin CLI does not imitate it: an agent should call the typed tools (MCP, or `python -m rxtwin ... --json`), whose results are already small and carry their own limits (`limit`, at most 500 pairs per call).

**relate skill.** `relate skill install --agent claude-code` copies Relate's general skill bundle into `~/.claude/skills/relate`. Installed into a scratch `HOME` (so the real one is untouched), the 1.6.0 binary wrote `SKILL.md`, 18 reference files and a marker file. It is about Relate in general. For this store I ship a project skill, `rxtwin/skill/SKILL.md`: which tool answers which question, the graph's shape, the date rule, and six read-only Cypher examples. tests/test_tools_skill.py runs every example through the guard on the store (each must classify `r` and return rows) and checks every tool it names exists. To use it in Claude Code, copy it to `.claude/skills/rxtwin-store/SKILL.md`. We have not measured whether either skill improves an agent's answers; that needs an eval run (not checked).

**relate run and extensions.** `relate run <name>` runs an installed command-kind extension that emits rows for the host to import into a store. That is an ingest path. My ingest is a Python pipeline that writes CSVs for `relate import --graph-type`, and every RxTwin read opens the store read-only, so I did not build an extension. (Decision from the 1.6.0 help text; we did not build one to test.)

## 10. Reproduce

```
make setup
make demo
make verify          # live openFDA and DailyMed recheck of the Fenwal path; responses go to a temp folder unless --save
.venv/bin/python -m pytest tests/test_tools_fixture.py tests/test_tools_guard.py tests/test_tools_mcp.py \
  tests/test_tools_wasm.py tests/test_tools_wasm_features.py tests/test_tools_real_store.py \
  tests/test_tools_relate_serve.py tests/test_tools_verify.py tests/test_tools_skill.py tests/test_tools_docs.py \
  tests/test_relate_engine_shortest.py tests/test_tools_site.py tests/test_api.py tests/test_rerun.py -q
make serve           # the site and the API at http://127.0.0.1:8000; then: make smoke
make bench           # p50 and p95 per tool in Python, the CLI and WASM; into web/data/metrics.json
.venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow                            # slow cross-checks, about 80 s
RXTWIN_FULL=1 .venv/bin/python -m pytest tests/test_tools_real_store.py -q -m slow -k nearest   # every product, a few minutes
```

The Node and Chrome tests need `npm install` in tests/wasm and a Chrome binary; they skip without them.
