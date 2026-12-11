# Eval results

**Result.** One model (qwen-3.8-27b on Cerebras) answered 90 frozen test questions three ways, once each. The code sandbox got 84 right, Relate MCP with free-form Cypher 82, and my typed tools 73. Under the rule I wrote before the run, typed tools against the code sandbox reads **"Sandbox wins"**: the difference is -12.2 points with a 95% interval of -26.7 to -1.1. Relate MCP against the code sandbox is a **tie**: -2.2 points, -9.0 to +3.6.

What that means, plainly:

- The upper end of the typed tools interval is close to 0. With the pre-registered seed, 2.4% of the 10,000 bootstrap resamples land at or above 0. The same code run with seeds 0 to 199 gives a tie for 8 of the 200 seeds. I apply the rule as written, with the seed I fixed in advance, so the result is "Sandbox wins".
- The McNemar test agrees. The code sandbox was right and the typed tools wrong on 12 questions, the reverse on 1. Exact p is 0.0034, 0.0068 after Holm's adjustment for the two comparisons.
- 7 of those 12 questions are store-wide counts, the one pattern where the pre-registration predicted "sandbox should win". No typed tool counts over the whole store, so the typed tools got 0 of the 8.
- On the graph patterns the typed tools matched or beat the code sandbox: backup verdicts, label in force on a date, plant exposure, abstention, and nearest independent source (12 of 12, against 11 of 12).

The pre-registration is eval/PREREGISTRATION.md, frozen in commit 3b0af13 before any test run. Every change after the freeze is a dated entry in eval/AMENDMENTS.md (listed at the end). Every run is a tape in eval/runs/test-cerebras-qwen3.8-27b-k1/tapes, and research recounted all of them independently (`python -m research.recount eval/runs/test-cerebras-qwen3.8-27b-k1`) with the same numbers.

How the eval works is in docs/method.md.

## The run

| | |
|---|---|
| Model | `cerebras/qwen-3.8-27b`, through LiteLLM |
| Questions | 90 test questions, all finished on all three agents (270 of 270 runs) |
| Runs per question | 1 (k = 1) |
| Store | store v2, hash recorded in eval/manifest.json |
| Run id | `test-cerebras-qwen3.8-27b-k1` |
| Order | sorted by SHA-256 of `rxtwin-order-2026-12-11|<question id>`, as pre-registered |

One earlier attempt on Groq's free tier (run id `test-qwen3.8-27b-k1`) stopped after one tool call on its first question, when Groq refused the request for its output limit. That tape is kept on disk with outcome `provider_limit` and is not scored (amendment 1).

Questions that stopped with a provider limit in the scored run: 0 on every agent. So the pre-registered sensitivity analysis (only questions with no provider limit) is the same as the primary one.

## Accuracy

| Agent | Correct | Accuracy | 95% Wilson interval |
|---|---|---|---|
| Code sandbox (C) | 84 of 90 | 93.3% | 86.2% to 96.9% |
| Relate MCP with free-form Cypher (D) | 82 of 90 | 91.1% | 83.4% to 95.4% |
| Typed tools (E) | 73 of 90 | 81.1% | 71.8% to 87.9% |

## The two pre-registered comparisons

| Comparison | Difference (points) | 95% bootstrap interval, clustered by drug | McNemar b / c | p (Holm) | Pre-registered words |
|---|---|---|---|---|---|
| Typed tools minus code sandbox (E - C) | -12.2 | -26.7 to -1.1 | 1 / 12 | 0.0068 | Sandbox wins |
| Relate MCP minus code sandbox (D - C) | -2.2 | -9.0 to +3.6 | 3 / 5 | 0.73 | Tie |

The bootstrap resamples 76 clusters (one per drug, one per plant, one per letter, and one for the 8 store-wide counts together), 10,000 times, seed 20261210. In the McNemar column, b counts questions the graph agent got right and the code sandbox got wrong; c counts the reverse.

The rule, as written before the run: a graph agent wins if the difference is at least 10 points and the interval's lower end is above 0; wins modestly if the difference is under 10 points and the lower end is above 0; it is a tie if the interval contains 0; and the sandbox wins if the upper end is below 0.

## By pattern

| Pattern | Questions | Code sandbox | Relate MCP | Typed tools | What we expected |
|---|---|---|---|---|---|
| Backup verdict | 28 | 28 | 28 | 28 | graph should win or tie |
| Nearest independent source | 12 | 11 | 9 | 12 | graph should win |
| Plant exposure | 8 | 8 | 8 | 8 | graph should win or tie |
| Label in force on a date | 8 | 8 | 8 | 8 | graph should win or tie |
| Data cannot answer (abstain) | 6 | 6 | 6 | 6 | graph should win or tie |
| Company letter items | 4 | 4 | 4 | 2 | tie |
| Lookups | 16 | 12 | 11 | 9 | tie |
| Store-wide counts | 8 | 7 | 8 | 0 | sandbox should win |

The 12 questions the code sandbox got right and the typed tools got wrong:

