# Brief: Relate database expert and full stack engineer (role name: relate)

Goal: make Relate carry the reasoning. Build the typed tools from team/CONTRACT.md section 4 as Cypher templates in one file, run them identically from Python (relate-db), from an MCP server, and from the browser (Relate WASM), and prove each Relate 1.6.0 feature we use actually works.

Your folders: sameplant/ (except sameplant/agent/), web/wasm/ (the worker and the JS tool runner only; the ui session owns the rest of web/), tests/test_tools_*.py, tests/wasm/, docs/relate.md, team/out/relate.md.

Read first: CONTRACT.md. The Relate docs in full for the parts you use, not overviews: context/relate_docs/reference.txt (Cypher, CLI query and serve, import, WASM API, MCP), guides.txt (embed in browser, Python, MCP), changelog.md (1.6.0), and context/relate_docs/relate_repo (README, docs/, examples). context/round4/P2_tech/TECH.md sections 2 and 3 and sec_agent.md. context/keyfree/OPTIONS.md, ttools.py, replay_verify.py.

Already verified by the CTO on 1.6.0 (scratch tests): `import --graph-type` keeps a `duns:string` column's leading zeros (an untyped column still drops them) and refuses a mistyped value and a duplicate key; `query --classify --mode envelope` gives queryType r, w, s correctly and does not execute; a read-only CALL subquery is r; `ANY SHORTEST (a)-[r:T WHERE r.from <= date($d) AND r.to > date($d)]-+(b)` filters inside the search; `relate serve --read-only --mcp stdio` exposes read_cypher and get_schema. Python relate-db 1.6.0 and npm @relate/relate-wasm 1.6.0 install. Do not trust anything else until you run it.

Work, in order:
1. Until store/sameplant.rl exists, build a small fixture store from hand-written CSVs in the CONTRACT schema (tests/fixtures/) that includes a Fenwal-like case, a same-registrant case, an UNKNOWN case and a dated label change. Write tests first.
2. sameplant/templates.json and sameplant/tools.py: every typed tool, with input normalization, the canonical rows hash, and the verdict logic computed by Cypher, never by the model. `nearest_independent_source` must be a real predicate-filtered shortest path (1.6.0) and documented in docs/relate.md with the exact query, its PROFILE, and timings. Write a second, independent implementation of each verdict in plain Python over data/csv for cross-checking (tests compare them on every product pair you can afford).
3. sameplant/guard.py: free-form Cypher is allowed only if classify returns r, run read-only with a statement timeout. Test that writes, schema changes and procedures with writes are refused.
4. sameplant/mcp_server.py: stdio MCP server (official `mcp` Python SDK) exposing the typed tools plus guarded read_cypher, over the committed store, read-only. Test it with a real MCP client handshake. Document the exact `claude mcp add` line and test it.
5. WASM (target Thu 14:00 ET for the proof, Thu 20:00 for the worker): test on 1.6.0 under Node and headless Chromium: build the graph from a JSON export in a module worker, `begin()/rollback()`, `setStatementTimeout`, `{readOnly: true}`. The docs disagree on WASM transactions and timeouts, so record what you see. Write web/wasm/ (worker plus `runTool(name, args)` using the same templates.json) and a row-parity test that runs every template on a sample of inputs in both the .rl store and the WASM rebuild and compares rows_sha256. Export script: `python -m sameplant export-json web/data/graph.json`.
6. `python -m sameplant` CLI: `check`, `exposure`, `nearest`, `history`, `find`, `serve-mcp`, `export-json`. One `make demo` target that prints the Fenwal verdict and path from a fresh clone in under a minute.

Done means: every tool tested on fixture and real store, Python and WASM give identical hashes, MCP works with a real client, docs/relate.md explains which 1.6.0 features we use, why, and the proof for each.

## Added Thu 03:00 ET: read CONTRACT.md section 6
Build tools 8 and 9, the what-if outage support (Event and HIT in templates, WASM begin/rollback in the worker), and `python -m sameplant verify`. Priority after the core tools and the guard, before polish. Note: Fenwal ACD-A has two set ids in DailyMed (ab19b011-0a51-4f04-9881-d9fc7cae95ae v7 and 22805f0d-ba58-41ea-b245-19980abcda22 v6); handle products with more than one set id.

## Optional, last, only if everything above is done and verified
Neo4j round trip: `relate push` the store into a local Neo4j Community server and `relate pull` it back, then show the Fenwal verdict query gives the same rows over Bolt. The box has no Java or Docker, so this needs a JDK and the Neo4j tarball in a scratch folder. Record it in docs/neo4j.md. Skip it if time is short.

## Added Thu 03:35 ET: Relate's own agent features (from Hotragn)
Use Relate's agent features where they do real work, and document each in docs/relate.md with proof:
- `relate serve --read-only --mcp stdio` (and `--mcp PORT` for HTTP) is the free-form Cypher surface for agents. Our typed MCP server sits beside it. Document both `claude mcp add` lines and test both.
- `relate skill install` and `relate skill check`: check that the embedded skill bundle helps an agent write correct Cypher on our store, and ship a short project skill (a SKILL.md for this store: schema, verdict rules, the typed tools) that a judge's coding agent can install.
- `relate extension` and `relate run`: look at whether the typed tools can ship as a Relate command extension (`relate run sameplant check ...`). Build it only if it is clean and works on 1.6.0.
- Agent mode (`--agent-mode`, TOON output, row cap) for any CLI path an agent drives.
