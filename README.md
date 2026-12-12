# RxTwin

**Different company. Same plant.**

When a drug plant goes down, hospital buyers switch to the same drug from a different company. Often that backup comes from the same plant, because many companies sell products made in one shared plant, and the box does not say so. RxTwin makes that visible across the whole US injectable market. It joins FDA labels (DailyMed), FDA's establishment registration list and FDA's drug shortage list into one [Relate](https://relatedb.ai) graph, and gives a buyer, or the buyer's AI agent, tools that answer "does this backup share a plant with what I buy now?" with a verdict and the graph path behind it. Every number below can be recomputed from the graph, in your browser or from the command line.

**[Live page](https://hotragn.github.io/rxtwin/)** · **[Quickstart](#quickstart)** · **[How it works](#how-it-works-end-to-end)** · **[Results](#results)** · **[For judges](#for-judges)** · **[Docs](#docs)**

![The RxTwin home page: two labels from different labelers that both say made at plant 1, joined to one plant, and the status line showing Relate 1.6.0 running in the tab with 11,860 nodes and 38,303 relationships](docs/img/first-screen-1440.png)

Relate 1.6.0, pinned. Mode: single file. The graph is one file, `store/rxtwin.rl`, committed in this repo.

**At a glance**

| | |
|---|---|
| What I built | A check a buyer, or the buyer's AI agent, runs before switching to a backup drug: does the backup's label name the same plant as the product it replaces, on that date? Four ways in: the browser, the CLI, an HTTP API and MCP. |
| Why Relate | The question is a dated path (product, label version, plant, registrant), and Relate keeps that whole graph in one file that runs the same in Python, behind MCP and, compiled to WebAssembly, in your browser tab with no server. Its classify check lets an agent run its own read-only Cypher safely. [More](#why-relate) |
| What I measured | How often the shared plant problem occurs across the whole FDA graph ([the problem, at scale](#the-problem-at-scale)); three AI agents on 90 frozen questions, scored against keys computed before any run ([Results](#results)); and query speed, cost and reliability ([Engineering metrics](#engineering-metrics)). |
| Why it matters | A backup that shares the failed plant fails with it. A buyer's agent that calls such a backup independent sends the hospital into the same outage, so the eval counts those answers on their own, and every answer carries its path and a row hash anyone can recheck. |

## The problem, at scale

On December 10, 2026, the labels in force for 4,743 injectable and irrigation products name the plant that makes them. 4,229 of those products (89.2%) are made at a plant that also makes products for another labeler. Of 414 plants named, 198 make products for two or more labelers. The busiest, Gland Pharma's plant at DUNS 918601238, makes 243 products for 28 labelers.

The same holds drug by drug. Of the 430 drugs sold by two or more labelers, 184 have two labelers whose labels name the same plant. Of the 57 drugs in the store that FDA lists as in shortage (openFDA's drug shortage file, December 9, 2026), 23 have two labelers sharing a plant. For 8 more, every label that names a plant names the same one; 6 of those 8 drugs have only one labeler.

These counts cover only labels that name a plant. Many labels name none (see [Limits](#limits)), so the true overlap is unknown, not zero. The page computes the first numbers live in your browser with Relate WebAssembly (the `shared_plant_scale` query) and shows its row hash. From the command line, `.venv/bin/python store/scale_json.py /tmp/scale.json` runs the same query on the store and checks it against a plain-Python count over `data/csv`, and `.venv/bin/python -m research.scale --on-date 2026-12-10` is a third count, written separately, that includes the per-drug numbers.


Two real disruptions show what that means for a buyer. Both plants are in the graph, and both answers come from the labels in force on the day:

| | Hurricane Helene, Baxter North Cove | Tornado, Pfizer Rocky Mount |
|---|---|---|
| Date | September 26, 2024 | July 19, 2023 |
| Where | Marion, North Carolina (DUNS 059140764) | Rocky Mount, North Carolina (DUNS 093132819) |
| Products whose label in force named the plant | 93 | 128 |
| Labelers selling them | 4 | 4 |
| Recompute | `python -m rxtwin exposure 059140764 --date 2024-09-26` | `python -m rxtwin exposure 093132819 --date 2023-07-19` |

At Rocky Mount the 128 products came from Hospira (119), ICU Medical (7), Omeros (1) and Rayner (1). Of the 54 drugs whose labels named the plant that day, 2 were sold by two of those labelers from it: sodium chloride injection (Hospira and ICU Medical) and ketorolac with phenylephrine (Omeros and Rayner). For those, switching labeler did not leave the plant: `python -m rxtwin check 62225-600 --against 82604-600 --date 2023-07-19` answers `SAME_PLANT`. At North Cove, one of the products was Fenwal's ACD-A, sold under a name that had not been Baxter's since 2007; the worked example below follows it step by step.

**Check any drug or plant yourself.** On the [page](#try-it), type a drug, an NDC, a plant name or a DUNS. From the command line, `python -m rxtwin find "<drug or labeler>"` finds products, `python -m rxtwin who <NDC>` lists the plants a product's label names, and `python -m rxtwin exposure <DUNS>` lists every product whose label names a plant, with a count of products and labelers.

## What it answers

Give RxTwin two products, or a product and an event such as a hurricane, and a date. It answers with one of four verdicts:

| Verdict | Meaning |
|---|---|
| `SAME_PLANT` | Both labels name the same plant. If one goes down, so does the other. |
| `SAME_REGISTRANT` | Different plants, registered to the same firm. |
| `NO_SHARED_SOURCE` | Both labels name a plant, and they share neither a plant nor a registrant. |
| `UNKNOWN` | A label names no plant. RxTwin does not guess. |

The verdict comes from a fixed Cypher query, never from a model. Each answer carries the graph path behind it and a SHA-256 hash of its rows, so anyone can run it again and compare.

## Quickstart

You need git, make, curl, ssh-keygen (the OpenSSH client), Python 3.10 or newer, and Relate 1.6.0.

```bash
git clone https://github.com/Hotragn/rxtwin && cd rxtwin
make relate     # installs Relate 1.6.0 exactly, after checking its release signature
make setup      # Python venv and pinned packages, including relate-db 1.6.0
make demo       # the opening case, from store/rxtwin.rl
```

`make relate` follows Relate's [pinned install steps](https://relatedb.ai/docs/get-started/agent-quickstart/#install-a-pinned-relate): it checks the signature on the release's checksum list, the release named in it, and the binary's SHA-256, and installs nothing if a check fails. Skip it if `relate --version` already prints `Relate v1.6.0`.

`make demo` prints:

```
Verdict: SAME_PLANT
This label names a plant the event hit. If you buy it as a backup, it goes down with that plant.
On date: 2024-09-26
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label 22805f0d-ba58-41ea-b245-19980abcda22 v6, 2022-02-14 to now]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label ab19b011-0a51-4f04-9881-d9fc7cae95ae v6, 2022-02-14 to 2025-11-26]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
rows_sha256: 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204  (check_against_event@e72b7a8d2664)
```

The `python -m rxtwin` commands in this README use the project's virtual environment: run `source .venv/bin/activate` once, or write `.venv/bin/python` instead of `python`.

Then:

```bash
make verify     # rechecks the same path live at openFDA and DailyMed
make test       # the test suite
make web        # the page at http://localhost:8000, with Relate running in the browser
```

No `make`? Each target is one line in the `Makefile`. For example, `make demo` runs `.venv/bin/python -m rxtwin check 0942-0641 --against-event helene-2024`.

## A worked example: Fenwal ACD-A at North Cove

In late September 2024, Hurricane Helene flooded Baxter's North Cove plant in Marion, North Carolina. The storm made landfall late on September 26. In Baxter's own words: "Opened in 1972, North Cove is Baxter's largest manufacturing facility".

Fenwal sells ACD-A (NDC 0942-0641), an anticoagulant solution for apheresis machines. Its label says "FOR USE WITH CYTAPHERESIS DEVICE ONLY". Fenwal was Baxter's blood business until 2007, and Fresenius Kabi has owned it since 2012.

The NDC covers two bags. On the event date, the printed label on the 1000 mL bag (version 6, in force from February 2022 to November 2025) read "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". That names the company, not the plant. The 500 mL bag's label printed the Marion address. Both labels name the plant in their structured data: DUNS 059140764. FDA's registration list puts that DUNS at 65 Pitts Station Rd, Marion, North Carolina, the address of the plant Baxter calls North Cove.

On October 18, 2024, Fresenius Kabi Canada told its customers that its ACD-A "is manufactured at the Baxter North Cove facility located in Marion, NC", with an estimated stockout date of October 21. The US label's product code, 4B7891X, matches the Canadian code C4B7891X after its first letter. That corroborates the link. It does not prove they are the same item.

![The opening answer as a graph path: Fenwal ACD-A, NDC 0942-0641, to the plant at DUNS 059140764, which Hurricane Helene hit, with the SAME_PLANT verdict](docs/img/fenwal-path.svg)

In the `make demo` output above, the two lines are the two bags. The 500 mL bag's label (set 22805f0d) is still in force. The 1000 mL bag's version 6 (set ab19b011) was in force on the event date and was replaced by version 7 on November 26, 2025. Both name the same plant.

**Another case in the store:**

- **Two companies, one plant.** Arteriocyte's ACD-A (43203-852) and Terumo BCT's own ACD-A (14537-820) are sold by two companies, and both labels name Terumo BCT's plant, DUNS 233649834. `python -m rxtwin check 14537-820 --against 43203-852` answers `SAME_PLANT`.

## How it works, end to end

![How RxTwin is built: public sources are ingested into typed CSVs, imported into one Relate store, and queried through one set of Cypher templates from the Python CLI, the MCP server, the HTTP API and the browser](docs/img/architecture.svg)

1. **Ingest.** `make data` fetches the openFDA NDC directory, every in-scope DailyMed label and its version history, FDA's drug establishment registration list and NLM RxClass, and writes typed CSVs to `data/csv/`.
2. **Store.** `make store` runs `relate import --graph-type` on those CSVs and writes `store/rxtwin.rl` in under a second.
3. **Query.** Every question is a Cypher template in one file, `rxtwin/templates.json`. The CLI, the MCP server and the browser all run those same templates and return the same verdict, path and row hash.
4. **Check.** A second implementation in plain Python over the CSVs recomputes the tools' answers: on the final store, 1,500 random backup verdicts, 300 nearest-source searches and 200 plant exposures, with 0 disagreements (`python -m eval.dev.xcheck data/csv store/rxtwin.rl`). Every outside quote is fetched, hashed and checked word for word (`make verify`), and every number in this README is recomputed (`make numbers`).
5. **Agents.** An agent calls the typed tools over MCP, or writes its own read-only Cypher through Relate's MCP server behind a classify gate.
6. **Eval.** The same questions go to three agents (a code sandbox, Relate MCP with free-form Cypher, and the typed tools), frozen and hashed before the first run, and every run is kept as a tape anyone can rescore ([Results](#results)).
7. **Page.** The browser loads Relate compiled to WebAssembly and the exported graph, and runs the same templates in the tab, with no server and no key.

### The graph

![The RxTwin graph model: Labeler, Product, Drug, Site, Registrant, Event and Source nodes and the relationships between them](docs/img/schema.svg)

```
(Labeler)-[:LABELS]->(Product)-[:IS]->(Drug)-[:SUBSTITUTE]-(Drug)
(Product)-[:MADE_AT {from, to, setid, version}]->(Site)-[:REGISTERED_BY]->(Registrant)
(Event)-[:HIT {from}]->(Site)
(Source)-[:ABOUT]->(Event | Site | Product)
```

Each `MADE_AT` edge is one label version naming one plant, with the dates that version was in force. That is what lets every question be asked as of a date. The full schema, with counts, is in [docs/schema.md](docs/schema.md).

### Why Relate

A buyer's question is a path with a date on it: product, the label version in force that day, the plant it names, the firm that registered the plant. Relate fits that shape, and four things followed from using it:

- **The whole graph is one file.** `store/rxtwin.rl` is committed. A judge opens the exact graph I used with one command, and the same file runs in Python, behind the MCP server, behind the HTTP API and, compiled to WebAssembly, in a browser tab.
- **Dates live on the edges.** Each `MADE_AT` edge is one label version with the dates it was in force, so "as of September 26, 2024" is a filter on the path, not a separate table join per question.
- **Search, not just lookup.** "The nearest product that does not share the failed plant" is a filtered `ALL SHORTEST` search, with the date filter applied during the search.
- **Agents can write Cypher safely.** Relate's own classify tells reads from writes before anything runs, which is what let me give an agent free-form Cypher on a shared store.

What it did not do, on my own measurements: it did not make an agent more accurate than a code sandbox on the v1 questions. With free-form Cypher through Relate's MCP server the agent tied the sandbox (82 and 84 of 90), and neither graph agent gave a confidently wrong answer while the sandbox gave one. My typed tools lost on whole-store counts, which they could not do; v2 adds those tools and is scored on new questions ([Results](#results)).

### How it uses Relate

| Relate 1.6.0 feature | What RxTwin does with it |
|---|---|
| Single-file store | `store/rxtwin.rl` is committed, so a judge can open, query and serve the exact graph I used. |
| `relate import --graph-type` | Typed columns: DUNS numbers stay 9-digit text (an untyped column turns 023648251 into 23648251), and a mistyped value or a duplicate key stops the build. |
| `ALL SHORTEST` with predicates inside the pattern | `nearest_independent_source` walks to the closest product whose label in force on a date names a plant outside the outage. The date filter on `MADE_AT` is applied during the search. |
| Relate's classify (`Connection.classify` in Python, `classify` in WebAssembly, the same check as `relate query --classify`) | An agent's own Cypher runs only if Relate classifies it as a read. My tests feed it CREATE, MERGE, FOREACH, LOAD CSV, a writing CALL subquery and DROP, and all are refused. |
| Statement timeouts | A runaway read stops at the time limit. |
| `relate serve --read-only --mcp stdio` | The free-form Cypher tool for agents. |
| `@relate/relate-wasm` with `begin()` and `rollback()` | The page runs every tool in the browser, and takes a plant offline inside a transaction it rolls back. |
| `relate skill install` | Relate's own Cypher guide for agents, given to the eval's free-form Cypher arm. |

[docs/relate.md](docs/relate.md) shows each one with its command, its output and timings.

**One thing I found in 1.6.0.** Inside a shortest-path pattern, a node predicate that holds a subquery with its own `WHERE` (for example `NOT EXISTS { MATCH (q)-[:MADE_AT]->(s) WHERE s.duns IN $avoid }`) is applied after `ALL SHORTEST` has picked its paths, not during the search as the docs' path selector table says. The search then returns nothing instead of the next nearest product. My templates work out the blocked products first and test them with a plain list check (`NOT q.id IN blocked`), which Relate does apply during the search. `tests/test_relate_engine_shortest.py` pins both behaviours, and `docs/upstream/` has a 25-line repro and a draft issue.

## Results

I asked one model the same 90 questions three ways and scored every answer against keys computed before any run. The questions, keys, prompts, tools and decision rules were frozen and hashed first ([eval/PREREGISTRATION.md](eval/PREREGISTRATION.md), commit 3b0af13). Model: `qwen-3.8-27b` on Cerebras, one run per question, 270 of 270 runs finished. Full write-up, with every miss explained: [docs/results.md](docs/results.md).

| Agent | Correct | 95% interval | Confidently wrong |
|---|---|---|---|
| C: code sandbox (pandas and DuckDB over the same tables) | 84 of 90 (93.3%) | 86.2% to 96.9% | 1 |
| D: Relate's MCP server with free-form Cypher | 82 of 90 (91.1%) | 83.4% to 95.4% | 0 |
| E: my nine typed tools | 73 of 90 (81.1%) | 71.8% to 87.9% | 0 |

"Confidently wrong" is a wrong claim of independence: `NO_SHARED_SOURCE` when the two products do share a plant or registrant, or a backup pick that is not independent.

**What the pre-registered rule says.** Relate MCP against the code sandbox: **Tie** (-2.2 points, bootstrap interval -9.0 to +3.6). Typed tools against the code sandbox: **Sandbox wins** (-12.2 points, interval -26.7 to -1.1, McNemar p 0.0068 after Holm). The upper end is close to 0: 2.4% of the bootstrap resamples land at or above 0, and 8 of 200 other seeds would call it a tie. The rule fixed the seed in advance, so the result is "Sandbox wins".

**Where the gap is.** Correct answers by question pattern:

| Pattern | Questions | C | D | E |
|---|---|---|---|---|
| Backup verdict | 28 | 28 | 28 | 28 |
| Nearest independent source | 12 | 11 | 9 | 12 |
| Plant exposure | 8 | 8 | 8 | 8 |
| Label in force on a date | 8 | 8 | 8 | 8 |
| Data cannot answer (abstain) | 6 | 6 | 6 | 6 |
| Company letter items | 4 | 4 | 4 | 2 |
| Lookups | 16 | 12 | 11 | 9 |
| Store-wide counts | 8 | 7 | 8 | 0 |

The typed tools lost most on store-wide counts, the one pattern the pre-registration named in advance as the place the sandbox should win: none of the nine tools counts over the whole store, while Relate MCP got all 8 with free-form Cypher. The two letter items were lost to the tool budget (12 products checked one call at a time, 10 calls allowed). The code sandbox's one confidently wrong answer picked a "backup" that shares a Lantheus plant with the product it was replacing. I did not change any tool, prompt or question after seeing these answers.

On the 62 backup-verdict, nearest-source, plant-exposure, dated-label and abstention questions, the typed tools got all 62 and the code sandbox 61. That split is a description, not a test I planned. What I take from it: the typed tools answer what they were written for, with a path and a row hash on every answer, and an agent that may be asked anything else needs Relate's MCP server as well. A second model (gpt-oss-120b, same questions) is reported apart in docs/results.md.

### v2: four new tools, judged on new questions

The v1 misses pointed at three buyer jobs the typed tools could not do: check a whole letter of products in one call, count over the whole store, and list every labeler of a drug. I added four tools for those jobs (`check_list`, `store_summary`, `drug_labelers`, `lookup_product`) and scored them on 42 new held-out questions, frozen under their own pre-registration ([eval/PREREGISTRATION_v2.md](eval/PREREGISTRATION_v2.md)) before the tools existed, with every change after the freeze recorded in [eval/AMENDMENTS_v2.md](eval/AMENDMENTS_v2.md). Same model, same budget, 126 of 126 runs finished.

| Agent | Correct on 42 new questions |
|---|---|
| C: code sandbox | 40 |
| D: Relate MCP with free-form Cypher | 38 |
| E2: typed tools plus the four v2 tools | 36 |

Under the pre-registered rule both comparisons are a **tie**: E2 minus code sandbox -9.5 points (-21.2 to 0.0), Relate MCP minus code sandbox -4.8 points (-12.2 to 0.0). E2 got every graph pattern and list check right (29 of 29) and 3 of 6 store-wide counts, where v1's typed tools got 0 of 8. No agent gave a confidently wrong answer. These are different questions, so this is a before and after, not a test of the change. The v1 numbers above are unchanged. Full write-up: [docs/results_v2.md](docs/results_v2.md).

## Try it

**In a browser.** Open https://hotragn.github.io/rxtwin/. It needs no login, key or payment. The page runs Relate 1.6.0, compiled to WebAssembly, in your tab, with no server and no key. From a clone, `make web` serves it at http://localhost:8000.

**With Relate's own CLI.**

```bash
relate --database store/rxtwin.rl --read-only \
  "MATCH (p:Product {id:'0942-0641'})-[m:MADE_AT]->(s:Site) RETURN m.setid, m.version, m.from, m.to, s.duns"
```

### For your agent

The full guide for agents is [AGENTS.md](AGENTS.md).

Two MCP servers, no key needed for either. Run these from the repo root after `make setup`:

```bash
claude mcp add rxtwin -- "$(pwd)/.venv/bin/python" -m rxtwin serve-mcp --store "$(pwd)/store/rxtwin.rl"
claude mcp add rxtwin-cypher -- relate serve --database "$(pwd)/store/rxtwin.rl" --read-only --mcp stdio
```

The first gives the agent the typed tools. The second is Relate's own server, for read-only Cypher. To teach the agent which tool answers which question, add the project skill:

```bash
mkdir -p .claude/skills/rxtwin-store && cp rxtwin/skill/SKILL.md .claude/skills/rxtwin-store/
```

A recorded example, from the page's replay. The question was "Baxter ACD-A is on allocation after Helene. Recommend a backup." With only the typed tools, `qwen-3.8-27b` on Cerebras made 9 calls (`find_product` twice, `who_makes`, `check_against_event`, `nearest_independent_source`, then `check_backup` on two candidates, each on the event date and today) and answered: Terumo BCT's ACD-A, NDC 14537-820, verdict `NO_SHARED_SOURCE`. Its label names Terumo BCT's plant (DUNS 233649834), which shares neither a plant nor a registrant with North Cove (DUNS 059140764). `make replay` reruns every one of those tool calls against the store and checks each row hash.

**From the RxTwin CLI.** `python -m rxtwin --help` lists every command: `check`, `backup-list`, `who`, `exposure`, `nearest`, `history`, `find`, `plants`, `outage`, `whatif`, `verify`, `serve-mcp` and `export-json`. Add `--json` for machine-readable output.

**Over HTTP.** `make serve` starts the site and a read-only API on the same store at http://127.0.0.1:8000, with the OpenAPI page at `/api/docs`. [docs/relate.md](docs/relate.md#the-same-calls-over-http) lists the endpoints.

### Running the agents with your own model key

Only the agent comparison calls a model. Everything above runs with no key.

- **Provider and model:** Cerebras, model `qwen-3.8-27b`, is the model the eval runs on. The same model is on Groq (`qwen/qwen3.8-27b`). Gemini, OpenRouter, NVIDIA NIM, Anthropic and any OpenAI-compatible server (vLLM, Ollama) also work; `.env.example` lists each with its model id.
- **Where the key goes:** copy `.env.example` to `.env` and fill in one key, for example `CEREBRAS_API_KEY=...`. Git ignores `.env`, and the values are never printed.
- **Then:** `make eval-check` runs a 10-question check of the three agents and scores it.
- **No key:** the 270 recorded runs behind the results are in the repo (eval/runs), and `python -m eval.report` recomputes every number from them. The page plays back the recorded runs of the opening question, and `make replay` reruns their tool calls against the store and checks each hash.

## For judges

| Criterion | What to look at | Command or click |
|---|---|---|
| Relate and connected context (30) | One Relate 1.6.0 store. Each `MADE_AT` edge carries the dates its label version was in force, so every question is asked as of a date. `nearest_independent_source` is a filtered `ALL SHORTEST` search. The free-form Cypher gate uses Relate's own `classify`. The page runs Relate in WebAssembly and takes a plant offline inside a transaction it rolls back. Copy relate command on any answer gives the same rows and row hash from the native CLI. | `make demo`, then [docs/relate.md](docs/relate.md) |
| Functionality and completeness (25) | Nine typed tools in one Cypher file behind four ways in (the Python CLI, MCP, an HTTP API and the browser), each answer with a path and a row hash. Tests compare Python and Node row for row on the real store, and headless Chrome too after `(cd tests/wasm && npm ci)`. | `make test`, `make mcp`, `make web` |
| Usefulness (20) | A buyer's jobs on real data: check a whole allocation letter or shortage list in one step, find the plants a formulary can't lose, take a plant offline and see what breaks, and look up any drug or plant. The scale numbers show how often a backup shares the failed plant across the market. | [/app/](web/app/): the tabs Whole list (try Rocky Mount), Plants you can't lose, Take a plant offline and Any drug or plant |
| Documentation and reproducibility (15) | Every number in this README and on the page is recomputed from the store or its quoted source. Every outside quote is hashed. `make verify` rechecks the Fenwal path live against openFDA and DailyMed. | `make numbers`, `make verify`, [docs/sources.md](docs/sources.md), [docs/numbers.md](docs/numbers.md) |
| Creativity (10) | Travel in time through label versions: drag the date and the path redraws with the labels in force that day (the Fenwal 1000 mL label changes from version 6 to version 7 on November 26, 2025). Take a plant offline inside a Relate transaction in your browser, see what breaks, and roll it back. Every answer carries a row hash, so a buyer can check an agent's claim instead of trusting it. | On /app/, run the Fenwal case, open Explore this path and use Previous label change and Next label change; then the Take a plant offline tab |

**Questions a judge will ask** (why a graph, which Relate features and where, how to check nothing was tuned) are answered in [docs/faq.md](docs/faq.md), each with a command or a file.

**To check the agent comparison:** `python -m eval.report eval/runs/test-cerebras-qwen3.8-27b-k1` recomputes every number in [Results](#results) from the recorded runs, `python -m eval.freeze --verify` checks the frozen files against their hashes, and `make replay` reruns the page's recorded tool calls against the store.

## Limits

**Many labels name no plant.** The store holds 8,809 in-scope injectable products with a label in force today. For 4,080 of them (46.3%), the label names no plant that makes the product, so RxTwin answers `UNKNOWN` and gives the reason. Of those 4,080:

- 979 name a plant that packs, labels, relabels or repacks the product, but none that makes it. That is 11.1% of the 8,809.
- 53 name only a plant whose operation is "positron emission tomography drug production". RxTwin counts only the "manufacture" operation as making the product, so these PET drugs come back `UNKNOWN` even though the label names where they are produced.
- 2,948 name no plant for the product at all.

Another 4 products in scope have no label on record in the store. RxTwin says so instead of answering.

**One shared plant is enough for `SAME_PLANT`.** 602 of the 4,729 products that name a plant name more than one. A label does not say which plant made a given bag or vial, or how supply splits between plants. So two products that share one of several plants get `SAME_PLANT`, even if most of one product's supply comes from somewhere else. The path in the answer shows which plant they share.

**A label names the plant for the finished product.** Plants that make the active ingredient appear with the operation "API manufacture". The tools do not judge them, so two products can get `NO_SHARED_SOURCE` and still depend on one ingredient plant.

**Labels can lag the plant.** The plants a label lists are what the labeler filed for that version. It changes only when the labeler publishes a new version. RxTwin dates each `MADE_AT` edge by the label versions on DailyMed, so a question about a date gets the label in force that day, not the plant's real schedule. The Fenwal case shows the gap. Version 7 of the 1000 mL bag's label prints "LABEL ISSUE DATE 07/2023". Its effective date in the label file is November 25, 2025, and DailyMed published it on November 26, 2025, which is the date the store uses. Version 6, in force on the Helene date, printed Baxter's Deerfield, Illinois address while its structured data named the Marion plant.

**Allocation letters are allocation lists, not proof of where a product is made.** Baxter's letter of October 1, 2024 put a list of product codes on allocation "In follow-up to Baxter's communications this week regarding the impact of Hurricane Helene on our North Cove, NC facility". It does not say each product on the list was made at North Cove, and RxTwin does not treat it as if it did. The outside record that names the plant for Fenwal's ACD-A is Fresenius Kabi Canada's letter of October 18, 2024.

**A substitute is a therapeutic class, not a switch.** `SUBSTITUTE` joins single-ingredient injectable drugs that share an ATC level 4 class in NLM's RxClass. Drugs in one class are not interchangeable for a given patient. When `nearest_independent_source` crosses a substitute edge, it shows a candidate for a pharmacist to review, not a replacement.

**The eval checks the agents against my own graph.** The answer keys are computed from the same tables and store the agents read, twice: once in plain Python and once in Cypher written apart from the tool templates. So the eval measures whether an agent reads the graph correctly, not whether the graph is right about the world. Four of the 90 test questions start from an outside list: two from Pfizer's January 2024 letter listing Rocky Mount products, and two from DailyMed labels (Omidria under two labelers, and the ACD-A products on the day Helene hit). Their answer key is still what the graph says. The outside list is stored with the question as a check on my data, and no agent is graded against it. On both Pfizer questions the graph names the same 12 products as the letter, of the 14 it lists; the other 2 are not in my data.

**One snapshot.** The store is built from openFDA's NDC file (last updated December 9, 2026), DailyMed labels (fetched December 8 to December 11, 2026) and FDA's registration list (fetched December 10, 2026). Questions about past dates use past label versions from DailyMed, and those versions are on record only from the date each was published.

## Data and sources

| What | Where |
|---|---|
| The Relate store | `store/rxtwin.rl` |
| The typed CSVs it is built from | `data/csv/` (`make store` rebuilds the store from them) |
| Every data source, with URL, fetch times and licence notes | [data/SOURCES.md](data/SOURCES.md) (`make data` fetches everything again) |
| Every outside page the write-up quotes, with the exact quote and a file hash | [docs/sources.md](docs/sources.md) |
| Every number in this README and on the page, and how it is recomputed | [docs/numbers.md](docs/numbers.md) (`make numbers` checks them) |

## What I used

**Relate 1.6.0:** the single-file store; `relate import --graph-type`; Cypher path selectors (`ALL SHORTEST`) with predicates applied during the search; Relate's classify (`Connection.classify` in Python and `classify` in WebAssembly); statement timeouts; `relate serve --read-only --mcp stdio`; `relate skill install`; the Python package `relate-db`; and `@relate/relate-wasm` in the browser, including `begin()` and `rollback()`.

**Data:** openFDA (NDC directory and drug shortages), DailyMed SPL labels and their version history, FDA's drug establishment registration list, NLM RxClass (ATC classes).

**Third-party code:** the Python packages in `requirements.txt` (relate-db, pandas, DuckDB, lxml, requests, mcp, LiteLLM, pytest). In the page: `@relate/relate-wasm` 1.6.0 (Apache-2.0), vendored in `web/wasm/vendor`. Fonts: Public Sans and IBM Plex Mono (SIL Open Font License), self-hosted in `web/fonts`. For the page tests only: puppeteer-core and axe-core.

**AI tools:** Claude Code (Claude Opus 5.5) for the code, tests and write-up; the eval's agents call the models named in [Running the agents with your own model key](#running-the-agents-with-your-own-model-key).

## Licence

Apache-2.0, see [LICENSE](LICENSE). Copyright 2026 Hotragn Pettugani. Third-party code, fonts and data keep their own terms ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

## Credits

ProPublica's Rx Inspector matched more than 39,250 generic drug products to a "manufacturing facility", using FDA's registration list, which carries an FDA establishment identifier and a DUNS number for each site ([methodology](https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology)). Galdin (2023, "Resilience of Global Supply Chains and Generic Drug Shortages", Princeton job market paper, no DOI) mapped injectables to plants and shortages. Gallery entry #131 Same Batch walks the same upstream-source path pattern on FDA data. #97 No Substitute asks whether a substitute exists; RxTwin asks which plant it shares. That the same plant sits behind different labelers is not my discovery. What RxTwin adds is the check, run by an agent at the moment a buyer picks a backup, with the evidence attached.

## Prior work

All code in this repository was written for this hackathon during the contest period; the first commit is from December 10, 2026. It reuses no earlier project of mine. It builds on the open-source packages, fonts and public data sources listed in [What I used](#what-i-used), each under its own licence. The ideas I build on are listed under [Credits](#credits).

## AI use

The running product needs no model and no key. `make demo`, `make verify`, the MCP server and the page all run fixed Cypher on Relate, and the page replays recorded agent runs whose rows you can hash again in the browser. A model only comes in when you connect your own agent to the MCP server, or put your own key in `.env` and run `make eval-check`.

I built the code, tests and write-up with Claude Code (Claude Opus 5.5), run as several separate sessions with one job each (data, Relate, agent and eval, page, research, QA). Each outside fact in this README is listed in [docs/sources.md](docs/sources.md) with its source, the exact quote and a hash of the file it came from.

The eval's agents ran on `qwen-3.8-27b` on Cerebras through LiteLLM, the pre-registered primary model, and on `gpt-oss-120b` on Cerebras as a second model reported apart. Earlier harness tests used the Groq and Gemini free tiers; none of those runs is scored.

## Engineering metrics

All measured on one machine (Intel Xeon, 8 cores, 16 GB RAM, Linux, Python 3.13.5, Relate v1.6.0, headless Chrome 156) on December 11, 2026. Method and every number: [docs/metrics.md](docs/metrics.md).

| What | Measured |
|---|---|
| Store | `store/rxtwin.rl` is 2.1 MB: 11,860 nodes and 38,303 relationships. Cold start to the first answer: 197 ms with the relate CLI, 285 ms from Python (median of 5). |
| Query speed | p50 over 10 timed runs per tool. The verdict tools (`check_backup`, `check_against_event`, `plant_exposure`, `nearest_independent_source`) answer in 2 to 5 ms in Python and 4 to 11 ms in Relate WebAssembly in the browser. The slowest, `outage_impact`, takes about 1.2 s in Python and 2.1 s in the browser. All three engines (Python, the CLI and WebAssembly) return the same row hash for every call, or the run fails. |
| Browser | Relate WebAssembly (3.4 MB gzipped) and the graph export (0.9 MB gzipped) load and give the first answer in 7.9 s on this machine, with no server. |
| Agents (v1, `qwen-3.8-27b`) | Median time per question without the eval's pacing waits: 2.2 s (code sandbox), 2.4 s (Relate MCP), 1.8 s (typed tools). Cost per question at list price: $0.0250, $0.0205 and $0.0217. Confidently wrong: 1, 0 and 0 of 90. |
| CI | GitHub Actions run 48897711753: 314 tests passed, 1 skipped, in 330 s. |
| Fresh clone | `make relate`, `make setup` and `make demo` from a clean clone, with no Relate installed before: `SAME_PLANT` with the Fenwal row hash. `make test`: 310 passed. |
| Rebuild | Two builds of the store from `data/csv` give the same graph hash. The `.rl` file's own bytes differ between builds, so every check hashes the graph, never the file. |
| Deployment | The site is 87 static files (about 20 MB). A static host serves it; every answer runs in the browser. |

## Repository layout

| Folder | What it holds |
|---|---|
| `ingest/` | Fetches the public sources and writes the typed CSVs in `data/csv/` (`make data`). |
| `store/` | `build.sh` and the committed Relate store, `rxtwin.rl` (`make store`). |
| `rxtwin/` | The product: the Cypher templates, the tool runner, the read-only guard, the CLI, the MCP server, the HTTP API, the agent loop and its toolsets. |
| `web/` | The static site and the in-browser app, with Relate WebAssembly vendored under `web/wasm/`. No build step. |
| `eval/` | The frozen agent comparison: question generator, answer keys, runner, scorer, statistics, pre-registrations, manifests and every recorded run. |
| `research/` | Independent checks: the recount of every eval run, source quote checks, the v2 honesty checks. |
| `tests/` | Python, Node and headless-browser tests (`make test`). |
| `docs/` | Method, schema, Relate usage, results, sources, the numbers registry and the FAQ. |
| `scripts/` | Install, smoke test and deployment helpers. |
| `AGENTS.md` | How an AI agent, or a person wiring one up, uses RxTwin: setup, the MCP servers, which tool answers which question, and the rules. |

## Docs

| Document | What it covers |
|---|---|
| [docs/faq.md](docs/faq.md) | Questions a judge will ask, each answered with a command to run or a file to read |
| [docs/relate.md](docs/relate.md) | Each Relate feature I use, with its command, output and timings |
| [docs/schema.md](docs/schema.md) | The graph model, every property and the counts |
| [eval/PREREGISTRATION.md](eval/PREREGISTRATION.md) | The eval plan, written before any test run |
| [docs/sources.md](docs/sources.md) | Every quoted outside source, with a file hash |
| [docs/numbers.md](docs/numbers.md) | Every published number and how it is recomputed |
| [docs/claims.md](docs/claims.md) | Every claim I checked, and how |
| [docs/metrics.md](docs/metrics.md) | Engineering metrics: query speed, footprint, agent cost and time, CI, fresh clone, rebuild |
