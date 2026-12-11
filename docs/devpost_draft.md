# RxTwin: Devpost story (draft)

<!-- Draft by research, updated Fri Dec 11 for Hotragn's submission checklist (STATUS) and docs/STYLE.md. Not posted anywhere. Every fact is a checked row in docs/claims.md or an entry in docs/numbers.json; `make numbers` checks every number in this file. Eval numbers stay TODO until ml publishes docs/results.md. Lines marked TODO become true only when the named step lands: do not post them before. -->

**Title:** RxTwin

**Tagline:** Different company. Same plant.

## What it does, and why it is useful

When a drug plant goes down, a hospital buyer has hours to line up a backup, and the obvious move is the same drug from a different company. That only helps if the other company's product is not made in the same plant. RxTwin checks exactly that. It joins FDA labels, the plants they name and FDA's registration list into one Relate graph, and gives the buyer, or the buyer's AI agent, tools that answer with a verdict and the graph path behind it:

- `SAME_PLANT`: both labels name the same plant. If one goes down, so does the other.
- `SAME_REGISTRANT`: different plants, registered to the same firm.
- `NO_SHARED_SOURCE`: both labels name a plant, and they share neither a plant nor a registrant.
- `UNKNOWN`: a label names no plant. RxTwin does not guess.

The verdict comes from a fixed Cypher query, never from a model. Each answer carries its path and a SHA-256 hash of its rows, so anyone can run it again and compare.

## Inspiration

In late September 2024, Hurricane Helene flooded Baxter's North Cove plant in Marion, North Carolina. In Baxter's words, "Opened in 1972, North Cove is Baxter's largest manufacturing facility".

Fenwal sells ACD-A (NDC 0942-0641), an anticoagulant solution for apheresis machines. On the day the storm hit, the printed label on Fenwal's 1000 mL bag read "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". That names the company, not the plant. The label's structured data named the plant: DUNS 059140764, which FDA's registration list puts at 65 Pitts Station Rd, Marion, North Carolina. On October 18, 2024, Fresenius Kabi Canada told its customers that its ACD-A "is manufactured at the Baxter North Cove facility located in Marion, NC", with an estimated stockout date of October 21.

Fenwal was Baxter's blood business until 2007, and Fresenius Kabi has owned it since 2012. The link is on the record. The question is whether the buyer, or the buyer's agent, can see it at the moment they pick a backup.

## How it works

Asked about Fenwal's ACD-A against Hurricane Helene, RxTwin answers `SAME_PLANT` for 2024-09-26. The path runs from the product, through the `MADE_AT` edge of the label in force that day, to the plant the hurricane hit. Fenwal is not alone: on that date, the labels in force for 93 products from 4 labelers named North Cove as their plant.

Two more cases from the store:

- **Two companies, one plant.** Arteriocyte's ACD-A (43203-852) and Terumo BCT's own ACD-A (14537-820) are sold by two companies, and both labels name Terumo BCT's plant, DUNS 233649834.
- **One plant, many products.** A tornado hit Pfizer's plant in Rocky Mount, North Carolina, on July 19, 2023. On that date, the labels in force for 128 products from 4 labelers named that plant.

The page runs the same tools in the browser on Relate compiled to WebAssembly, with no key and no server. The buyer can check a backup list, find the plants a formulary cannot lose, and take a plant offline: the page opens a transaction, adds the outage, reruns the checks, shows what breaks, and rolls the transaction back.

## Try it

<!-- TODO Hotragn: paste the hosted page link here once you approve publishing it (GitHub Pages is not enabled yet). Until then this line has no link. -->

**Demo:** TODO (Hotragn: hosted page link). It opens with no login, no key and no payment, and runs Relate 1.6.0 in your browser tab.

**Screenshots:** `docs/img/first-screen-1440.png` (the first screen: the Fenwal label in force on September 26, 2024, its plant line circled, and the `SAME_PLANT` verdict), `docs/img/first-screen-390.png` (the same on a phone), `docs/img/fenwal-path.svg` (the path), `docs/img/schema.svg` (the graph).

**Setup from a clone.** RxTwin is pinned to Relate 1.6.0. You need git, make, curl, ssh-keygen, Python 3.10 or newer, and Relate 1.6.0:

```bash
make relate     # installs Relate 1.6.0 exactly, after checking its release signature
make setup      # Python venv and pinned packages, including relate-db 1.6.0
make demo       # the Fenwal verdict and its path, from store/rxtwin.rl
make web        # the page at http://localhost:8000
```

## How we built it

