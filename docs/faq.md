# Questions a judge will ask

Each answer ends with a command to run or a file to read. Commands run from the repo root after `make setup`. Every number here is checked by `make numbers`.

## Why a graph and Relate, and not SQL or pandas?

Because a buyer's question is a path with a date on it, and we wanted every answer to carry that path. "Is this backup made in the same plant as what I buy now?" means: for each product, find the label in force on that date, follow it to the plants it names, and follow each plant to the firm that registered it. In the graph that is `Product`, a dated `MADE_AT` edge, `Site` and `Registrant`. Each answer comes back with that path and a SHA-256 hash of its rows, so anyone can run it again and compare.

On accuracy, our own eval does not show the graph beating pandas. One model answered the same 90 frozen questions three ways:

| Agent | Correct |
|---|---|
| Code sandbox (pandas and DuckDB over the same tables) | 84 of 90 |
| Relate's MCP server with free-form Cypher | 82 of 90 |
| Our nine typed tools | 73 of 90 |

Under the rule we wrote before the run, Relate MCP against the code sandbox is a tie, and the typed tools against the code sandbox read "Sandbox wins". Pandas won where we said in advance it would: store-wide counts. None of the typed tools counts over the whole store, so they got none of those questions, while Relate MCP got all 8 with its own Cypher. The code sandbox gave the run's one confidently wrong answer, a backup that shares a plant with the product it replaces. The two graph agents gave none.

So the graph and Relate do not buy a higher score here. What they buy is one file anyone can open, edges dated by label version so every question is asked as of a day, one set of Cypher templates that runs the same in Python, over MCP, over HTTP and in the browser, and a path and a row hash on every answer.

- Read: [docs/results.md](results.md)
- Run: `.venv/bin/python -m research.recount eval/runs/test-cerebras-qwen3.8-27b-k1` (our independent recount of every run)

## Which Relate 1.6.0 features does RxTwin use, and where?

| Feature | Where in RxTwin | How to see it |
|---|---|---|
| Single-file store | `store/rxtwin.rl`, committed | `relate --database store/rxtwin.rl --read-only "MATCH (n) RETURN count(n)"` |
| Typed import, `relate import --graph-type` | `make store` builds the store from `data/csv` | `tests/test_data_store.py` (a DUNS number stays 9-digit text) |
| `ALL SHORTEST` with predicates inside the pattern | `nearest_independent_source` in `rxtwin/templates.json` | [docs/relate.md](relate.md) section 4 |
| Classify | The gate in `rxtwin/guard.py`, the page's Cypher console, `POST /api/cypher` | `tests/test_tools_guard.py` |
| Statement timeouts | `rxtwin/guard.py` (5 seconds by default) and `web/wasm/tools.js` in the browser | `tests/test_tools_guard.py`, `tests/test_tools_wasm_features.py` |
| Read-only serve with MCP | `relate serve --database store/rxtwin.rl --read-only --mcp stdio` | `tests/test_tools_relate_serve.py` |
| The skill | `relate skill install`; its Cypher section is in the free-form Cypher agent's prompt (`eval/assets/relate_skill_SKILL.md`). Our own skill for this store is `rxtwin/skill/SKILL.md` | `tests/test_tools_skill.py` |
| WebAssembly with `begin()` and `rollback()` | `web/wasm/worker.js` and `whatIf` in `web/wasm/tools.js`: the page takes a plant offline inside a transaction and rolls it back | `tests/test_tools_wasm_features.py` |

**The 1.6.0 issue we found.** Inside a shortest-path pattern, a node predicate that holds a subquery with its own `WHERE` is applied after `ALL SHORTEST` picks its paths, not during the search. The search then returns nothing instead of the next nearest product. Our templates work out the blocked products first and test them with a plain list check, which Relate applies during the search.

- Read: [docs/upstream/relate-shortest-subquery-predicate.md](upstream/relate-shortest-subquery-predicate.md) (draft issue, not filed)
- Run: `.venv/bin/python -m pytest -q tests/test_relate_engine_shortest.py` (pins both behaviours)

## How fresh is the data, and how do I rebuild it?

The store is one snapshot:

- openFDA's NDC file, last updated December 9, 2026;
- DailyMed labels, fetched December 8 to December 11, 2026, with each label's version history;
- FDA's registration list, fetched December 10, 2026.

To rebuild:

- `make store` rebuilds `store/rxtwin.rl` from the committed CSVs in `data/csv`.
- `make data` fetches every source again from scratch. It takes about an hour, because it is polite to DailyMed.
- `make verify` rechecks the Fenwal path live against openFDA and DailyMed.

A rebuilt store has a different file hash. The eval's manifest records the hash of the store it ran on, so `.venv/bin/python -m eval.freeze --verify` tells you when the store is not the one the results came from.

- Read: [data/SOURCES.md](../data/SOURCES.md) (every source, with URL, fetch times and licence notes)

## What do the verdicts not tell you?

- **Where the active ingredient comes from.** A label names the plant for the finished product. Plants that make the ingredient appear with the operation "API manufacture", and the tools do not judge them. Two products can get `NO_SHARED_SOURCE` and still depend on one ingredient plant.
- **How supply splits.** One shared plant is enough for `SAME_PLANT`. A label does not say which plant made a given bag or vial, or how much comes from each.
- **Whether a line is running.** A label says where a product is made, not whether that line is running today.
- **Whether a substitute is safe for a patient.** `SUBSTITUTE` joins drugs in the same ATC level 4 class. It is a class, not a switch, and a pharmacist decides.
- **Anything about ownership.** The registration list says which firm registered a plant. We never checked who owns whom.

