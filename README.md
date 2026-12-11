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
On date: 2024-09-26
  (Product 0942-0641, ACD-A) -[MADE_AT label 22805f0d... v6]-> (Site DUNS 059140764, Baxter Healthcare Corporation) <-[HIT]- (Event helene-2024)
```

<!-- TODO: replace with the final demo output once store v2 (dated spans) lands. -->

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

<!-- TODO: hosted page link (after Hotragn approves publishing). -->

From a clone, with Python 3.10 or newer and Relate 1.6.0:

```
git clone <repo> rxtwin && cd rxtwin
make setup      # venv and pinned packages
make demo       # the Fenwal verdict and path
make verify     # the same path, rechecked live at openFDA and DailyMed
make test       # every test
make web        # the judge page at http://localhost:8000
```

No `make`? Each target is one line in the `Makefile`; run it directly, for example `.venv/bin/python -m rxtwin check 0942-0641 --against-event helene-2024`.

Use it from an agent:

```
claude mcp add rxtwin -- <repo>/.venv/bin/python -m rxtwin serve-mcp --store <repo>/store/rxtwin.rl
claude mcp add rxtwin-cypher -- relate serve --database <repo>/store/rxtwin.rl --read-only --mcp stdio
```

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

<!-- TODO: share of injectable labels that name no factory (measured on store v2), allocation letters are allocation lists, labels can lag the plant, ATC4 is a therapeutic class not a substitution list, self-graded truth except the letters. -->

## AI use

The running product needs no model and no key. `make demo`, `make verify`, the MCP server and the judge page all run fixed Cypher on Relate, and the page replays recorded agent runs whose rows you can hash again in the browser. A model only comes in when you connect your own agent to the MCP server, or put your own key in `.env` (see `.env.example`) and run `make eval-check`.

The code, tests and write-up were built with Claude Code (Claude Opus 5.5), run as several separate sessions with one job each (data, Relate, agent and eval, page, research, QA). Each outside fact in this README is listed in `docs/sources.md` with its source, the exact quote and a hash of the file it came from.

<!-- TODO: the models used in the eval, from eval/runs, once the frozen run is done. -->
