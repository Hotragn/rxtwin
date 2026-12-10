# STATUS

Updated Thu Dec 10, 02:40 ET by the CTO session.

## Needs Hotragn
- Nothing blocking yet. For your information: the eval uses your GEMINI_API_KEY and GROQ_API_KEY from this box (no Anthropic key here). Spend is logged in eval/spend.csv, with a stop and ask point at about $40.
- Working name is "Same Plant" (tagline "Different company. Same plant."). Tell me if you want another name.
- The demo video waits for your go, and will show only the real product and real results.

## Done
- Private remote github.com/Hotragn/same-plant (origin, master). The CTO pushes with team/bin/safe_push.sh, which checks the repo is still private, refuses tracked .env and context/ files, and scans history for the real key values on this box and for key-shaped strings.
- Relate 1.6.0 installed from the official installer (signature checked).
- G0 checks on 1.6.0 pass: `import --graph-type` keeps `duns:string` leading zeros and refuses mistyped values and duplicate keys (untyped columns still drop zeros); `query --classify` gives r, w, s and runs nothing; a read-only CALL subquery classifies as r; date predicates inside `ANY SHORTEST` filter during the search; `serve --read-only --mcp stdio` works (tools: read_cypher, get_schema). relate-db 1.6.0 (Python) and @relate/relate-wasm 1.6.0 install.
- Team set up: team/README.md, team/CONTRACT.md, team/STACK.md, briefs in team/briefs/.

## In progress (sessions)
- kg: ingest and store v1, dated labels, claim checks.
- relate: typed tools, guard, MCP server, WASM proof and parity.
- ml: agent loop, question set, three-arm eval.
- ui: judge page design and build.
- research: live re-checks of the opening case, credits, citations, red team.
- qa: starts Thu afternoon.

## Deadline
Fri Dec 11, 9:00 PM ET (6:00 PM PT). Our target for an approved package: Fri 3:00 PM ET.
