# How the agent eval works

This page explains how we tested whether a buying agent does better with a graph than with plain code over the same data. Every rule here was written down and hashed before the test questions were run. The results are in docs/results.md.

## The question

A hospital buyer asks an agent for a backup drug source. The agent has to find out whether the backup is made in a different plant, registered to a different firm, from the product it replaces. That fact sits in FDA labels: each label names its plants by DUNS number, and FDA's registration list ties each plant to a registrant.

We gave one model the same data three ways and asked it the same questions:

| Arm | What the agent gets | Tool calls allowed |
|---|---|---|
| C, sandbox | Python with pandas and DuckDB over the data as tables, no network | 20 |
| D, Relate's own MCP server | `relate serve --read-only --mcp stdio`, with its `read_cypher` and `get_schema` tools | 10 |
| E, typed graph tools | nine RxTwin tools (find_product, who_makes, check_backup, nearest_independent_source and the rest), each a fixed Cypher query on the same Relate store | 10 |

All three arms share:
- the same prompt skeleton
- the same data notes, word for word: what a plant link means, how dates work, the verdict rules
- the same answer tool (`submit_answer`, with fields answer, verdict, keys, count, cited_keys and unknown_reason)
- a 300-second wall limit
- the same cut of every tool result to 5,000 characters

A fourth setup, no tools at all, is used only for the page's opening example. It is not part of the scored comparison.

**Arm D's guide.** D's prompt carries the Cypher section of Relate's own skill file (the file `relate skill install` writes). That is how Relate teaches agents its Cypher, so we treat it as the fair version of the arm. We did not also run a plain D without it: the free capacity could not pay for a fourth arm.

**Arm D's gate.** Before any statement reaches Relate's MCP server, Relate's classifier (`Connection.classify`) has to call it read-only. Anything else is refused, and the refusal goes back to the model. The store is also opened read-only.

**Arm C's sandbox.** Each call runs in a separate Python process started with `python -I` under `unshare -rn`, so it has no network. Variables persist between calls. A call that runs past 30 seconds is killed, the process restarts, and the model is told its variables are gone.

## The questions

`eval/generate.py` writes the questions from the store and the CSV files it was built from. The seed is `rxtwin-2026-12-10`.

**Keys.** Every answer key is computed twice:
- once in plain Python over the tables (eval/truth.py)
- once in Cypher over the store (eval/keys_cypher.py), written separately from the tool templates

A question whose two keys disagree is dropped. On the final store, a separate cross-check of 1,500 random backup verdicts, 300 nearest-source searches and 200 plant exposures found 0 disagreements (`python -m eval.dev.xcheck data/csv store/rxtwin.rl`).

**Dev and test sets.** The split is by drug: a drug's SHA-256 decides which set it is in, so no drug appears in both. The dev set (20 questions) was used only to debug the harness. Nobody tuned anything on the test set.

**The test set (90 questions).**

| Pattern | Items | Expected before running |
|---|---|---|
| Backup verdict: `SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN` (7 each) | 28 | graph wins or ties |
| Nearest independent source | 12 | graph wins |
| Plant exposure (which products name a plant on a date) | 8 | graph wins or ties |
| Label in force on a date | 8 | graph wins or ties |
| The data cannot answer (correct answer: abstain) | 6 | graph wins or ties |
| Company letter items | 4 | tie |
| Lookups | 16 | tie |
| Store-wide counts | 8 | **sandbox wins** |

**Letter items.** The four letter items start from company documents that research checked (docs/sources.md):
- Pfizer's January 2024 list of Rocky Mount products, on the tornado date and today
- Omidria, sold from Omeros to Rayner
- the ACD-A labels in DailyMed

Their answer key is still what our graph says. The document's list is stored with the question as an outside check on the data, and no agent is graded against it.

**Size.** 85 questions give 80% power to detect a 15-point gap when a quarter of the question pairs disagree. 90 leaves room for questions that do not finish.

## The freeze, and changes after it

**What the freeze covers.** `python -m eval.freeze` hashed all of these into eval/manifest.json and eval/manifest.sha256:
- the question files
- the letters file
- each arm's rendered prompt and tool schemas
- the store's SHA-256 and the CSV folder's SHA-256
- the model and the run-order seed
- every script that generates, runs or scores

That was commit 3b0af13, before any test question was run. `python -m eval.freeze --verify` recomputes everything and compares.

**Amendments.** Changes after the freeze are listed with time and reason in eval/AMENDMENTS.md. `--verify` accepts a changed file only if eval/amendments.json lists its new hash. There are three:
1. The first test run on Groq hit Groq's free limit of 1,000 output tokens a minute for this model. We stopped and kept that tape, and it is not in any analysis.
2. The run moved to Cerebras, which the pre-registration allowed. We added a response cache, pacing and a per-call log, and pre-registered a sensitivity analysis.
3. (2a) Repeat runs had been read back from the cache. They are now new samples.

None of them changed a question, a key, a prompt, a tool schema or the scoring.

## The model, and why

