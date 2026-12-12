# AGENTS.md

How an AI agent, or a person wiring one up, works with RxTwin.

RxTwin answers one question for a hospital buyer: does a backup drug come from the same plant as the product it replaces, on a given date? The answers come from fixed Cypher queries on one Relate 1.6.0 graph of FDA labels, the plants they name and FDA's establishment registration list. No model is involved in an answer, and no key is needed.

## Setup

```bash
git clone https://github.com/Hotragn/rxtwin && cd rxtwin
make relate   # installs Relate 1.6.0, signature checked
make setup    # Python virtual environment and packages
make demo     # one check, to confirm it works: Verdict: SAME_PLANT
```

## Connect an agent over MCP

Run from the repo root:

```bash
claude mcp add rxtwin -- "$(pwd)/.venv/bin/python" -m rxtwin serve-mcp --store "$(pwd)/store/rxtwin.rl"
claude mcp add rxtwin-cypher -- relate serve --database "$(pwd)/store/rxtwin.rl" --read-only --mcp stdio
```

`rxtwin` is the typed server. `rxtwin-cypher` is Relate's own server, for read-only Cypher. Any MCP host works the same way: start either command over stdio.

Add the project skill so the agent knows which tool answers which question:

```bash
mkdir -p .claude/skills/rxtwin-store && cp rxtwin/skill/SKILL.md .claude/skills/rxtwin-store/
```

## Which tool for which question

| Question | Tool |
|---|---|
| Is this backup made at the same plant as what I buy now? | `check_backup`, or `check_backup_list` for many pairs |
| Does this product depend on the plant an event hit? | `check_against_event` |
| Which plant does this product's label name, on a date? | `who_makes` |
| What else does this plant make? | `plant_exposure` |
| Where else can I get this drug, from a plant that is not mine and not down? | `nearest_independent_source` |
| What does an outage take down, and what is each product's nearest source? | `outage_impact` |
| Which drugs depend on a single plant? | `plants_you_cant_lose` |
| How did this product's label change over time? | `label_history` |
| Check a whole supplier letter or shortage list (up to 50 NDCs) in one call | `check_list` |
| How many products, plants or labelers; which carry the most | `store_summary` |
| Who sells this drug, with how many products each | `drug_labelers` |
| Find a product by NDC, name, labeler or drug, with the labeler's DUNS | `lookup_product`, or `find_product` |
| Anything no tool covers | `read_cypher` (reads only) |

## What the answers mean

| Verdict | Meaning |
|---|---|
| `SAME_PLANT` | Both labels name the same plant. If one goes down, so does the other. |
| `SAME_REGISTRANT` | Different plants, registered to the same firm. |
| `NO_SHARED_SOURCE` | Both labels name a plant, and they share neither a plant nor a registrant. |
| `UNKNOWN` | A label names no plant. Do not guess; say the label does not tell. |
| `NOT_FOUND` | The NDC is not in the store. |

Every answer carries `rows`, a `template_id` and `rows_sha256`, a SHA-256 hash of the rows. Quote the verdict with its path and hash, so a person can rerun the same query and compare.

## Rules for agents

- Pass a date (`on_date`, `YYYY-MM-DD`) whenever the question is about a day. Labels change over time, and each answer is for the labels in force on that date. With no date, the tools use today.
- NDCs can be pasted in common forms (`0942-0641`, `00942-0641-02`, with or without hyphens). Plants are given by their 9-digit DUNS, leading zeros kept.
- A label names the plant that makes the finished product. It does not say where the active ingredient comes from, and it does not say how supply splits between several plants. Do not claim more.
- "Different company" means a different labeler. The data does not show who owns whom; do not state ownership.
- Two events are in the store: `helene-2024` (Hurricane Helene at Baxter North Cove, 2024-09-26) and `rocky-mount-2023` (the tornado at Pfizer Rocky Mount, 2023-07-19).
- The store is opened read-only. `read_cypher` and `relate serve --read-only` refuse anything that is not a pure read.

## Example

Question: "Baxter ACD-A is on allocation after Hurricane Helene. Is Terumo BCT's ACD-A a safe backup?"

```bash
.venv/bin/python -m rxtwin check 0942-0641 --against 14537-820 --date 2024-09-26
```

The answer is `NO_SHARED_SOURCE`: on that date Terumo BCT's label names Terumo BCT's own plant (DUNS 233649834), which shares neither a plant nor a registrant with North Cove (DUNS 059140764). The command prints the path and the row hash. Over MCP, the same call is `check_backup` with `current_ndc`, `candidate_ndc` and `on_date`.

## More

- The project skill, with the graph schema and Cypher that works on this store: [rxtwin/skill/SKILL.md](rxtwin/skill/SKILL.md)
- Each Relate feature used, with commands and output: [docs/relate.md](docs/relate.md)
- Questions people ask about the project: [docs/faq.md](docs/faq.md)
