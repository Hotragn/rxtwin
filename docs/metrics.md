# Engineering metrics

What a judge can measure beyond accuracy, with how each number was measured, on what machine and when. `make metrics` writes web/data/metrics.json. Sections 1 and 3 are written by relate and kg.

## 1. Relate query speed and footprint

**What:** for every tool, with the page's preset arguments, p50 and p95 latency in Python through relate-db, in the native relate CLI and in Relate WASM in headless Chrome; the store's size; cold start to the first answer; the browser's load time and download sizes.

**How:** `make bench` (rxtwin/bench.py, tests/wasm/bench.mjs). Warm-up runs are not timed; p95 is the nearest rank. The run fails unless all three engines return the same `rows_sha256` for every call. The result is under `relate` in web/data/metrics.json; docs/relate.md (Speed) has the method.

Measured on December 11, 2026 with 2 warm-up and 10 timed runs per tool and engine (`python -m rxtwin.bench --warmup 2 --runs 10`; the default is 5 and 50, cut for time). Times in ms. Python is `Tools.run` on an open store; the CLI is a new `relate query` process per run (whole process, and the query time the CLI reports); WASM is the page's module in headless Chrome, worker round trip included. Every call returned the same `rows_sha256` in all three.

| Tool | Rows | Python p50 / p95 | CLI, whole process p50 / p95 | CLI, query only p50 / p95 | WASM in Chrome p50 / p95 |
|---|---|---|---|---|---|
| `find_product` | 10 | 55.5 / 67.9 | 262 / 288 | 51.7 / 55.7 | 105 / 113 |
| `who_makes` | 2 | 0.5 / 0.6 | 235 / 281 | 1.6 / 2.6 | 2.2 / 5.1 |
| `check_backup` | 2 | 2.6 / 2.8 | 225 / 296 | 3.9 / 4.6 | 9.0 / 10.9 |
| `check_backup_list` | 12 | 3.7 / 3.8 | 212 / 251 | 5.0 / 8.9 | 8.8 / 17.1 |
| `check_against_event` | 2 | 2.0 / 2.4 | 211 / 226 | 3.0 / 3.2 | 4.3 / 8.5 |
| `plant_exposure` | 143 | 3.9 / 4.5 | 214 / 250 | 4.3 / 8.7 | 10.4 / 11.6 |
| `nearest_independent_source` | 6 | 5.1 / 5.3 | 207 / 230 | 6.3 / 11.4 | 11.2 / 14.5 |
| `label_history` | 3 | 0.3 / 0.4 | 199 / 227 | 1.5 / 1.7 | 0.9 / 1.1 |
| `plants_you_cant_lose` | 50 | 66.9 / 70.1 | 300 / 318 | 73.8 / 88.7 | 115 / 191 |
| `outage_impact` | 93 | 1,179 / 1,282 | 1,382 / 1,476 | 1,167 / 1,228 | 2,149 / 2,670 |
| `neighbours` | 5 | 5.2 / 8.0 | 223 / 238 | 4.3 / 7.9 | 3.4 / 4.5 |
| `check_list` | 12 | 3.1 / 5.0 | 226 / 233 | 5.1 / 10.0 | 6.4 / 10.4 |
| `store_summary (top_plants)` | 10 | 19.9 / 26.9 | 213 / 251 | 22.9 / 23.1 | 40.4 / 51.1 |
| `store_summary (products_naming_no_plant)` | 1 | 36.4 / 40.5 | 259 / 292 | 39.1 / 45.5 | 274 / 278 |
| `drug_labelers` | 23 | 3.3 / 3.4 | 230 / 250 | 5.3 / 8.9 | 6.5 / 9.8 |
| `lookup_product` | 1 | 175 / 218 | 427 / 450 | 186 / 194 | 438 / 501 |
| `shared_plant_scale` | 1 | 161 / 184 | 408 / 451 | 167 / 181 | 297 / 310 |

- Store: store/rxtwin.rl is 2.1 MB (2,146,304 bytes), 11,860 nodes and 38,303 relationships.
- Cold start to the first answer (`who_makes` 0942-0641 in a new process, median of 5): Python 285 ms, relate CLI 197 ms.
- The browser: loading Relate WASM and building the graph from web/data/graph.json took 7.7 s, and the first answer came 7.9 s after the page started the module (one run, served from localhost). It downloads graph.json, 8.9 MB (0.9 MB gzipped), and the Relate WASM binary, 9.5 MB (3.4 MB gzipped).
- Machine: Intel(R) Xeon(R) Processor, 8 cores, 16,002 MB RAM, Linux-6.18.67+-x86_64-with-glibc2.41, Python 3.13.5, Relate v1.6.0, headless Chrome/156.0.8078.47. Measured 2026-12-11 19:01 (UTC-0500), 2 warm-up and 10 timed runs per tool and engine.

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

### v2 held-out (cerebras/qwen-3.8-27b), 42 questions

C is the code sandbox, D Relate MCP, E2 the typed tools plus the four v2 tools (docs/results_v2.md).

| Agent | Wall time median / p95 | Without pacing waits, median / p95 | Tool calls mean / median | Tokens in / out, mean | Cost per question | Confidently wrong | Abstained correctly (U questions) | Abstained when the data has an answer |
|---|---|---|---|---|---|---|---|---|
| C | 10.3 s / 186.2 s | 2.9 s / 97.8 s | 3.57 / 2.5 | 19,769 / 2,595 | $0.0234 | 0 of 42 | 3 of 3 | 0 of 35 |
| D | 12.0 s / 52.1 s | 2.2 s / 8.1 s | 4.36 / 3.0 | 17,424 / 2,656 | $0.0212 | 0 of 42 | 3 of 3 | 1 of 35 |
| E2 | 20.0 s / 96.5 s | 2.7 s / 91.3 s | 2.55 / 2.0 | 15,952 / 1,461 | $0.0180 | 0 of 42 | 3 of 3 | 0 of 35 |

With the v2 tools the typed tools used the fewest tool calls (2.55 a question on average) and the fewest tokens, and cost the least per question ($0.0180). Two E2 runs (v2-KS05 and v2-L02) each had one model call that hung at the provider for over 600 seconds before LiteLLM's retry went through; the p95 without pacing waits (91.3 s) is the next slowest run, v2-KS01.

Reproduce: `python -m eval.metrics` (add `--json web/data/metrics.json` to write the page block).
