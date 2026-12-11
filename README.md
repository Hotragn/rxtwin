# RxTwin

**Different company. Same plant.** RxTwin checks whether a backup drug comes from the same factory as the one that just went down. It reads FDA labels, the factories they name and FDA's registration list as one Relate graph, and gives a hospital buyer's AI agent typed tools that answer with a verdict and the path behind it.

<!-- TODO before publishing: page link, judges link, video link, screenshot of the Fenwal path. -->

Built on Relate 1.6.0 (pinned). The store is one file: `store/rxtwin.rl`.

Credit where it is due, first: ProPublica's Rx Inspector matched more than 39,250 generic drug products to a manufacturing facility, using FDA's registration list, which carries an FDA establishment identifier and a DUNS number for each site ([methodology](https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology)). Galdin (2023, "Resilience of Global Supply Chains and Generic Drug Shortages", Princeton job market paper, no DOI) mapped injectables to plants and shortages. Gallery entry #131 Same Batch walks the same upstream-source path pattern on FDA data. #97 No Substitute asks whether a substitute exists; RxTwin asks which plant it shares. That the same plant sits behind different brands is not our discovery. What RxTwin adds is the check, run by an agent at the moment a buyer picks a backup, with the evidence attached.

## The decision it helps

A plant goes down. A hospital pharmacy buyer has hours to line up a backup supplier. The obvious move is to buy the same drug from a different company. That only helps if the other company's product is not made in the same plant.

The label tells you, if you know where to look. Every FDA drug label is published as a structured file (SPL) that lists the establishments that make, pack and test the product, each with a DUNS number. FDA's registration list ties each DUNS to an address and a registered firm. RxTwin joins those records into one graph and answers the buyer's question with a verdict:

| Verdict | Meaning |
|---|---|
| `SAME_PLANT` | The two labels name the same factory. If one goes down, so does the other. |
| `SAME_REGISTRANT` | Different factories, registered to the same firm. |
| `NO_SHARED_SOURCE` | Both labels name a factory, and they share neither a factory nor a registrant. |
| `UNKNOWN` | A label names no factory. RxTwin does not guess. |

The verdict comes from fixed Cypher, never from the model. Each answer carries the path that proves it, and a hash of the rows so anyone can check it again.

## The case: Hurricane Helene and North Cove

In late September 2024, Hurricane Helene flooded Baxter's North Cove plant in Marion, North Carolina. The storm made landfall late on September 26. In Baxter's own words: "Opened in 1972, North Cove is Baxter's largest manufacturing facility".

Fenwal sells ACD-A (NDC 0942-0641), an anticoagulant solution for apheresis machines. Its label says "FOR USE WITH CYTAPHERESIS DEVICE ONLY". Fenwal was Baxter's blood business until 2007, and Fresenius Kabi has owned it since 2012. The NDC covers two bags. On the event date, the printed label on Fenwal's 1000 mL bag (label version 6, in force from February 2022 to November 2025) read "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". That names the company, not the plant. The 500 mL bag's label printed the Marion address. Both labels name the plant in their structured data: DUNS 059140764. FDA's registration list puts that DUNS at 65 Pitts Station Rd, Marion, North Carolina, the address of the plant Baxter calls North Cove.

On October 18, 2024, Fresenius Kabi Canada told its customers that its ACD-A "is manufactured at the Baxter North Cove facility located in Marion, NC", with an estimated stockout date of October 21. The US label's product code, 4B7891X, matches the Canadian code C4B7891X after its first letter. That corroborates the link. It does not prove they are the same item.

Ask RxTwin:

```
$ make demo
Verdict: SAME_PLANT
This label names a plant the event hit. If you buy it as a backup, it goes down with that plant.
On date: 2024-09-26
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label 22805f0d-ba58-41ea-b245-19980abcda22 v6, 2022-02-14 to now]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
  SHARED_SITE (both): (Product 0942-0641, ACD-A) -[MADE_AT label ab19b011-0a51-4f04-9881-d9fc7cae95ae v6, 2022-02-14 to 2025-11-26]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024, Hurricane Helene floods Baxter North Cove (Marion, NC))
rows_sha256: 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204  (check_against_event@e72b7a8d2664)
```

The two lines are the two bags. The 500 mL bag's label (set 22805f0d) is still in force. The 1000 mL bag's version 6 (set ab19b011) was in force on the event date and was replaced by version 7 on November 26, 2025. Both name the same plant.


