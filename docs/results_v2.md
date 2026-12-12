# Eval results, v2: new tools, judged on new questions

v1 comes first and is unchanged. v2 is reported apart, as a before and after, under its own pre-registration (eval/PREREGISTRATION_v2.md), frozen before the new tools existed.

## Before: v1, as published

From docs/results.md, word for word in its numbers. One model (qwen-3.8-27b on Cerebras), 90 frozen test questions, once each.

| Agent | Correct |
|---|---|
| Code sandbox (C) | 84 of 90 |
| Relate MCP with free-form Cypher (D) | 82 of 90 |
| Typed tools (E) | 73 of 90 |

- Typed tools minus code sandbox: -12.2 points (-26.7 to -1.1), **"Sandbox wins"**.
- Relate MCP minus code sandbox: -2.2 points (-9.0 to +3.6), **"Tie"**.
- The typed tools lost mostly on store-wide counts (0 of 8), where no typed tool counted over the whole store, and on two letter items, where checking 12 products one call at a time ran out of the 10-call budget.

## What changed for v2

The v1 run showed three gaps in the typed tools. I added four tools for those buyer jobs, in rxtwin/templates_v2.json, built from the jobs and not from the wording of the questions v1 missed:
- `check_list`: up to 50 products in one call, against a date, an event or a plant;
- `store_summary`: named counts over the whole store as of a date;
- `drug_labelers`: every labeler selling a drug, with product counts and DUNS numbers;
- `lookup_product`: a product lookup that returns the labeler's DUNS.

Arm E2 is the nine v1 tools plus these four, with the same 10-call budget. The code sandbox (C) and Relate MCP (D) did not change, nor did the model, the prompts' shared data notes, the wall limit or the scorer.

## How v2 was kept honest

- The 42 held-out questions were generated with a new seed and frozen (e58fedc) before the new tools existed. None is about a drug any v1 question used. Every key was computed twice, in Python and in Cypher, with 0 disagreements.
- E2's tools, prompt and schemas were frozen (83044d6) on the final tool files before the first scored v2 run. The tools were written without opening the question file.
- eval/AMENDMENTS_v2.md records every change after the freeze: a first start on a tool file that had changed after the freeze, stopped after 5 runs and never scored (1, 1a); and the time stop moved from 17:30 to 19:20 ET because the machine paused for 53 minutes (2).
- Before the time stop moved, I saw two v2 scores in the run log while checking where a stopped run had got to (D on v2-N03 and C on v2-N02, both correct). That is written in amendment 2. Nothing else was read before the run ended.

## After: v2 held-out

**Result.** On 42 new held-out questions (42 of 42 finished on all three agents), one model (qwen-3.8-27b on Cerebras) got 40 right with the code sandbox, 38 with Relate MCP and free-form Cypher, and 36 with the typed tools plus the four v2 tools (E2). Under the pre-registered rule both comparisons are a **tie**: E2 minus code sandbox -9.5 points (-21.2 to 0.0), Relate MCP minus code sandbox -4.8 points (-12.2 to 0.0). In v1 the typed tools against the code sandbox read "Sandbox wins"; on new questions with the new tools it reads "Tie". These are different questions, so this is a before and after, not a test of the change.

What that means, plainly:

- Both intervals end exactly at 0.0, so both contain 0 and the rule says "tie". 12.7% of the bootstrap resamples for E2 and 12.8% for Relate MCP land at or above 0.
- E2 was never right where the code sandbox was wrong; the code sandbox was right and E2 wrong on 4 questions (McNemar p 0.125, 0.25 after Holm's adjustment).
- E2 matched the code sandbox on every graph pattern and on the new list checks (29 of 29), and got 3 of 6 store-wide counts, where v1's typed tools got 0 of 8.
- No agent gave a confidently wrong answer, and all three abstained correctly on all 3 questions the data cannot answer.

| | |
|---|---|
| Model | `cerebras/qwen-3.8-27b`, through LiteLLM, k = 1 |
| Questions | 42 held-out questions, 42 of 42 finished on all three agents (126 of 126 runs) |
| Order | sorted by SHA-256 of `rxtwin-v2-order-2026-12-11|<question id>` |
| Run id | `v2-cerebras-qwen3.8-27b-k1` |
| Pre-registration | eval/PREREGISTRATION_v2.md, eval/manifest_v2.json, eval/AMENDMENTS_v2.md |

### Accuracy (N = 42 per agent)

| Agent | Correct | Accuracy | 95% Wilson interval |
|---|---|---|---|
| Code sandbox (C) | 40 of 42 | 95.2% | 84.2% to 98.7% |
| Relate MCP with free-form Cypher (D) | 38 of 42 | 90.5% | 77.9% to 96.2% |
| Typed tools v2 (E2) | 36 of 42 | 85.7% | 72.2% to 93.3% |

### The two pre-registered comparisons (N = 42 questions, 36 clusters)

| Comparison | Difference (points) | 95% bootstrap interval, clustered by drug | McNemar b / c | p (Holm) | Pre-registered words |
|---|---|---|---|---|---|
| Typed tools v2 minus code sandbox (E2 - C) | -9.5 | -21.2 to 0.0 | 0 / 4 | 0.25 | Tie |
| Relate MCP minus code sandbox (D - C) | -4.8 | -12.2 to 0.0 | 0 / 2 | 0.50 | Tie |

10,000 resamples, seed 20261210, the same code as v1. b counts questions the graph agent got right and the code sandbox got wrong; c counts the reverse.

### By pattern

| Pattern | N | Code sandbox | Relate MCP | Typed tools v2 | What I expected |
|---|---|---|---|---|---|
| Backup verdict | 8 | 8 | 8 | 8 | graph should win or tie |
| Nearest independent source | 5 | 5 | 4 | 5 | graph should win |
| Plant exposure | 3 | 3 | 3 | 3 | graph should win or tie |
| Label in force on a date | 3 | 3 | 3 | 3 | graph should win or tie |
| Data cannot answer (abstain) | 3 | 3 | 3 | 3 | graph should win or tie |
| List checks (new) | 7 | 7 | 7 | 7 | tie |
| Lookups | 7 | 5 | 4 | 4 | tie |
| Store-wide counts | 6 | 6 | 6 | 3 | tie |

The 6 questions E2 got wrong:
- **3 store-wide counts.** On v2-KS01 (products whose label in force on 2024-09-26 named no plant) E2 called `store_summary` and answered 2,953; the key is 5,025. On v2-KS03 (plants named by a label in force on 2024-09-26) it answered 374; the key is 373. On v2-KS05 (how many products Novo Nordisk has) one model call hung at the provider for 605 seconds before LiteLLM's retry, so the run passed the 300-second wall limit and is scored wrong, as in v1. On v2-KS01 the question and its key disagree: under docs/schema.md, a product whose label in force that day names no factory is the tool's 2,953, which is E2's answer; the key, 5,025, also counts the 2,072 products with no label on record that day. It stays scored wrong, as pre-registered. On v2-KS03 the tool was right and the agent was not: `store_summary`'s plants by country add up to 373, and E2 added them up to 374.
- **3 labeler lookups** (v2-KL01, v2-KL04, v2-KL07). E2 found the right DUNS with `lookup_product` each time but put the product's NDC in the keys next to it, and the scorer wants the DUNS alone, as in v1. The code sandbox and Relate MCP also missed v2-KL04 and v2-KL07, and Relate MCP missed v2-KL01.

Relate MCP's fourth miss was v2-N05, a nearest independent source question.

### Secondary measures (N = 42 per agent)

| Agent | Confidently wrong | Abstained correctly (U, N = 3) | Cited keys found in its own tool output | Mean tool calls | Tokens in / out | Outcomes |
|---|---|---|---|---|---|---|
| Code sandbox (C) | 0 | 3 of 3 | 119 of 120 | 3.6 | 830,287 / 108,993 | answered 42 |
| Relate MCP (D) | 0 | 3 of 3 | 129 of 135 | 4.4 | 731,797 / 111,549 | answered 42 |
| Typed tools v2 (E2) | 0 | 3 of 3 | 128 of 131 | 2.5 | 669,965 / 61,365 | answered 41, out of time 1 |

"Confidently wrong" is the pre-registered definition: a wrong claim of independence.

### Agent metrics (N = 42 per agent)

| Agent | Wall time median / p95 | Without pacing waits, median / p95 | Tool calls mean / median | Tokens in / out, mean | Cost per question | Confidently wrong | Abstained correctly (U questions) | Abstained when the data has an answer |
|---|---|---|---|---|---|---|---|---|
| C | 10.3 s / 186.2 s | 2.9 s / 97.8 s | 3.57 / 2.5 | 19,769 / 2,595 | $0.0234 | 0 of 42 | 3 of 3 | 0 of 35 |
| D | 12.0 s / 52.1 s | 2.2 s / 8.1 s | 4.36 / 3.0 | 17,424 / 2,656 | $0.0212 | 0 of 42 | 3 of 3 | 1 of 35 |
| E2 | 20.0 s / 96.5 s | 2.7 s / 91.3 s | 2.55 / 2.0 | 15,952 / 1,461 | $0.0180 | 0 of 42 | 3 of 3 | 0 of 35 |


Method and machine: docs/metrics.md. Wall time is mostly the provider's response time and the harness's pacing waits.

## Retest on questions I had already seen (not a result)

After the held-out set finished at 19:07 ET, E2 ran on the 28 v1 test questions in the patterns the new tools target, as amendment 2 allowed when the held-out set finished before 19:20. A 19:15 note said to skip it to save budget, but it had already finished at 19:13, for $0.46. It is shown here as pre-registered: next to v1's results on the same questions, with no interval, no test and no decision words. These questions were seen before the tools were built, so this shows only whether the tools do what they were built for.

| Pattern | Questions | Typed tools v2 (retest) | Typed tools in v1 | Code sandbox in v1 |
|---|---|---|---|---|
| Lookups | 16 | 10 | 9 | 12 |
| Store-wide counts | 8 | 4 | 0 | 7 |
| Company letter items | 4 | 4 | 2 | 4 |

## Spend

Cerebras list price for qwen-3.8-27b ($0.99 per million input tokens, $1.49 per million output), from eval/spend_calls.csv. Calls answered from the eval's own response cache are never sent, so they cost nothing.

| Run | Calls | Input tokens | Output tokens | Cost at list price |
|---|---|---|---|---|
| Cost checks on v2 dev questions | 43 | 211,350 | 40,097 | $0.27 |
| Held-out set (includes the 5 runs set aside under amendment 1) | 493 | 2,341,526 | 299,551 | $2.76 |
| Retest | 72 | 383,159 | 55,893 | $0.46 |
| v2 total | 608 | 2,936,035 | 395,541 | $3.50 |

New spend since the 07:59 ET console reading, everything included: $7.34 of the $8.60 stop. v2 stayed under its own $8.00 stop.

## Reproduce

```
python -m eval.freeze_v2 --verify                                   # v2 files match the v2 manifest
python -m research.check_v2 --set eval/sets_v2/v2.jsonl              # the honesty rules
python -m eval.report_v2 eval/runs/v2-cerebras-qwen3.8-27b-k1        # every held-out number here
python -m eval.report_v2 eval/runs/v2retest-cerebras-qwen3.8-27b-k1 --retest
python -m eval.metrics                                               # the agent metrics
```