- **Data.** The openFDA NDC file sets the scope: prescription injectables, extracorporeal solutions such as ACD-A, and irrigation solutions. The plants each DailyMed label lists give the plant for each product, and DailyMed's version history dates it. FDA's registration list gives each DUNS an address and a registered firm.
- **The graph.** One Relate 1.6.0 store in one file, `store/rxtwin.rl`: `Labeler`, `Product`, `Drug`, `Site`, `Registrant`, `Event` and `Source` nodes. Each `MADE_AT` edge carries the set id, the label version and the dates that version was in force, so a question can be asked as of any date.
- **The tools.** Every query lives in one file, `rxtwin/templates.json`, and the Python tools, the MCP server and the browser all run those templates. `nearest_independent_source` is an `ALL SHORTEST` path search with the dated `MADE_AT` predicate inside the pattern, so it walks to the nearest product whose label in force names a plant outside the outage.
- **Agent access.** The typed tools are an MCP server (`python -m rxtwin serve-mcp`). Relate's own MCP server (`relate serve --read-only --mcp stdio`) gives an agent free-form Cypher. My gate classifies every statement with Relate's `classify` and runs only reads.
- **Checking my own work.** Every outside fact is in `docs/sources.md` with its URL, the exact quote and a SHA-256 of the file, and `research/recheck.py` fetches each source again and checks the quotes. `make numbers` recomputes every number I print from the store, the data files or its quoted source, and fails if a page no longer matches.

### Relate 1.6.0 capabilities I use

- The single-file store, committed, so a judge opens, queries and serves the exact graph I used.
- `relate import --graph-type`: typed columns keep DUNS numbers as 9-digit text and stop the build on a duplicate key.
- `ALL SHORTEST` with predicates inside the pattern, applied during the search.
- Relate's classify (`Connection.classify` in Python, `classify` in WebAssembly, the same check as `relate query --classify`) as the read-only gate, with statement timeouts.
- `relate serve --read-only --mcp stdio`, Relate's own MCP server, as the free-form Cypher tool.
- `relate skill install`: Relate's Cypher guide, given to the eval's free-form Cypher agent.
- `relate-db` for Python, and `@relate/relate-wasm` in the browser, including `begin()` and `rollback()`.

## Running the agents with your own key

Everything above runs with no key. Only the comparison of three agents calls a model.

- **Provider and model:** the frozen run used the open-weight model `qwen-3.8-27b` on Cerebras (`cerebras/qwen-3.8-27b`, called through LiteLLM). The same model is on Groq (`qwen/qwen3.8-27b`). Gemini, OpenRouter, NVIDIA NIM and any OpenAI-compatible server also work. `.env.example` lists each with its model id.
- **Where the key goes:** copy `.env.example` to `.env` and fill in one key, for example `CEREBRAS_API_KEY=...`. Git ignores `.env`, and the values are never printed. Then `make eval-check` runs a 10-question check of the three agents and scores it.
- **In the demo, with no key:** the 270 recorded runs behind the results are in the repo (eval/runs), and `python -m eval.report` recomputes every number from them. The page plays back the recorded runs of the opening question, and `make replay` reruns their tool calls against the store and checks each hash.

## Three agents, one question set

I asked one model, `qwen-3.8-27b` on Cerebras, the same 90 test questions three ways: a code sandbox (pandas and DuckDB over the same tables), Relate's MCP server with free-form Cypher, and my nine typed tools. The questions, answer keys, prompts, tools and decision rules were frozen and hashed before the first test run. Each question ran once on each agent, and all 270 runs finished.

| Agent | Correct | 95% interval | Confidently wrong |
|---|---|---|---|
| Code sandbox | 84 of 90 (93.3%) | 86.2% to 96.9% | 1 |
| Relate MCP with free-form Cypher | 82 of 90 (91.1%) | 83.4% to 95.4% | 0 |
| Typed tools | 73 of 90 (81.1%) | 71.8% to 87.9% | 0 |

Under the rule I wrote before the run, Relate MCP against the code sandbox is a tie (-2.2 points, interval -9.0 to +3.6). The typed tools against the code sandbox read "Sandbox wins" (-12.2 points, interval -26.7 to -1.1). That upper end is close to 0, and 8 of 200 other bootstrap seeds would have called it a tie, but the rule fixed the seed in advance.

Most of the gap is the 8 store-wide count questions, the one pattern the pre-registration said the sandbox should win. No typed tool counts over the whole store, so the typed tools got none of them. Two letter questions were lost to the 10-call tool budget. On the 62 questions about backup verdicts, the nearest independent source, plant exposure, the label in force on a date and abstention, the typed tools got all 62 and the code sandbox 61. That split is a description, not a test we planned. We changed no tool, prompt or question after seeing the answers. The full write-up, with every miss explained, is docs/results.md.