- Read: [README, Limits](../README.md#limits)

## How would a buyer use it on Monday?

We have not tried RxTwin with a hospital buyer. This is how the tools fit the jobs we wrote them for.

- **Before switching to a backup:** the "Check a backup" panel on `/app/`, or `.venv/bin/python -m rxtwin check <current NDC> --against <backup NDC> --date <YYYY-MM-DD>`.
- **A whole backup list:** paste the pairs or load a CSV on `/app/` ("Backup list"), or `.venv/bin/python -m rxtwin backup-list pairs.csv`, where each line is `current,backup`. A product that is not in the store comes back as `NOT_FOUND` on its own row, and the other rows still answer.
- **When a plant goes down:** `.venv/bin/python -m rxtwin exposure <plant DUNS> --date <YYYY-MM-DD>` lists the products whose label names that plant, and `.venv/bin/python -m rxtwin whatif <plant DUNS> --date <YYYY-MM-DD>` shows what breaks, on a copy of the graph that is rolled back afterwards.
- **From the buyer's own AI agent:** `claude mcp add rxtwin -- <repo>/.venv/bin/python -m rxtwin serve-mcp --store <repo>/store/rxtwin.rl`.

- Read: [README, Try it](../README.md#try-it)

## What happens when a label is wrong or late?

RxTwin reports what the label says, version by version. If a labeler files late, the graph is late too: each `MADE_AT` edge starts on the day DailyMed published that label version, not the day the plant changed. The Fenwal case shows the gap. Version 7 of the 1000 mL bag's label prints "LABEL ISSUE DATE 07/2023". Its effective date in the label file is November 25, 2025, and DailyMed published it on November 26, 2025, which is the date the store uses.

A label's print and its structured data can also disagree. Version 6 of that label, in force on the Helene date, printed Baxter's Deerfield, Illinois address while its structured data named the Marion plant. RxTwin reads the structured data.

Every answer names the set id and version behind each edge, so a buyer can open that exact label on DailyMed and check it.

- Run: `.venv/bin/python -m rxtwin history 0942-0641` (every label version and the plants each one named)
- Run: `.venv/bin/python -m rxtwin verify 0942-0641` (rechecks the labeler and plants live at openFDA and DailyMed)

## Why are some products `UNKNOWN`?

Because their label does not name a plant that makes them, and RxTwin does not guess. Of the 8,809 in-scope injectable products with a label in force today, 4,080 (46.3%) are in that position:

- 979 name a plant that packs, labels, relabels or repacks the product, but none that makes it;
- 53 name only a plant whose operation is "positron emission tomography drug production", which RxTwin does not count as making the product;
- 2,948 name no plant for the product at all.

`UNKNOWN` is not a sign of independence, and the answer says so.

- Run: `.venv/bin/python -m rxtwin who 0002-1200` prints `Status: LABEL_NAMES_NO_FACTORY`
- Read: [docs/numbers.md](numbers.md) (the query behind each count)

## How can I check that nothing was tuned after the results?

- **The freeze came first.** The questions, answer keys, prompts, tools and decision rules were committed in 3b0af13 at 00:34:56 ET on December 11, 2026. The first test tape, an attempt on Groq that was stopped and not scored, was recorded 11 seconds later, and the scored run on Cerebras started at 01:14 ET.
  - Run: `git log -1 --format='%h %ci' 3b0af13`, then read `recorded_at` in any tape under `eval/runs/test-cerebras-qwen3.8-27b-k1/tapes`.
- **The frozen files still match.** `.venv/bin/python -m eval.freeze --verify` hashes every frozen file and prints "Manifest matches", naming the files changed by a recorded amendment.
- **Every change is dated.** [eval/AMENDMENTS.md](../eval/AMENDMENTS.md) lists each change after the freeze, with its time and reason, written before the runs it affects.
- **The numbers come from the tapes.** All 270 runs are committed. `.venv/bin/python -m eval.report eval/runs/test-cerebras-qwen3.8-27b-k1` recomputes every number in docs/results.md, and `.venv/bin/python -m research.recount eval/runs/test-cerebras-qwen3.8-27b-k1` does it again with separate code.
- **New tools do not touch the old result.** Tools added after the result go in a separate file, `rxtwin/templates_v2.json`, and are judged on new questions frozen before their first run. The frozen `rxtwin/templates.json` does not change.

## What did the agent runs cost, and which model and provider?

The frozen run used `qwen-3.8-27b` on Cerebras, called through LiteLLM, once per question on each of the three agents. At Cerebras's list price ($0.99 per million input tokens, $1.49 per million output):

| Run | Calls | Cost at list price |
|---|---|---|
| Pilot, 4 dev questions | 52 | $0.44 |
| Frozen run, 270 runs | 1,032 | $5.95 |
| Opening example on the page | 19 | $0.13 |

Runs on Groq's free tier, before the move to Cerebras, cost nothing. A second model, gpt-oss-120b on Cerebras, is reported apart in docs/results.md.

Nothing else needs a model or a key. `make demo`, `make verify`, the MCP server, the API and the page all run fixed Cypher on Relate.

- Read: [docs/results.md](results.md), section "Spend"
- Run: the list-price total comes from the token counts in `eval/spend_calls.csv`