Then `make verify` checks the same path live against openFDA and DailyMed.

<!-- TODO: second case (Pfizer Rocky Mount), the no-ownership-tie pair (Arteriocyte and Terumo BCT), once kg confirms them in the store. -->

## How it uses Relate

- **Mode: single file.** `store/rxtwin.rl`, committed. One file is the simplest thing for a judge to clone, open with `relate query`, and serve with `relate serve --read-only --mcp stdio`.
- **What the graph models:** `(Labeler)-[:LABELS]->(Product)-[:IS]->(Drug)`, `(Product)-[:MADE_AT {from, to, setid, version}]->(Site)-[:REGISTERED_BY]->(Registrant)`, `(Drug)-[:SUBSTITUTE]-(Drug)`, `(Event)-[:HIT]->(Site)`. Each `MADE_AT` edge carries the dates its label version was in force, so a question can be asked as of any date.
- **Relate 1.6.0 features, each tested before we relied on it:**
  - `relate import --graph-type`: the store refuses a mistyped value or a duplicate key. DUNS numbers stay 9-digit text (an untyped column turns 023648251 into 23648251).
  - Relationship predicates inside shortest-path search: `nearest_independent_source` walks to the closest product whose label in force on a date names a factory outside the outage.
  - `query --classify`: an agent's own Cypher runs only if Relate classifies it as a read. Our tests feed it CREATE, MERGE, FOREACH, LOAD CSV, a writing CALL subquery and DROP; all are refused.
  - WASM transactions: the page takes a plant offline inside `begin()`, shows what breaks, then calls `rollback()`.
  - Relate's MCP server (`relate serve --read-only --mcp stdio`) is the free-form Cypher tool our agent uses.
- **One thing we found in 1.6.0:** inside a shortest-path pattern, a node predicate that holds a subquery with its own `WHERE` (for example `NOT EXISTS { MATCH (q)-[:MADE_AT]->(s) WHERE s.duns IN $avoid }`) is applied after `ALL SHORTEST` has picked its paths, not during the search as the docs' path selector table says. The search then returns nothing instead of the next nearest product. Our templates work out the blocked products first and test them with a plain list check (`NOT q.id IN blocked`), which Relate does apply during the search. `tests/test_relate_engine_shortest.py` pins both behaviours, and `docs/upstream/` has a 25-line repro and a draft issue.

<!-- TODO: link docs/relate.md with the PROFILE and timings. -->

## Results

<!-- TODO: the three-agent comparison (code sandbox, free-form Cypher, typed tools), frozen and pre-registered, with whatever it shows. -->

## Try it

<!-- TODO: hosted page link (after Hotragn approves publishing). It opens with no login, key or payment. -->

![The first screen of the RxTwin page: the Fenwal label in force on September 26, 2024, with its factory line circled, and the SAME_PLANT verdict](docs/img/first-screen-1440.png)

**In a browser, nothing to install:** the hosted page runs Relate 1.6.0 compiled to WebAssembly in your tab. From a clone, `make web` serves the same page at http://localhost:8000.

**From a clone.** You need git, make, curl, ssh-keygen (the OpenSSH client), Python 3.10 or newer, and **Relate 1.6.0**. This project is pinned to Relate 1.6.0. `make relate` installs exactly that release to `~/.local/bin`, following Relate's pinned install steps: it checks the signature on the release's checksum list, the release named in it, and the binary's SHA-256, and installs nothing if a check fails. If you already have it, `relate --version` should print `Relate v1.6.0`.

```
git clone <repo> rxtwin && cd rxtwin
make relate     # Relate 1.6.0, signature checked (skip if relate --version prints v1.6.0)
make setup      # Python venv and pinned packages, including relate-db 1.6.0
make demo       # the Fenwal verdict and its path, from store/rxtwin.rl
make verify     # the same path, rechecked live at openFDA and DailyMed
make test       # the test suite
make web        # the page at http://localhost:8000
```

No `make`? Each target is one line in the `Makefile`; run it directly, for example `.venv/bin/python -m rxtwin check 0942-0641 --against-event helene-2024`.

Open the store yourself with Relate's own CLI:

```
relate --database store/rxtwin.rl --read-only "MATCH (p:Product {id:'0942-0641'})-[m:MADE_AT]->(s:Site) RETURN m.setid, m.version, m.from, m.to, s.duns"
```

Use it from an agent (no key needed for the tools themselves):

