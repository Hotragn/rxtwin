# Amendments after the freeze

The freeze is commit 3b0af13 (eval/manifest.json). Each change after it is listed here with its time and reason. `python -m eval.freeze --verify` accepts a changed file only if eval/amendments.json lists its new SHA-256.

## 1. Fri Dec 11, about 00:40 ET: output tokens capped at 1,000 per model turn

- **What happened:** the first test-set run (arm C, test-U06, run id `test-qwen3.8-27b-k1`) stopped after one tool call. Groq refused the request: "Request too large for model `qwen/qwen3.8-27b` ... on output tokens per minute (OTPM): Limit 1000, Requested 3315. The request's expected output tokens exceed the enforced limit; reduce max_tokens". The pilot on Thursday did not meet this limit.
- **Why it is a harness problem:** the harness asked for up to 8,192 output tokens a turn, and Groq's free tier allows 1,000 a minute for this model. Every later run on every arm could fail the same way, before the agent gives any answer.
- **The change:** every arm now runs with `--option max_output_tokens=1000`. `rxtwin/agent/providers.py` now turns that option into an integer (one line). `eval/freeze.py --verify` now accepts a changed file whose new SHA-256 is listed in eval/amendments.json, and names the amendment. In the pilot, whole runs used 129 to 424 output tokens, so the cap should rarely bind. Any run that hits it ends with stop reason `length`, and that is counted.
- **What did not change:** questions, keys, prompts, tool schemas, scoring, the store, the model and the run order.
- **The aborted run** stays on disk as `eval/runs/test-qwen3.8-27b-k1` (one tape, outcome `provider_limit`) and is reported in docs/results.md. The frozen run restarts from the first question in the seeded order as `test-qwen3.8-27b-k1-mt1000`.

## 2. Fri Dec 11, about 01:20 ET: the primary run moves to Cerebras, with a response cache; sensitivity analysis added

Written before any test-set run on Cerebras.

- **Provider:** Hotragn put a Cerebras key on the box. The primary model stays qwen3.8-27b, now as `cerebras/qwen-3.8-27b`. PREREGISTRATION.md already allowed this switch, and the provider is on every tape.
  - Cerebras's response headers on Fri 01:10 ET gave these limits for it: 450 requests and 150,000 tokens a minute, 9,000,000 tokens an hour, 216,000,000 tokens a day.
- **Output cap:** amendment 1's 1,000-token cap was for Groq's output-per-minute limit. Cerebras has no such limit, so the Cerebras run uses the frozen default (8,192 tokens a turn), with no `max_output_tokens` option. The integer conversion from amendment 1 stays.
- **The Groq attempt:** `eval/runs/test-qwen3.8-27b-k1` holds one tape (arm C, test-U06, `provider_limit`). It is reported in docs/results.md and is not part of any analysis.
- **Sensitivity analysis, pre-registered now:**
  - The co-primary comparisons (E minus C, D minus C) are also reported over only the questions with no `provider_limit` outcome on any arm. That sits next to the all-questions result.
  - The number of `provider_limit` outcomes per arm is reported too.
  - The primary analysis is unchanged: all questions that finished on all three arms, with `provider_limit` counted as not correct.
- **Harness changes that do not change what the model sees:**
  - A disk cache of model responses, keyed by SHA-256 of (provider and model, messages, tools, parameters). A resumed run never calls the model twice for the same request.
  - Pacing from the provider's own rate-limit headers. Waits do not count toward the 300-second wall limit, the same as other provider waits.
  - A per-call log of tokens and rate-limit headers in eval/spend_calls.csv.
  - Spend totals in eval/spend.csv leave out cached responses.
  - Files changed: rxtwin/agent/providers.py, rxtwin/agent/loop.py, eval/run.py. Their new hashes are in eval/amendments.json.
- **Prompt length:** the shared prompt is not trimmed. Cerebras's per-minute token limit is far above any single request, so there is no reason to change it.
- **Runs per question:** k = 1. The pass^3 reliability rule needs k = 3, so it is not tested, and we will say so.
- **Workers:** 3 questions run in parallel. The order is still the seeded one, so a cut-off run is still close to a random subset.
- **Pilot first:** 4 dev questions on C, D and E on Cerebras, to check the harness and the quota, before the test set.
- **Second model:** gpt-oss-120b on all three arms, k = 1, only after the primary finishes and only within free limits. It gets its own dated amendment before it starts and is reported apart from the primary.

### 2a. Fri Dec 11, about 01:40 ET: repeat runs are new samples, not cache replays

- **What happened:** the cache key did not include the run number. Recording the page's five no-tools runs of the opening question, runs 2 to 5 came back from the cache as copies of run 1 (eval/spend_calls.csv: 4 cache hits).
- **The fix:** a run number other than 1 is now part of the cache key, so runs 2 and later are fresh samples. Run 1 keys did not change, so the frozen test run (k = 1, still going) is not affected.
- **What happened to the copies:** they are kept in `eval/runs/page-tapes/cache-replays/` and are not used. Runs 2 to 5 were recorded again as fresh samples.
- **Files:** rxtwin/agent/providers.py and rxtwin/agent/loop.py. Their new hashes are in eval/amendments.json.

## 3. Fri Dec 11: second model, gpt-oss-120b on all three arms (written before its first test run)

- **What:** the same 90 frozen test questions, arms C, D and E, k = 1, on `cerebras/gpt-oss-120b`, with the same prompts, tools, budgets, scoring and seeded order. Run id `test-cerebras-gpt-oss-120b-k1`.
- **When:** only after the primary run (qwen3.8-27b) has finished.
- **Limits:** Cerebras's response headers gave these for gpt-oss-120b (Fri, one 5-token call): 1,000 requests and 500,000 tokens a minute, 30,000,000 tokens an hour, 720,000,000 tokens a day.
- **Reporting:** apart from the primary. The pre-registered decision words are applied to it as well, but labeled as a second-model result, never pooled with the primary.
- **Why this model:** it is the other open-weight model Cerebras serves with tool calling, and it was the original pilot model on Groq. It tests whether the primary result depends on one model.
- **Nothing else changes.** No question, key, prompt, tool schema or scoring rule.

### 2b. Fri Dec 11: the judge check uses a fresh cache

`python -m eval.run --check 10` (make eval-check) now caches into its own run folder, so a judge's run always calls the judge's own model and never reads our recorded responses. This changes no test run. File: eval/run.py, new hash in eval/amendments.json.

### 2c. Fri Dec 11: the default model for a judge with only a Groq key

With no `--model`, a Groq key now selects gpt-oss-120b instead of qwen3.8-27b, because of the Groq limit in amendment 1. This only affects runs started without `--model`, such as `make eval-check`. The frozen runs name their model explicitly. File: rxtwin/agent/providers.py, new hash in eval/amendments.json.
