# STATUS

Updated Fri Dec 11, 01:20 ET by the CTO session.

## Needs Hotragn
- Eval capacity, survey done (ml, Thu 20:10 ET; details and proving commands in team/out/ml_capacity.md). With no signup, nothing on this box can carry the frozen eval by Friday: Groq free is about 200K tokens a day per model (about 5 questions on all 3 arms), the Gemini free models allow 20 requests a day each, GitHub Models was retired on Jul 30 2026 (its API now returns a bare "OK"), and Mistral has no free API. **Correction, Fri 01:20 ET (research, claims row 82): Cerebras is not free in the way we first wrote.** Its pages say: "New accounts receive $5 in free credits after adding a verified payment method", API access stays inactive until a payment method is added, and the credit expires after 30 days. The rate limits ml quoted are right (qwen-3.8-27b: 300 requests and 150K uncached tokens a minute, no daily cap). At $0.99 per million input tokens and $1.49 per million output, the $5 credit covers the frozen set at about k=1 ($3.27 to $4.92 on ml's token estimates), and k=3 would cost about $10 to $15. So it needs a card on file even if nothing is charged. That is your call, and we do not assume it. Second choice: NVIDIA NIM (build.nvidia.com key, about 40 requests a minute per forum reports). No-signup route: a vLLM job on Explorer that you start (steps in the file). Local CPU was not measured, because Claude Code's permission check blocked running llama.cpp. CTO plan: qwen3.8-27b is on Groq's free tier too, so ml freezes the set on store v2 and starts the run on Groq tonight; if you choose to add a Cerebras key, the same model carries on there within the $5 credit (k=1), with the provider recorded on every tape. If no key arrives by Fri 08:00 ET, we publish what the free tiers finish and say plainly how much of the frozen set that is. No paid spend either way.
- Local model (HANDOFF Tier 1, and free eval capacity with no rate limit): the CTO downloaded the official Ollama v0.40.21 Linux release from GitHub to ~/opt/ollama (sha256 cd138f8e...064d7b, matches the release's sha256sum.txt). Claude Code's permission check refused to start it, as it did for ml's llama.cpp. If you want it, run `! ~/opt/ollama/bin/ollama serve` in a spare terminal (or add a Bash permission rule for it), and ml will pull a small Qwen model and measure it. Without it, Tier 1 in the README is the MCP server plus your own agent, and the eval runs on Groq's free tier.
- The VM keeps pausing for hours (Thu 10:55 to 13:55 and 16:45 to 19:58 ET). Every session stops while it is paused, and the overnight eval will too. If you can keep this machine awake until Friday evening, that protects the eval run and the final checks.
- The demo video waits for your go, and will show only the real product and real results.

## Name: RxTwin
- Product name **RxTwin** (code, CLI and packages: `rxtwin`; repo github.com/Hotragn/rxtwin, private). Tagline: "Different company. Same plant."
- Why: it says what the product finds. Two prescription products sold under different companies' names can be twins made in one plant. Six letters, easy to say, not a common word.
- Clash check, run Thu 06:30 ET: 0 GitHub repositories named rxtwin, free on npm and PyPI, 0 mentions in the 330 gallery entries, and a web search for "RxTwin" found no product or company. Runner-up "Dunsight" was also free but reads like "gunsight". Known small risk: developers may think of ReactiveX (RxJS). The tagline settles it.
- Look (full spec in web/IDENTITY.md, reviewed by the CTO): the identity borrows from an IV bag label and the pen a buyer uses to circle the factory line on it.
  - Wordmark: "RxTwin" in Public Sans ExtraBold with a thin pen-red line under it that forks in two under "Twin" (two products, one line back to the plant). Favicon is the same mark at 32 px. No pills, molecules, gradients, glow or emoji.
  - Palette, one job per colour: Label Stock #F6F4EE (paper), Docket Ink #17191C (text and borders), Ledger Rule #C9C1AF (hairlines), Pen Red #B42318 (SAME_PLANT and the hand-drawn circle), Stamp Violet #5B3A86 (SAME_REGISTRANT), Floor Green #33594A (NO_SHARED_SOURCE and "hash matches"), Shortage Amber #F2B833 (UNKNOWN and sample mode).
  - Type: Public Sans for the interface, Source Serif 4 for reading text, IBM Plex Mono for codes, DUNS numbers and hashes.
  - Every text and background pair passes WCAG AA (tests/web/test_contrast.py). Colour is never the only signal: each verdict also has its own glyph and prints its code.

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

- Verified by the CTO (Thu 16:40 ET): relate found that Relate 1.6.0 applies a node predicate containing a subquery with its own WHERE (EXISTS { ... WHERE ... }, COUNT { ... WHERE ... }) after the ALL SHORTEST selector, not during the search, which the docs' path selector table says it should. I reran the repro (docs/upstream/relate_shortest_subquery_predicate.py): the plain list test and the bare pattern predicate return the 3-hop path, and the two subquery forms return nothing. Our templates work around it by computing the blocked products first and testing `NOT q.id IN blocked` inside the pattern, which is applied during the search. The draft upstream issue is in docs/upstream/ and is not filed, because filing is public (Hotragn's call).
- Verified by the CTO (Thu 16:35 ET): tests/test_tools_real_store.py, 11 of 11 pass on store v1.1 (reference cross-check on every same-drug pair per date, and Python, Node WASM and headless Chrome return the same rows on 257 real calls). An earlier run had 2 failures because kg rebuilt the store during the run. The rerun on the finished store passed.
- Judge page, qa round 1 fixes (ui, Thu 19:58 ET, commit cfbb5b1): the console stays clean (optional files load only when web/data/manifest.json lists them), the tool form uses what you type, path dates are readable, the Rocky Mount section says it shows today's labels, and the engine banner shows the export's graph_sha256, which stays the same across store rebuilds. ui reports qa's page test 24 of 24 and tests/web 20 of 20.
- Store v1.1 (kg, Thu 15:40 ET): full DailyMed history dates, Source nodes, drug key fix. Store v2, which adds the label versions in force on the event dates, is fetching: 1,651 of about 4,263 versions at 16:37 ET, about 2.7 a second.

## In progress (sessions)
- kg: ingest and store v1, dated labels, claim checks.
- relate: typed tools, guard, MCP server, WASM proof and parity.
- ml: agent loop, question set, three-arm eval.
- ui: judge page design and build.
- research: live re-checks of the opening case, credits, citations, red team.
- qa: started Thu 10:50 ET (fresh clone, README commands, tests, MCP, page).

## Risks
- This VM paused again Thu 10:55 to 13:55 and 16:45 to 19:58 ET, on top of about 4 hours overnight and about 1 hour Thu morning (wall-clock timers jumped while process clocks did not). Build time can vanish without warning. Long jobs must be resumable, and the plan keeps buffer for it.
- Store v1 is late: kg's DailyMed refresh was too slow (2.3 s per set id). kg is switching to the Dec 8 cache plus a parallel history refresh.

## Deadline
Fri Dec 11, 9:00 PM ET (6:00 PM PT). Our target for an approved package: Fri 3:00 PM ET.
