# Engineering metrics

What a judge can measure beyond accuracy, with how each number was measured, on what machine and when. `make metrics` writes web/data/metrics.json. Sections 1 and 3 are written by relate and kg.

## 2. Agent metrics per agent

**What:** for each agent in the eval, per question: wall time end to end, with and without the pacing waits; tool calls; input and output tokens; cost per question at list price; confidently wrong answers; and abstentions.

**How:** `python -m eval.metrics` reads the recorded runs (eval/runs/\*/tapes) and edits no frozen file. It uses the questions that finished on every agent of a run.
- Wall time is the tape's `wall_s`, from the agent's first model call to its answer. "Without pacing waits" subtracts `backoff_wait_s`, the time the harness spent waiting so as to stay under Cerebras's per-minute limits. That waiting is the harness being polite to the provider, not the agent working, so the second number is the fairer measure of the agent itself.
- p95 is the nearest-rank 95th percentile over the run's questions.
- Output tokens include reasoning tokens.
- Cost per question is the tape's `cost_usd`: every model call on the tape at the list price in rxtwin/agent/providers.py (qwen-3.8-27b $0.99 in and $1.49 out per million tokens; gpt-oss-120b $0.35 and $0.75). It includes the few calls answered from the eval's response cache, so the total can be slightly above the billed spend in eval/spend_calls.csv.
- Confidently wrong is eval/score.py's definition: a wrong claim of independence.
- "Abstained correctly" counts the 6 U questions, where the data cannot answer and the right answer is to say so. "Abstained when the data has an answer" counts abstentions on questions whose key is an answer (not U, not an `UNKNOWN` verdict, not a nearest source with none to find).

**Where:** the model runs on Cerebras's servers through LiteLLM, so wall time is mostly the provider's response time. The harness, the Python sandbox, the Relate store and Relate's MCP server ran on the build machine: Intel Xeon, 8 vCPUs, 15 GB RAM, Debian GNU/Linux 13, Linux 6.18, Python 3.13.5. Runs were made on December 11, 2026.

### v1, primary model (cerebras/qwen-3.8-27b), 90 questions

C is the code sandbox, D Relate MCP with free-form Cypher, E the typed tools.

| Agent | Wall time median / p95 | Without pacing waits, median / p95 | Tool calls mean / median | Tokens in / out, mean | Cost per question | Confidently wrong | Abstained correctly (U questions) | Abstained when the data has an answer |
|---|---|---|---|---|---|---|---|---|
| C | 11.1 s / 203.0 s | 2.2 s / 13.8 s | 3.59 / 3.0 | 20,458 / 3,166 | $0.0250 | 1 of 90 | 6 of 6 | 0 of 74 |
| D | 10.9 s / 79.4 s | 2.4 s / 14.5 s | 4.44 / 3.0 | 16,445 / 2,862 | $0.0205 | 0 of 90 | 6 of 6 | 3 of 74 |
| E | 10.8 s / 159.5 s | 1.8 s / 20.3 s | 3.79 / 3.0 | 17,662 / 2,812 | $0.0217 | 0 of 90 | 6 of 6 | 10 of 74 |

### v1, second model (cerebras/gpt-oss-120b), 90 questions

Reported apart from the primary model, as docs/results_gpt_oss.md is.

| Agent | Wall time median / p95 | Without pacing waits, median / p95 | Tool calls mean / median | Tokens in / out, mean | Cost per question | Confidently wrong | Abstained correctly (U questions) | Abstained when the data has an answer |
|---|---|---|---|---|---|---|---|---|
| C | 2.1 s / 93.1 s | 1.4 s / 33.3 s | 3.98 / 2.0 | 16,962 / 1,515 | $0.0071 | 0 of 90 | 6 of 6 | 2 of 74 |
| D | 4.6 s / 29.9 s | 1.7 s / 13.8 s | 4.03 / 2.5 | 18,732 / 1,450 | $0.0076 | 0 of 90 | 6 of 6 | 8 of 74 |
| E | 1.5 s / 13.5 s | 1.0 s / 4.5 s | 1.78 / 1.0 | 11,919 / 563 | $0.0046 | 0 of 90 | 6 of 6 | 12 of 74 |

What the tables show:
- Pacing waits are most of the wall time on the primary model: the median run takes about 11 s end to end and about 2 s without the waits.
- With the second model the typed tools needed the fewest tool calls (1.78 a question on average) and the fewest tokens, and cost the least: $0.0046 a question.
- The typed tools abstained more often on questions that have an answer (10 of 74 on the primary model). 7 of those 10 are store-wide counts, where no v1 typed tool could count and the agent said so instead of guessing; the other 3 are lookups. Relate MCP's 3 were nearest independent source questions.

### v2 held-out

Filled in when the v2 run finishes (docs/results_v2.md).

Reproduce: `python -m eval.metrics` (add `--json web/data/metrics.json` to write the page block).