## Challenges we ran into

- **Two bags, one NDC.** NDC 0942-0641 covers a 1000 mL bag and a 500 mL bag, each with its own label. On the day of the hurricane, the 1000 mL label printed the Deerfield address and the 500 mL label printed the Marion address. Both name DUNS 059140764 in their structured data. We now say which bag every time.
- **A shortest-path predicate in Relate 1.6.0.** Inside a shortest-path pattern, a node predicate that holds a subquery with its own `WHERE` is applied after `ALL SHORTEST` has picked its paths, not during the search as the docs' path selector table says. The search returned nothing instead of the next nearest product. Our templates now work out the blocked products first and test them with a plain list check, which Relate applies during the search. A test pins both behaviours, and `docs/upstream/` has a 25-line repro and a draft issue.
- **Which date is a label's date.** Version 7 of the 1000 mL label has an effective date of November 25, 2025 in the label file, DailyMed published it on November 26, 2025, and its own print reads "LABEL ISSUE DATE 07/2023". The store dates each version from DailyMed's published date, and the page shows both dates.

## Accomplishments

<!-- Devpost's field for this section is "Accomplishments that we're proud of". Keep the text to facts. -->

- The opening answer is a path a judge can rerun three ways: `make demo` in Python, the MCP server from an agent, and the page in a browser tab. All three return the same row hash.
- Every quote I rely on was fetched, hashed and checked word for word, and one command runs the checks again.
- The gaps are measured and written down: on store v2, 4,080 of 8,809 in-scope injectable products (46.3%) have a label in force today that names no plant that makes the product.

## What we learned

- A code sandbox is hard to beat on questions about a whole table. My typed tools answer one product, drug or plant at a time, and an agent with only those tools could not count across the store.
- The label already tells you the plant, but in its structured data, not always in its print.
- Many labels do not tell you at all. Of the 8,809 injectable products with a label in force today, 979 name a plant that packs or labels the product but none that makes it.
- One shared plant is enough for `SAME_PLANT`. 602 of the 4,729 products that name a plant name more than one, and a label does not say how supply splits between them.

## What's next

- Give one agent both the typed tools and Relate's read-only MCP server, and test that pairing on a new question set written and frozen before any run. The frozen set stays as it is: reusing it after seeing its answers would not be a fair test.
- Count the plants that make the active ingredient (the label's "API manufacture" operation), which the verdicts leave out today.
- Treat "positron emission tomography drug production" as making the product for PET drugs. The current rule leaves 53 of them `UNKNOWN`.
- Rebuild the store from each new openFDA and DailyMed release, so the buyer's check uses that week's labels.

## Prior work

All code was written for this hackathon during the contest period; the first commit is from December 10, 2026. It builds on the open-source packages, fonts and public data listed under Built with, each under its own licence.

## AI use

The running product needs no model and no key: the demo, the MCP server and the page all run fixed Cypher on Relate. The code, tests and write-up were built with Claude Code (Claude Opus 5.5), run as several separate sessions with one job each (data, Relate, agent and eval, page, research, QA). The comparison of three agents calls the model named above.

## Credits

ProPublica's Rx Inspector matched more than 39,250 generic drug products to a manufacturing plant, using FDA's registration list, which carries an FDA establishment identifier and a DUNS number for each site ([methodology](https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology)). Galdin (2023, "Resilience of Global Supply Chains and Generic Drug Shortages", Princeton job market paper, no DOI) mapped injectables to plants and shortages. Gallery entry #131 Same Batch walks the same upstream-source path pattern on FDA data. #97 No Substitute asks whether a substitute exists; RxTwin asks which plant it shares. That the same plant sits behind different labelers is not my discovery. What RxTwin adds is the check, run by an agent at the moment a buyer picks a backup, with the evidence attached.

## Built with

Relate 1.6.0 (CLI, `relate-db` for Python, `@relate/relate-wasm` in the browser), Cypher, Model Context Protocol (the `mcp` Python SDK), Python, pandas and DuckDB (the code-sandbox agent in the eval), LiteLLM (model calls in the eval), lxml, requests, pytest, plain HTML, CSS and JavaScript modules, Public Sans and IBM Plex Mono, puppeteer-core and axe-core (page tests), openFDA, DailyMed, FDA's drug establishment registration list, NLM RxClass, FastAPI and uvicorn (the HTTP API, `requirements-api.txt`), Lenis 1.3.30 (smooth scrolling on the story pages, MIT, vendored in `web/vendor/lenis`), Cerebras (`qwen-3.8-27b`, the eval's primary model, and `gpt-oss-120b`, the second model), Claude Code.
