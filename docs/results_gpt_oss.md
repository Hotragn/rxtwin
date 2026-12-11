# Second model: gpt-oss-120b on the same questions

This is the second-model run that eval/AMENDMENTS.md (amendment 3) set up before it started. It is reported apart from the primary result in docs/results.md and is never pooled with it. The primary result does not change.

**Result.** gpt-oss-120b on Cerebras answered the same 90 frozen test questions three ways, once each. The code sandbox got 83 right, Relate MCP with free-form Cypher 76, and the typed tools 75. Under the pre-registered rule both comparisons are a **tie**: typed tools minus code sandbox -8.9 points (-26.9 to +7.1), Relate MCP minus code sandbox -7.8 points (-15.8 to 0.0).

What that means, plainly:

- The Relate MCP interval's upper end is 0.0, so it contains 0 and the rule says "tie". 3.0% of the bootstrap resamples are at or above 0, so this tie sits close to "sandbox wins".
- The typed tools interval is wide and clearly contains 0 (21.2% of resamples at or above 0).
- The same pattern as the primary model: the typed tools got 0 of 8 store-wide counts and were right on every backup verdict, nearest independent source, plant exposure, label in force and abstention question (62 of 62). With this model the typed tools were the only agent to get all 12 nearest independent source questions right; the code sandbox got 9 and Relate MCP 3.

## The run

| | |
|---|---|
| Model | `cerebras/gpt-oss-120b`, through LiteLLM |
| Questions | the 90 frozen test questions, all finished on all three agents (270 of 270 runs) |
| Runs per question | 1 (k = 1) |
| Order | the same seeded order as the primary run |
| Run id | `test-cerebras-gpt-oss-120b-k1` |

Before the run, 3 dev questions on each agent measured the cost (run `pilot-cerebras-gpt-oss`: 9 of 9 correct, $0.051).

## Accuracy

| Agent | Correct | Accuracy | 95% Wilson interval |
|---|---|---|---|
| Code sandbox (C) | 83 of 90 | 92.2% | 84.8% to 96.2% |
| Relate MCP with free-form Cypher (D) | 76 of 90 | 84.4% | 75.6% to 90.5% |
| Typed tools (E) | 75 of 90 | 83.3% | 74.3% to 89.6% |

## The two comparisons

| Comparison | Difference (points) | 95% bootstrap interval, clustered by drug | McNemar b / c | p (Holm) | Pre-registered words |
|---|---|---|---|---|---|
| Typed tools minus code sandbox (E - C) | -8.9 | -26.9 to +7.1 | 7 / 15 | 0.185 | Tie |
| Relate MCP minus code sandbox (D - C) | -7.8 | -15.8 to 0.0 | 3 / 10 | 0.185 | Tie |

Same statistics as the primary run: 76 clusters, 10,000 resamples, seed 20261210, exact McNemar with Holm's adjustment. b counts questions the graph agent got right and the code sandbox got wrong; c counts the reverse.

## By pattern

| Pattern | Questions | Code sandbox | Relate MCP | Typed tools |
|---|---|---|---|---|
| Backup verdict | 28 | 27 | 25 | 28 |
| Nearest independent source | 12 | 9 | 3 | 12 |
| Plant exposure | 8 | 8 | 7 | 8 |
| Label in force on a date | 8 | 8 | 7 | 8 |
| Data cannot answer (abstain) | 6 | 6 | 6 | 6 |
| Company letter items | 4 | 3 | 4 | 2 |
| Lookups | 16 | 14 | 16 | 11 |
| Store-wide counts | 8 | 8 | 8 | 0 |

Where the code sandbox and the typed tools differed: the code sandbox alone was right on 15 questions (8 store-wide counts, 5 lookups, 2 letter items); the typed tools alone on 7 (3 nearest independent source, 2 lookups, 1 backup verdict, 1 letter item).

Where the code sandbox and Relate MCP differed: the code sandbox alone was right on 10 (6 nearest independent source, 2 backup verdicts, 1 plant exposure, 1 label in force); Relate MCP alone on 3 (2 lookups, 1 letter item).

## Secondary measures

| Agent | Confidently wrong | Abstained correctly | Cited keys found in its own tool output | Mean tool calls | Tokens in / out | Outcomes |
|---|---|---|---|---|---|---|
| Code sandbox (C) | 0 | 6 of 6 | 126 of 129 | 4.0 | 1,526,622 / 136,331 | answered 88, out of time 1, no answer submitted 1 |
| Relate MCP (D) | 0 | 6 of 6 | 130 of 141 | 4.0 | 1,685,854 / 130,519 | answered 85, out of tool calls 2, out of time 1, no answer submitted 2 |
| Typed tools (E) | 0 | 6 of 6 | 133 of 134 | 1.8 | 1,072,687 / 50,639 | answered 90 |

"Confidently wrong" is the pre-registered definition: a wrong claim of independence (`NO_SHARED_SOURCE` when the key is a shared plant, a shared registrant or `UNKNOWN`, or a backup pick that is not independent of the product that went down). No agent gave one with this model.

The code sandbox's one run out of time (test-B16) was one model call that hung for 610 seconds at the provider before LiteLLM's retry went through. Waiting on a hung call counts toward the 300-second wall limit, as in the primary run, so the run is scored wrong.

The median run took 1.0 to 1.7 seconds of work per agent, leaving out time spent waiting on rate limits.

## Spend

At Cerebras's list price for gpt-oss-120b, $0.35 per million input tokens and $0.75 per million output (Cerebras's model page), from eval/spend_calls.csv. Calls answered from the eval's own response cache are never sent, so they cost nothing.

| Run | Calls | Input tokens | Output tokens | Cost at list price |
|---|---|---|---|---|
| Cost measurement, 3 dev questions | 35 | 119,144 | 12,043 | $0.05 |
| Frozen run, 270 runs | 1,287 | 4,285,163 | 317,489 | $1.74 |

## Reproduce

```
python -m eval.report eval/runs/test-cerebras-gpt-oss-120b-k1
```
