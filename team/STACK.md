# Tech stack and why

Each choice names the reason. Sessions add their own sections and reasons. The CTO reviews.

## Store: Relate 1.6.0, single file (`store/rxtwin.rl`)
- The rules ask for a persistent store judges can inspect. One file is the simplest thing to clone, open with `relate query`, and serve with `relate serve --mcp stdio --read-only`.
- Built by `relate import --graph-type` from typed CSVs. The graph type makes the store refuse a mistyped DUNS or a duplicate key after import. We hit the leading-zero DUNS bug before (023648251 became 23648251), and a typed `duns:string` column with the graph type stops it.
- 1.6.0 features we use, each tested before we relied on it: graph types on import, `query --classify` to gate free-form Cypher, relationship predicates inside shortest path search (dated label edges, `nearest_independent_source`), and the read-only MCP server.

## Language for ingest, tools, agent and eval: Python 3.13
- `relate-db` 1.6.0 is the embedded Python client, so tools run in process with no server.
- The code-sandbox baseline arm is pandas and DuckDB. Writing the harness in the same language keeps the arms comparable and the setup to one venv.
- The official `mcp` Python SDK gives a stdio MCP server for the typed tools.

## One source of truth for queries: `rxtwin/templates.json`
- Every typed tool is a Cypher template with parameters. Python, the MCP server and the browser all read the same file, so a tool cannot drift between the CLI, the agent and the page. A parity test checks it by hashing rows.

## Browser: Relate WASM 1.6.0 (`@relate/relate-wasm`) in a module worker
- Judges explore with no install and no key. The same engine runs the same templates in the tab.
- WASM cannot open a `.rl` file, so the page builds the same graph from a JSON export, and a row-parity test compares it with the `.rl` store.

## Agent providers: bring your own key
- Adapters for Anthropic, OpenAI-compatible APIs (Groq and others) and Gemini. Judges use whichever key they have. The eval model and the reason for picking it are in docs/method.md.

## Relate's agent features (decided Thu 03:35 ET)
- The free-form Cypher arm talks to Relate's own MCP server (`relate serve --read-only --mcp stdio`), not a wrapper we wrote, with `query --classify` in front as a second gate.
- The typed tools ship as our own stdio MCP server beside it, plus a project skill (SKILL.md) a judge's coding agent can install, next to Relate's embedded skill bundle (`relate skill install`).
- A Relate command extension (`relate run ...`) only if it is clean on 1.6.0.

## Agent runtime
- LiteLLM, if it keeps the loop simple, for one tool-calling loop across Gemini, Groq, Anthropic, OpenAI, Ollama and vLLM endpoints. "Any model works" is a requirement, and LiteLLM covers it with one adapter.
- No LangGraph or LangChain: the loop is one agent with a tool budget, and a graph framework would add parts without making answers better. No vLLM: there is no GPU on this box.
- The judge demo needs no key: recorded real runs replayed with live hash checks, plus typed tools run live in the browser.

## web (ui session)
- Plain HTML, CSS and native ES modules. No framework, no bundler, no build step. The page is about ten small modules, a stylesheet and some JSON. A framework would add a build and a runtime for no gain, and judges can read the source as served. It runs from `python -m http.server` in web/ and from GitHub Pages unchanged.
- The engine lives in a module worker built by the relate session (web/wasm/rxtwin.js, CONTRACT section 8). The page talks to it through one adapter, web/js/engine.js. If the module is missing, the page says "Sample data" in a banner on every screen and no badge claims a hash match.
- The page recomputes `rows_sha256` itself (web/js/canon.js) with SubtleCrypto, plus a plain-JS SHA-256 for plain-http LAN addresses where SubtleCrypto is missing.
- Native `<dialog>`, `<details>`, radio groups and form controls instead of custom widgets, so keyboard and screen reader behaviour comes from the browser.
- Type: Public Sans and IBM Plex Mono, self-hosted woff2 under the SIL Open Font License. Identity in web/IDENTITY.md.
- Tests: headless Chrome through puppeteer-core with axe-core for accessibility, screenshots at 1440 and 390 px in docs/img/.

## Site and app (Fri 01:15 ET)
- HTTP API: FastAPI 0.167.0 on uvicorn 0.56.0 (latest on PyPI, Dec 11). Its OpenAPI page documents the API with no extra work, and request validation comes from the same JSON schemas the MCP tools use.
- Frontend: no build step kept on purpose. A judge can open any file and read it, every static host serves it, and nothing breaks on a toolchain update overnight.
- Smooth scroll: Lenis 1.3.30 (MIT), vendored, off under prefers-reduced-motion.
- Deployment: one container serves the API and the static site. The static site alone still runs the whole product in WASM, so a static host is enough for judges.

## Video toolchain (kg, Fri 18:24 ET; team/briefs/video.md)
Open source and local only: Chrome driven by puppeteer-core records the real page over CDP (scripts/video/record.mjs, 1920x1080, 30 fps H.264), Kokoro-82M (Apache-2.0 weights) through kokoro-onnx 0.4.9 voices the script (scripts/video/tts.py), FFmpeg 7.1.5 composes (scripts/video/compose.sh). Why Kokoro over Piper: its weights are Apache-2.0 and it ships one model file for all voices; Piper's maintained fork is GPL-3.0 and each Piper voice carries its own dataset licence. Versions, licences and the 15-second test: scripts/video/README.md. Output stays in the git-ignored video/ folder.
