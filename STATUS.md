# STATUS

Updated Thu Dec 10, 14:05 ET by the CTO session.

## Needs Hotragn
- Eval capacity (Thu 14:05 ET): no paid spend, per Hotragn. ml is surveying free options one by one (GitHub Models through gh, OpenRouter, Cerebras, Mistral, NVIDIA NIM, vLLM on the Discovery cluster as access steps, local CPU models) and writes exact limits to team/out/ml_capacity.md. Results go here when ready, with any signup Hotragn or Grok Bot would need to do. Research found Groq's free tier caps at 200,000 tokens a day, so Groq alone cannot carry even a small set.
- Nothing blocking yet. For your information: the eval uses your GEMINI_API_KEY and GROQ_API_KEY from this box (no Anthropic key here). Spend is logged in eval/spend.csv, with a stop and ask point at about $40.
- The demo video waits for your go, and will show only the real product and real results.

## Name: RxTwin
- Product name **RxTwin** (code, CLI and packages: `rxtwin`; repo github.com/Hotragn/rxtwin, private). Tagline: "Different company. Same plant."
- Why: it says what the product finds. Two prescription products sold under different companies' names can be twins made in one plant. Six letters, easy to say, not a common word.
- Clash check, run Thu 06:30 ET: 0 GitHub repositories named rxtwin, free on npm and PyPI, 0 mentions in the 330 gallery entries, and a web search for "RxTwin" found no product or company. Runner-up "Dunsight" was also free but reads like "gunsight". Known small risk: developers may think of ReactiveX (RxJS). The tagline settles it.
- Palette and type: the ui session writes web/IDENTITY.md by Thu 10:00 ET. Recorded here once reviewed.

## Decision: the Fenwal opening stays, with its history on screen
- Research found (sources in docs/sources.md): Fenwal was Baxter's blood business until Feb 28 2007 (Baxter FY2007 annual report, Note 3), and Fresenius Kabi has owned it since Dec 14 2012. So "different company" is true on the event date, but the link is not a secret.
- The opening says it plainly: the brand on the box changed twice, and the label's factory line still names Baxter North Cove. We sell the check an agent can run at the moment of choice, not a hidden discovery. Rocky Mount stays the second case, pending research's check of its other labelers' history.

## Done
- Verified by the CTO (Thu 09:20 ET), store v1 (current labels; 11,670 nodes, 29,534 relationships, builds in 0.25 s): `make demo` prints SAME_PLANT for Fenwal ACD-A 0942-0641 against Hurricane Helene in 0.39 s, choosing label version 6, the one in force on 2024-09-26, and the store file is unchanged after the read. `make verify` rechecks the path live: openFDA gives labeler Fenwal, Inc., and DailyMed's current XML for both Fenwal set ids names DUNS 059140764. 97 of 97 tests pass. Store v2 with dated label spans for the event dates: kg's ETA is about 11:30 ET.
- Verified by the CTO (Thu 08:30 ET, fixture store): the browser module on relate-wasm 1.6.0. tests/test_tools_wasm.py, 7 of 7 pass: every template gives the same rows and rows_sha256 in Python, Node WASM and a headless Chrome module worker; the what-if outage runs in a WASM transaction and rolls back (the event is gone afterwards); the guarded Cypher refuses the same statements in both. To repeat on the real store once it exists.
- Verified by the CTO: the typed-tools MCP server. `python -m rxtwin serve-mcp --store PATH` answers a real stdio handshake with 11 tools, refuses a CREATE through read_cypher as rw, returns check_backup rows, and exits cleanly with no relate-db teardown panic (relate closes connections explicitly; repro and draft upstream issue in docs/upstream/, not filed). 64 of 64 tests pass.
- Verified by the CTO, Thu 07:50 ET: the free-form Cypher gate (rxtwin/guard.py). 61 of 61 tests pass. My own attacks: chained statements fail to parse; LOAD CSV (local file and remote URL), MERGE, FOREACH SET, a writing CALL subquery are all classified rw by Relate and refused; DROP CONSTRAINT is classified s and refused; a 5-way cartesian read is cancelled by the 2 s timeout; no write reached the store.
- Private remote github.com/Hotragn/rxtwin (origin, master). The CTO pushes with team/bin/safe_push.sh, which checks the repo is still private, refuses tracked .env and context/ files, and scans history for the real key values on this box and for key-shaped strings.
- Relate 1.6.0 installed from the official installer (signature checked).
- G0 checks on 1.6.0 pass: `import --graph-type` keeps `duns:string` leading zeros and refuses mistyped values and duplicate keys (untyped columns still drop zeros); `query --classify` gives r, w, s and runs nothing; a read-only CALL subquery classifies as r; date predicates inside `ANY SHORTEST` filter during the search; `serve --read-only --mcp stdio` works (tools: read_cypher, get_schema). relate-db 1.6.0 (Python) and @relate/relate-wasm 1.6.0 install.
- Team set up: team/README.md, team/CONTRACT.md, team/STACK.md, briefs in team/briefs/.

## In progress (sessions)
- kg: ingest and store v1, dated labels, claim checks.
- relate: typed tools, guard, MCP server, WASM proof and parity.
- ml: agent loop, question set, three-arm eval.
- ui: judge page design and build.
- research: live re-checks of the opening case, credits, citations, red team.
- qa: started Thu 10:50 ET (fresh clone, README commands, tests, MCP, page).

## Risks
- This VM paused for about 4 hours overnight and about 1 hour this morning (wall-clock timers jumped while process clocks did not). Build time can vanish without warning. Long jobs must be resumable, and the plan keeps buffer for it.
- Store v1 is late: kg's DailyMed refresh was too slow (2.3 s per set id). kg is switching to the Dec 8 cache plus a parallel history refresh.

## Deadline
Fri Dec 11, 9:00 PM ET (6:00 PM PT). Our target for an approved package: Fri 3:00 PM ET.