```
claude mcp add rxtwin -- <repo>/.venv/bin/python -m rxtwin serve-mcp --store <repo>/store/rxtwin.rl
claude mcp add rxtwin-cypher -- relate serve --database <repo>/store/rxtwin.rl --read-only --mcp stdio
```

### Running the agents with your own model key

Only the agent comparison calls a model. Everything above runs with no key.

- Provider and model: Cerebras, model `qwen-3.8-27b`, is the model the eval was run on. The same model is on Groq (`qwen/qwen3.8-27b`). Gemini, OpenRouter, NVIDIA NIM, Anthropic and any OpenAI-compatible server (vLLM, Ollama) also work; `.env.example` lists each with its model id.
- Where the key goes: copy `.env.example` to `.env` and fill in one key, for example `CEREBRAS_API_KEY=...`. `.env` is ignored by git and the values are never printed.
- Then `make eval-check` runs a 10-question check of the three agents and scores it.
- The recorded runs behind the published results are in the repo and replay on the page with no key; `make replay` reruns every recorded tool call against the store and checks its hash.

## For judges: each criterion and the command that shows it

| Criterion | What to look at | Command or click |
|---|---|---|
| Relate and connected context (30) | One Relate 1.6.0 store. Each factory edge carries the dates its label version was in force, so every question is asked as of a date. `nearest_independent_source` is a filtered `ALL SHORTEST` search. The free-form Cypher gate uses Relate's own `classify`. The page runs Relate in WebAssembly and takes a plant offline inside a transaction it rolls back. We also found a 1.6.0 shortest-path behaviour and wrote a repro. | `make demo`, then `docs/relate.md` (each feature with its command and output) |
| Functionality and completeness (25) | Nine typed tools, one Cypher file behind three surfaces (Python, MCP, browser), each answer with a path and a row hash. Tests compare Python, Node and headless Chrome row for row on the real store. | `make test`, `make mcp`, `make web` |
| Usefulness (20) | A buyer's three jobs: check a backup list against an outage, find the plants your formulary can't lose, and see what breaks if one plant stops. | `make web`, then the page section "For the buyer: before the plant goes down" |
| Documentation and reproducibility (15) | Every number in this README and on the page is recomputed from the store or its quoted source. Every outside quote is hashed. `make verify` rechecks the Fenwal path live against openFDA and DailyMed. | `make numbers`, `make verify`, `docs/sources.md`, `docs/numbers.md` |
| Creativity (10) | The check runs at the moment a buyer picks a backup. The agent compares labels by plant, not by brand, and the page lets you take a plant offline and roll it back. | The opening case on the page |

<!-- TODO: add the eval result row once docs/results.md exists. -->

## Where the data lives

- `store/rxtwin.rl`: the Relate store.
- `data/csv/`: the typed CSVs the store is built from (`make store` rebuilds it in under a second).
- `data/SOURCES.md`: every source, its URL, fetch date and licence. `make data` fetches everything again from openFDA, DailyMed, FDA and NLM.
- `docs/sources.md`: every outside page the write-up relies on, with the exact quote and a file hash.

## Limits

**Many labels name no factory.** The store holds 8,809 in-scope injectable products with a current label. For 4,080 of them (46.3%), the label names no site that manufactures the product, so RxTwin answers `UNKNOWN` and gives the reason. It does not guess. Of those 4,080:

- 979 name a site that packs, labels, relabels or repacks the product, but none that makes it. That is 11.1% of the 8,809.
- 53 name only a site whose operation is "positron emission tomography drug production". RxTwin counts only the "manufacture" operation as a factory, so these PET drugs come back `UNKNOWN` even though the label names where they are produced.
- 2,948 name no establishment for the product at all.

Another 4 products in scope have no label on record in the store. RxTwin says so instead of answering.

**One shared factory is enough for `SAME_PLANT`.** 602 of the 4,729 products that name a factory name more than one. A label does not say which site made a given bag or vial, or how supply splits between sites. So two products that share one of several factories get `SAME_PLANT`, even if most of one product's supply comes from somewhere else. The path in the answer shows which factory they share.

**A label names the factory for the finished product.** Sites that make the active ingredient appear with the operation "API manufacture". The tools do not judge them, so two products can get `NO_SHARED_SOURCE` and still depend on one ingredient plant.

