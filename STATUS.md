# STATUS

Updated Fri Dec 11, 13:34 ET by the CTO session.

## Needs Hotragn
- **Timeline (Fri 13:33 ET).** The VM paused again from 10:20 to 13:32. New times: code freeze 15:00, fresh-clone QA 15:00 to 16:30, package for you at 17:00. That leaves 4 hours before the 21:00 deadline for your review, the two public steps (repo public, static site), the video and the Devpost submission.
- **Eval result (Fri 10:20 ET), so it is not a surprise.** The frozen run finished all 270 runs (90 test questions x 3 agents, qwen-3.8-27b on Cerebras). Research's independent recount: code sandbox 84 of 90, Relate MCP with free-form Cypher 82 of 90, our typed tools 73 of 90. Under the pre-registered rule, typed tools against the sandbox reads "Sandbox wins" (interval -26.7 to -1.1 points, close to 0; McNemar Holm p 0.0068). MCP against the sandbox is a tie. Most of the gap is the store-wide count questions, where the pre-registration predicted the sandbox would win, because no typed tool counts over the whole store. The typed tools matched the sandbox on every graph pattern (backup verdicts, plant exposure, label history, nearest independent source, abstention). Published as it is in docs/results.md (c9c9101) and the README Results section (2c09fbf); research's recount gives the same numbers. No tuning after the fact. The second model, gpt-oss-120b, is running within the spend stop (about $2.29 of the $8.60 new-spend stop used so far, list price) and will be reported apart.
- **kg asked to read context/relate_docs/changelog.md**, which is a symlink outside the project folder. Only you can grant that, so I declined the prompt. If kg needs a fact from it, it goes here.
- **Licence for our code (Fri 08:46 ET).** The repo has no LICENSE file. A public repo without one leaves everything all rights reserved, so judges and others could read the code but not reuse it. I recommend MIT (short, common for hackathon code, compatible with every third-party licence we ship: Apache-2.0 for relate-wasm, MIT for Lenis, OFL for the fonts). Note: pyproject.toml already says Apache-2.0 for our code (set early, never decided). Apache-2.0 is also a good choice, since it is Relate's own licence and adds a patent grant; MIT is shorter. Either works: tell us which and the name for the copyright line, and kg adds LICENSE and makes pyproject match. Third-party notices are being written either way.
- **Cerebras spend (Fri 08:02 ET):** thank you for checking. Your console at 07:59 ET showed $10.60 left after 4.2M tokens and 781 calls. The $5.00 stop is lifted (amendment 5). New hard stop: $8.60 of new spend at list price from that reading, so at least $2.00 of the balance is never touched, and any billing error stops everything with no retry. The primary set finishes all 270 runs (about $1.70 more). The second model, gpt-oss-120b at k=1, runs only if its measured cost per run fits under the same stop with room to spare.
- **Eval plan (Fri 01:00 ET, with Hotragn's Cerebras key).** Thank you for the key. It is in .env, which git ignores, and safe_push now also scans .env values before every push. The question set was frozen before any test run (3b0af13, Fri 00:34 ET: 90 test questions, keys computed twice with 0 mismatches, store v2 hash recorded, eval/PREREGISTRATION.md). Steps, in order:
  1. Response cache first: every model call is keyed by a hash of provider, model, messages, tools and settings, and checked on disk before calling, so nothing is ever sent twice. Calls are paced to the per-second limits, and every call's tokens go in eval/spend.csv.
  2. Pilot: 4 dev questions on all three agents (code sandbox, Relate's MCP server, typed tools), on cerebras/qwen-3.8-27b, checked against the free quota before going on.
  3. The frozen run, once: 90 test questions x 3 agents x 1 run on qwen-3.8-27b, the pre-registered primary model (the switch from Groq to Cerebras is written into the pre-registration). A dated amendment before it records the output-token setting change and the one aborted Groq tape. Since we run once, the pre-registered pass^3 reliability rule is not tested, and results.md will say so.
  4. Only if it stays on free quota: gpt-oss-120b on the same set, k=1, as a second model, with its own dated amendment before it starts, reported apart from the primary.
  5. docs/results.md, the page's results and recorded runs, whatever the numbers show.
  Earlier survey (team/out/ml_capacity.md): Groq free carries about 5 questions a day, Gemini free 20 requests a day per model, GitHub Models is retired, Mistral has no free API. Cerebras's trial needs a payment method (research, claims row 82).
- Local model (HANDOFF Tier 1, and free eval capacity with no rate limit): the CTO downloaded the official Ollama v0.40.21 Linux release from GitHub to ~/opt/ollama (sha256 cd138f8e...064d7b, matches the release's sha256sum.txt). Claude Code's permission check refused to start it, as it did for ml's llama.cpp. If you want it, run `! ~/opt/ollama/bin/ollama serve` in a spare terminal (or add a Bash permission rule for it), and ml will pull a small Qwen model and measure it. Without it, Tier 1 in the README is the MCP server plus your own agent. The eval ran on Cerebras within the spend stop.
- The VM keeps pausing for hours (Thu 10:55 to 13:55, Thu 16:45 to 19:58, Fri 02:07 to 06:39, 08:52 to 10:17 and 10:20 to 13:32 ET). Every session stops while it is paused, and the overnight eval will too. If you can keep this machine awake until Friday evening, that protects the eval run and the final checks.
- At package time (target Fri 17:00 ET) we will ask you to approve two public steps: making the repo public, and publishing the static site for the demo link. Nothing public happens before that.
- The demo video waits for your go, and will show only the real product and real results.

## Submission checklist (Hotragn, Fri 01:00 ET)
| # | Item | Where it stands |
|---|---|---|
| 1 | Public repo link, topics relate and relate-neo4j-hackathon | Repo stays PRIVATE until you say so. Topics are added (you). safe_push checks privacy before every push. |
| 2 | Title, what it does, why it is useful | README first screen and "The decision it helps"; Devpost draft (research). |
| 3 | Setup naming Relate 1.6.0 | README "Try it": `make relate` installs Relate 1.6.0 with its signature checks (kg building it now), then `make setup`, `make demo`. |
| 4 | Working demo link, no login or payment, screenshots | The page runs fully in the browser with no key. A hosted link needs your approval to publish (GitHub Pages, manual workflow, kg). Screenshots in docs/img. Video waits for your go. |
| 5 | Relate capabilities, third-party tools, AI tools, significant AI use | README "What we used" and "AI use"; Devpost draft. |
| 6 | Prior work note | README "Prior work". |
| 7 | No keys committed; provider, model and where the key goes; key feature shown in the demo | safe_push scans .env and env values before every push. README "Running the agents with your own model key" and .env.example. The agent runs are shown on the page as recorded runs that replay with hash checks. |

## Name: RxTwin
- Product name **RxTwin** (code, CLI and packages: `rxtwin`; repo github.com/Hotragn/rxtwin, private). Tagline: "Different company. Same plant."
- Why: it says what the product finds. Two prescription products sold under different companies' names can be twins made in one plant. Six letters, easy to say, not a common word.
- Clash check, run Thu 06:30 ET: 0 GitHub repositories named rxtwin, free on npm and PyPI, 0 mentions in the 330 gallery entries, and a web search for "RxTwin" found no product or company. Runner-up "Dunsight" was also free but reads like "gunsight". Known small risk: developers may think of ReactiveX (RxJS). The tagline settles it.
- Look (full spec in web/IDENTITY.md, reviewed by the CTO): the identity borrows from an IV bag label and the pen a buyer uses to circle the factory line on it.
  - Wordmark: "RxTwin" in Public Sans ExtraBold with a thin pen-red line under it that forks in two under "Twin" (two products, one line back to the plant). Favicon is the same mark at 32 px. No pills, molecules, gradients, glow or emoji.
  - Palette, one job per colour: Label Stock #F6F4EE (paper), Docket Ink #17191C (text and borders), Ledger Rule #C9C1AF (hairlines), Pen Red #B42318 (SAME_PLANT and the hand-drawn circle), Stamp Violet #5B3A86 (SAME_REGISTRANT), Floor Green #33594A (NO_SHARED_SOURCE and "hash matches"), Shortage Amber #F2B833 (UNKNOWN and sample mode).
  - Type: Public Sans for interface and reading text, IBM Plex Mono for codes, DUNS numbers and hashes.
  - Every text and background pair passes WCAG AA (tests/web/test_contrast.py). Colour is never the only signal: each verdict also has its own glyph and prints its code.

## Decision: the Fenwal opening stays, with its history on screen
- Research found (sources in docs/sources.md): Fenwal was Baxter's blood business until Feb 28 2007 (Baxter FY2007 annual report, Note 3), and Fresenius Kabi has owned it since Dec 14 2012. So "different company" is true on the event date, but the link is not a secret.
- The opening says it plainly: the brand on the box changed twice, and the label's factory line still names Baxter North Cove. We sell the check an agent can run at the moment of choice, not a hidden discovery. Rocky Mount stays the second case, pending research's check of its other labelers' history.

## Done
- Pushing works again (Fri 01:20 ET): the gh login now has the workflow scope, and every local commit is on the private remote. CI runs on GitHub Actions in the private repo; the static deploy workflow runs only by hand and waits for your approval.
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
