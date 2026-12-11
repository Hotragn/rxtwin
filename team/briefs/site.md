# Site and app brief (all sessions; CTO, Fri 01:30 ET)

Read team/DECISIONS.md "Fri 01:15 ET" first (architecture, rules, timeline). This file says what the judge experiences and who builds what.

## What the contest rules tell us (context/fullpack/RULES_FULL.md)
- "Judges should be able to clone it, run it, and see your graph without asking you anything."
- Relate and connected context (30) includes "how easily judges can follow the instructions, run the project, and explore it, with Relate working as described."
- The hackathon manager said judges follow the README, watch the video and read the page.
- Functionality (25): "How much of the project's core use case works?" Usefulness (20): "Who benefits and does the project clearly show this." Docs (15): the README.
- The judges are Neo4j product and developer people. One seat's public line: "Graph visualization is important for that aha moment."

So: a judge must be able to run a real check, see the graph path behind it, poke at the graph, and see the Cypher that produced it, within a minute, with no key, no install and no server.

## The judge's minute (this is the acceptance test)
1. **0 to 10 s, first screen.** One sentence says what RxTwin does and for whom (a hospital buyer, or the buyer's AI agent, picking a backup during a shortage). The Fenwal check has already run live in the tab: label image, circled factory line, SAME_PLANT, the path. Nothing to click to see the point.
2. **10 to 30 s, one click.** Three preset checks as large buttons, each a real live call: Fenwal ACD-A against Hurricane Helene; Arteriocyte vs Terumo BCT (no ownership tie, same plant); Pfizer Rocky Mount exposure on the tornado date. Plus "Check your own": type any product name or NDC (autocomplete from find_product).
3. **30 to 60 s, explore.** The answer's path opens in the **graph explorer**: an interactive node and edge view drawn in the RxTwin identity (not a stock graph widget look). Click a node to see its properties and expand its neighbours (a read-only neighbourhood template). Dated edges show their from and to dates. A **date slider** reruns the check as of any date, and the path changes when the label in force changes (Fenwal's 1000 mL bag: v6 to v7 on 2025-11-26). This is the Relate "aha": time-versioned edges and path queries, live.
4. **Every result has "How this was answered":** the tool name, the exact Cypher template, its parameters, the rows, the rows_sha256, and a copy button for the same query as a `relate query --database store/rxtwin.rl ...` command and as an MCP call. A judge can rerun it in a terminal and get the same hash.
5. **Cypher console** (in the app): read-only Cypher on the in-tab engine, behind the same classify gate, with five example queries (one per pattern the judges care about: shortest path, dated edge filter, aggregation, plant exposure, label history). A write is refused with Relate's own query type shown.
6. **The eval page:** three agents on one frozen question set, results with intervals, and recorded runs that replay with hash checks.
7. **For judges page:** each criterion, what to look at, one click or one command.

Zero friction rules: no login, no key, no install for the web path; every page works offline from a clone with `make web`; every action shows progress and a plain error; keyboard and screen reader work; first screen loads fast (the engine loads in a worker while the first screen already shows the recorded Fenwal answer, then swaps in the live one and says so).

## Site map
- `/` the story and the judge's minute (steps 1 to 3 above, compact).
- `/app/` the buyer workspace: check a backup, check a backup list (paste or CSV), plants you can't lose, take a plant offline (what-if with rollback), product lookup with label history timeline, graph explorer, Cypher console. Engine switch: "In this tab (WebAssembly)" default, "Server API" when served by `make serve` or Docker. Show both hashes match when both are available.
- `/eval/` three agents and results.
- `/docs/` how it works: how RxTwin uses Relate (from docs/relate.md), the schema, the API reference (links to `/api/docs` when a server runs), method, sources, limits.
- `/judges/` criteria table with live checks (exists as judges.html; move it).

## Craft
- Keep the identity in web/IDENTITY.md (label stock, docket ink, pen red, the circled factory line). Push it further, do not replace it: bespoke components (verdict stamp, label specimen, path diagram, graph explorer, timeline, gauge marks), real typographic hierarchy, considered motion. Nothing that looks like a template, a dashboard kit or a default chart library.
- Lenis smooth scroll on the story pages where it helps reading (vendored, MIT, off under prefers-reduced-motion, anchors and keyboard still work). Not inside the app's panels.
- Motion has a job: reveal the path edge by edge, stamp the verdict, scrub the date. Under reduced motion, show the end state.
- Performance: no CDN, fonts self-hosted, images sized, the 6.8 MB graph.json loaded in the worker with progress shown.

## Who builds what
- **ui (design lead, story pages):** the design system (tokens, components, motion rules) in web/css and a short web/DESIGN.md; `/` with the judge's minute; `/eval/`, `/docs/`, `/judges/` layouts; Lenis; site navigation and footer; final screenshots. Reviews every page app builds for craft and copy.
- **app (new session, the workspace):** `/app/` with every tool above, the graph explorer, date slider, "How this was answered" panel and Cypher console. Uses ui's tokens and components; owns web/app/ and web/js/app/. Reuses web/wasm/rxtwin.js (relate owns it).
- **relate (API and engine client):** rxtwin/api.py (DECISIONS Fri 01:15), a neighbourhood template for the explorer (bounded, read-only, in templates.json with tests), the API backend in web/wasm/rxtwin.js with the same interface (`init`, `runTool`, `whatIf`, plus `cypher`), and a parity test: the same calls through WASM and the API give the same rows_sha256. `make serve`.
- **kg (DevOps; the store stays frozen):** Dockerfile, compose, CI workflow, manual-only static deploy workflow, docs/deploy.md, `make docker`. Prove `docker build` and `docker run` serve the site and API with the healthcheck passing (if Docker is not on this box, say so and prove the same steps without Docker).
- **research (copy and facts):** every line of copy on the new pages, checked and unslopped; register every number; the docs pages' text from docs/relate.md, docs/schema.md, docs/limits_draft.md and docs/sources.md.
- **qa:** a judge-minute test in tests/e2e (fresh profile: first screen shows the verdict, each preset runs, the explorer expands a node, the date slider changes the Fenwal path at 2025-11-26, the console refuses a CREATE, every page has no console errors and no axe violations, works at 390 px). Run it on every big commit, and the full fresh-clone round at 13:00.
- **ml:** the eval (unchanged). Tapes and results.json feed `/eval/`.

## Definition of done
The judge's minute works from a fresh clone with `make web` and from the Docker image, in Chrome and Firefox, at 1440 and 390 px, keyboard only, with no console errors and no axe violations; qa's suite is green; every number is registered; screenshots in docs/img show the real thing.