**Labels can lag the plant.** The establishment list in a label is what the labeler filed for that version. It changes only when the labeler publishes a new version. RxTwin dates each factory edge by the label versions on DailyMed, so a question about a date gets the label in force that day, not the plant's real schedule. The Fenwal case shows the gap. Version 7 of the 1000 mL bag's label prints "LABEL ISSUE DATE 07/2023". Its effective date in the label file is Nov 25, 2025, and DailyMed published it on Nov 26, 2025, which is the date the store uses. Version 6, in force on the Helene date, printed Baxter's Deerfield, Illinois address while its structured data named the Marion plant.

**Allocation letters are allocation lists, not proof of where a product is made.** Baxter's letter of October 1, 2024 put a list of product codes on allocation "In follow-up to Baxter's communications this week regarding the impact of Hurricane Helene on our North Cove, NC facility". It does not say each product on the list was made at North Cove, and RxTwin does not treat it as if it did. The outside record that names the plant for Fenwal's ACD-A is Fresenius Kabi Canada's letter of October 18, 2024.

**A substitute is a therapeutic class, not a switch.** `SUBSTITUTE` joins single-ingredient injectable drugs that share an ATC level 4 class in NLM's RxClass. Drugs in one class are not interchangeable for a given patient. When `nearest_independent_source` crosses a substitute edge, it shows a candidate for a pharmacist to review, not a replacement.

**The eval checks the agents against our own graph.** The answer keys are computed from the same tables and store the agents read, twice: once in plain Python and once in Cypher written apart from the tool templates. So the eval measures whether an agent reads the graph correctly, not whether the graph is right about the world. Four of the 90 test questions start from an outside list: two from Pfizer's January 2024 letter listing Rocky Mount products, and two from DailyMed labels (Omidria under two labelers, and the ACD-A products on the day Helene hit). Their answer key is still what the graph says. The outside list is stored with the question as a check on our data, and no agent is graded against it. On both Pfizer questions the graph names the same 12 products as the letter, of the 14 it lists; the other 2 are not in our data.

**One snapshot.** The store is built from openFDA's NDC file (last updated Dec 9, 2026), DailyMed labels (fetched Dec 8 to Dec 11, 2026) and FDA's registration list (fetched Dec 10, 2026). Questions about past dates use past label versions from DailyMed, and those versions are on record only from the date each was published.

## What we used

**Relate 1.6.0 capabilities:** the single-file store (`store/rxtwin.rl`); `relate import --graph-type` with typed columns; Cypher path selectors (`ALL SHORTEST`) with relationship predicates applied during the search; `relate query --classify` and the Python `Connection.classify` as the read-only gate; statement timeouts; `relate serve --read-only --mcp stdio`; `relate skill install` and `relate agent-context`; the Python package `relate-db`; and `@relate/relate-wasm` in the browser, including `begin()` and `rollback()`. `docs/relate.md` shows each one with its command and output.

**Data:** openFDA (NDC directory and drug shortages), DailyMed SPL labels and their version history, FDA's drug establishment registration list, NLM RxClass (ATC classes). `data/SOURCES.md` lists each with its URL, fetch times and licence notes.

**Third-party code:** Python packages in `requirements.txt` (relate-db, pandas, DuckDB, lxml, requests, mcp, LiteLLM, pytest). In the page: `@relate/relate-wasm` 1.6.0 (Apache-2.0), vendored in `web/wasm/vendor`. Fonts: Public Sans and IBM Plex Mono (SIL Open Font License), self-hosted in `web/fonts`. For the page tests only: puppeteer-core and axe-core.

**AI tools:** the code, tests and write-up were built with Claude Code (Claude Opus 5.5), as described in "AI use" below. The agent comparison calls the models named in "Running the agents with your own model key".

## Prior work

All code in this repository was written for this hackathon during the contest period; the first commit is from December 10, 2026. It reuses no earlier project of ours. It builds on the open-source packages, fonts and public data sources listed in "What we used", each under its own licence. The ideas we build on are credited at the top of this README.

## AI use

The running product needs no model and no key. `make demo`, `make verify`, the MCP server and the judge page all run fixed Cypher on Relate, and the page replays recorded agent runs whose rows you can hash again in the browser. A model only comes in when you connect your own agent to the MCP server, or put your own key in `.env` (see `.env.example`) and run `make eval-check`.

The code, tests and write-up were built with Claude Code (Claude Opus 5.5), run as several separate sessions with one job each (data, Relate, agent and eval, page, research, QA). Each outside fact in this README is listed in `docs/sources.md` with its source, the exact quote and a hash of the file it came from.

<!-- TODO: the models used in the eval, from eval/runs, once the frozen run is done. -->