- **7 store-wide counts** (test-KS02 to test-KS08), for example "How many products in the store have a label in force today that names at least one factory?". The typed tools are built for one product, one drug or one plant at a time. On 7 of the 8 the model said so and gave no count; on test-KS04 it ended without submitting an answer.
- **3 lookups.** On test-KL05 (how many labelers sell furosemide injection) the typed tools answered 16; the key is 28. On test-KL13 and test-KL16 (a product's labeler and its DUNS number) the scorer wants the DUNS alone. On test-KL16 the typed tools also put the NDC in the keys, and on test-KL13 they said no tool returns the labeler's DUNS. Relate MCP lost both of these the same way, by putting the labeler's name in the keys next to the DUNS.
- **2 letter items** (test-X01 and test-X02, the Pfizer Rocky Mount letter on the date of the tornado and today). The typed tools checked the 12 products one call at a time, ran out of their 10 tool calls before the last three, and listed 9 of 12. The code sandbox and Relate MCP checked all 12 in one query.

The 1 question the typed tools got right and the code sandbox got wrong is test-N11: the code sandbox picked 11994-017 as an independent source for 11994-011, but the two share a Lantheus plant (DUNS 176786812). That is the code sandbox's one confidently wrong answer.

## Secondary measures

| Agent | Confidently wrong | Abstained correctly | Cited keys found in its own tool output | Mean tool calls | Tokens in / out | Median wall time | Outcomes |
|---|---|---|---|---|---|---|---|
| Code sandbox (C) | 1 | 6 of 6 | 243 of 243 | 3.6 | 1,841,209 / 284,907 | 11 s | answered 90 |
| Relate MCP (D) | 0 | 6 of 6 | 246 of 257 | 4.4 | 1,480,051 / 257,540 | 11 s | answered 90 |
| Typed tools (E) | 0 | 6 of 6 | 293 of 294 | 3.8 | 1,589,540 / 253,064 | 11 s | answered 89, no answer submitted 1 |

"Confidently wrong" means a wrong claim of independence: `NO_SHARED_SOURCE` when the key is a shared plant, a shared registrant or `UNKNOWN`, or a backup pick that is not independent of the product that went down. Neither graph agent gave one. The code sandbox gave one (test-N11). It does not change the pre-registered result.

## What was not tested

- **The reliability rule.** The round 4 plan's rule ("E beats C on pass^3 by 10 points or more ...") needs three runs per question. I ran one, so the rule was not tested, and I do not report a k = 1 version of it.
- **A second model** is running now (gpt-oss-120b on Cerebras, same questions, same three agents, k = 1, amendment 3). It is reported apart from this result, below, when it finishes.

## Spend

All prices are Cerebras list prices from the token counts in eval/spend_calls.csv (fresh calls only: calls answered from the eval's own response cache are never sent, so they cost nothing). qwen-3.8-27b is $0.99 per million input tokens and $1.49 per million output.

| Run | Calls | Input tokens | Output tokens | Cost at list price |
|---|---|---|---|---|
| Pilot, 4 dev questions | 52 | 352,428 | 58,150 | $0.44 |
| Frozen run, 270 runs | 1,032 | 4,830,160 | 780,974 | $5.95 |
| Opening example on the page | 19 | 89,383 | 27,122 | $0.13 |
| Total | 1,103 | 5,271,971 | 866,246 | $6.51 |

The Groq runs before the move to Cerebras were on Groq's free tier and cost nothing. The spending stop (amendment 5) is $8.60 of new spend at list price from the Cerebras console reading on the morning of December 11; the primary run's share of that new spend was $2.05.

## Amendments

All in eval/AMENDMENTS.md, each dated and written before the runs it affects.

1. Output tokens capped at 1,000 per model turn, for Groq's output limit. One aborted Groq tape is kept, not scored.
2. The primary run moves from Groq to Cerebras, same model, with a response cache; the provider-limit sensitivity analysis is added.
   - 2a. Repeat runs are new samples, not cache replays.
   - 2b. The judge check (`make eval-check`) uses a fresh cache.
   - 2c. The default model for a judge with only a Groq key is gpt-oss-120b.
   - 2d. requirements.txt pins the Anthropic SDK.
   - 2e. Groq parse errors are retried, and the judge check does not wait out a daily quota.
3. Second model, gpt-oss-120b on all three agents, reported apart.
   - 3a. gpt-oss-120b's Cerebras price added to the cost table before its first run.
4. A hard spending cap of $5.00 on Cerebras. The run stopped at it with 192 of 270 runs done.
5. The cap is lifted to finish the primary set, with a new stop at $8.60 of new spend. The run resumed in the same seeded order and finished all 270.

`python -m eval.freeze --verify` checks that every frozen file still matches its hash, or a hash recorded by one of these amendments.

## Reproduce

```
make eval-check                                   # 10 pre-registered check questions on C, D and E with your key
python -m eval.report eval/runs/test-cerebras-qwen3.8-27b-k1   # every number on this page from the tapes
python -m eval.freeze --verify                    # frozen files match the manifest
make replay                                       # replays the page's recorded runs with hash checks
```

December 11, 17:24 ET: four prose sentences changed to the author's voice; no number or table changed since c9c9101.