**Primary model.** qwen3.8-27b, an open-weight model with tool calling.
- Hotragn ruled out paid spend, so the choice came from what free capacity could carry. The survey is in team/out/ml_capacity.md.
- Groq's free tier serves this model, but only about 200,000 tokens a day. In the Cerebras pilot, one question on all three arms took about 103,000 tokens (410,578 over 4 dev questions, eval/spend.csv).
- Cerebras serves the same model with much higher limits: 450 requests and 150,000 tokens a minute, from its own response headers.
- The run was planned for Groq and moved to Cerebras when a Cerebras key arrived. Every tape records the provider.

**Second model.** gpt-oss-120b on all three arms runs only after the primary finishes and only within free limits. It is reported apart.

**Settings.** One run per question (k = 1). The round 4 plan's reliability rule compares pass^3, the share of questions an arm gets right in all of three runs (Yao et al. 2024, arXiv:2406.12045). With one run it cannot be tested, and we say so in the results.

## The harness

The loop (rxtwin/agent/loop.py) sends the question, runs each tool call the model asks for, and stops when:
- the model calls `submit_answer`, or
- it runs out of tool calls, turns or time.

If the model stops without answering, it is reminded once to submit. Every step goes on a tape: model text, token counts, each tool call and its full result, and `rows_sha256`.

**Providers.**
- Model calls go through LiteLLM for every OpenAI-shaped provider: Groq, Cerebras, OpenRouter, NVIDIA NIM, and any vLLM or llama.cpp server.
- Gemini keeps its own REST path, because its thought signatures have to go back to the model exactly as they came.
- Anthropic keeps its official SDK, because its thinking blocks have to go back unchanged.

**Malformed tool calls.** gpt-oss sometimes writes raw Python where a tool call's JSON arguments belong, and Groq rejects the request. The rejection carries the model's text, so the harness recovers the call when it can. Tapes mark such calls as recovered.

**Cache.** Every model response is cached on disk under a SHA-256 of the provider and model, the messages, the tools and the parameters. A resumed run never pays twice for the same request. Runs after the first are new samples.

**Pacing and logs.**
- Requests are paced to stay under the per-minute limits the provider reports in its own headers.
- Time spent waiting on a provider does not count against the agent's 300 seconds.
- Each call's tokens and rate-limit headers go to eval/spend_calls.csv. Totals per run go to eval/spend.csv.

**Replay.** `python -m rxtwin.agent.replay web/data/tapes` re-runs every recorded tool call against the store and compares hashes. The page does the same in the browser.

## Scoring

eval/score.py grades the final answer:

| Question type | Correct when |
|---|---|
| Verdict | the exact verdict |
| Count | the exact count |
| List of keys | the exact set, after normalising NDC and DUNS formats |
| "Which backup" | any acceptable answer, or an abstention when none exists |
| The data cannot answer | an abstention |

**Not correct.** A run that ends without an answer counts as not correct. That covers time, budget, turns, or a request the provider refused as too large. The report counts each kind.

**Confidently wrong.** A wrong answer that claims independence: `NO_SHARED_SOURCE` when the products share a plant or registrant, or a backup pick that is not independent.

**Citation validity.** The share of an answer's cited keys that appear in that arm's own tool output. It is a simple check in the spirit of citation grading for language models (Gao et al. 2023, arXiv:2305.14627).

## Statistics

The analysis is eval/stats.py and eval/report.py.

**Primary comparisons.** Accuracy of E minus C and of D minus C, over the questions that finished on all three arms.
- Each gets a 95% paired bootstrap interval. It resamples drugs rather than single questions, because questions about one drug are not independent (Miller 2024, arXiv:2411.00640). That is 10,000 resamples with seed 20261210.
- Each also gets an exact McNemar test on the questions where the two arms disagree (McNemar 1947, Psychometrika 12:153 to 157, doi:10.1007/BF02295996). The two p-values are adjusted with Holm's step-down method.

**Decision words.** Each comparison is described in words fixed in advance:

| Words | Rule |
|---|---|
| Graph arm wins | at least 10 points ahead, and the interval's lower end above 0 |
| Wins modestly | ahead by less than 10 points, and the interval's lower end above 0 |
| Tie | the interval contains 0 |
| Sandbox wins | the interval's upper end below 0 |

**Sensitivity.** The same comparisons, restricted to questions where no arm hit a provider's per-request limit, shown next to the main result.

**Single-arm accuracy.** Wilson score intervals (Wilson 1927, Journal of the American Statistical Association 22:209 to 212, doi:10.1080/01621459.1927.10502953).

## Run it yourself

| What | Command |
|---|---|
| Check that nothing changed since the freeze | `python -m eval.freeze --verify` |
| Re-run every recorded tool call, with no key | `make replay` |
| A 10-question check with your own key (copy .env.example to .env and set one key) | `make eval-check` |
| The full set | `python -m eval.run --set test --arms C,D,E --model litellm:cerebras/qwen-3.8-27b --order-seed rxtwin-order-2026-12-11` |
| The analysis | `python -m eval.report eval/runs/<run id>` |

## What this does not show

- **Our graph against the world.** The keys come from our own data, so the eval measures whether an agent reads that data correctly, not whether the data is right. The letter items are a small outside check on the data, not on the agents.
- **Other models and larger runs.** One open-weight model, one run per question. Other models, and more runs per question, may differ.
