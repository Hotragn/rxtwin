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

## 4. Fri Dec 11, about 08:05 ET: a hard spending cap on Cerebras

- **Why:** research (claims row 110) projected the frozen run at about $5.35 at list price. About $0.6 had already gone on the pilot, the page tapes and checks. Cerebras's trial credit may be $5, and Hotragn allowed careful use of credits but never a card charge.
- **What we measured at the stop:**
  - eval/spend_calls.csv gave a list-price total of $4.18 for all fresh Cerebras calls. Prices are $0.99 in and $1.49 out per million tokens, as research quoted.
  - The run (`test-cerebras-qwen3.8-27b-k1`) had 167 of 270 tapes when it was stopped to add the cap.
- **The rule, now in code:**
  - With `RXTWIN_COST_CAP_USD=5.00`, no new run starts once the total plus a $0.30 margin for runs in flight reaches $5.00.
  - No model call is sent once the total reaches $5.00.
  - A billing or payment error from a capped provider stops everything, with no retry.
  - The run then writes `STOPPED.json` with the time, the reason and the tape count, and the wrapper does not restart it.
  - Cached responses cost nothing and are not counted.
- **What it means for the analysis:** none of the rules change. Questions run in the pre-registered seeded order, so the questions that finished are a random subset. The primary analysis already uses every question finished on all three arms, and the report gives that count. A question stopped partway (one or two arms) is left out of the paired comparisons and listed.
- **Second model:** amendment 3's gpt-oss-120b run does not start under the cap. It starts only if Hotragn lifts the cap after checking the Cerebras console.
- **Files:** rxtwin/agent/providers.py and eval/run.py. Their new hashes are in eval/amendments.json.

### 2d. Fri Dec 11: requirements.txt pins the Anthropic SDK

`anthropic==2.19.0` added, because the Anthropic option imports it (research, claims row 95). The lines are now sorted. No package used by a frozen run changed version. New hash in eval/amendments.json.

### 2e. Fri Dec 11: Groq parse errors are retried, and the judge check does not wait out a daily quota

- `make eval-check` with only a Groq key (gpt-oss-120b, arm E) got through 7 of 10 questions.
  - One request got Groq's 400 "Parsing failed. The model generated output that could not be parsed". It is now retried as a fresh sample, up to 3 times, like Groq's other tool-call parse errors.
  - After 7 runs the check sat silent for over an hour. The cause is most likely a wait for Groq's daily token quota, but not confirmed: the output was lost in a pipe buffer.
- In check mode a daily quota error now stops the run at once with a plain message, instead of waiting up to 3 hours.
- No test run changes. Files: rxtwin/agent/providers.py and eval/run.py, new hashes in eval/amendments.json.

## 5. Fri Dec 11, about 08:10 ET: the cap is lifted to finish the primary set

- **Where things stood:** the $5.00 cap of amendment 4 stopped the primary run at 13:01:31 UTC (08:01 ET). That left 192 of 270 tapes and a list-price total of $4.75 (`eval/runs/test-cerebras-qwen3.8-27b-k1/STOPPED-cap5.json`).
- **What Hotragn checked:** the Cerebras console at 07:59 ET showed "$10.60 remaining after 4.2M tokens and 781 calls", and he lifted the cap.
- **The new rule:**
  - New spend is counted from 07:59 ET (`RXTWIN_COST_SINCE_UTC=2026-12-11T12:59:00+00:00`), at list price, from eval/spend_calls.csv.
  - The hard stop is at $8.60 of new spend (`RXTWIN_COST_CAP_USD=8.60`), which leaves at least $2.00 of the balance untouched.
  - The same $0.30 margin for runs in flight applies.
  - A billing or quota error still stops everything, with no retry. No card is ever charged.
  - Calls made between 07:59 and the restart, $0.30 in all, count toward the $8.60.
- **What happens next:** the primary run resumes in the same seeded order and finishes the remaining 78 runs. Nothing in the questions, keys, prompts, tools or scoring changes.
- **The second model (amendment 3) waits until the primary finishes, and then:**
  1. Confirm gpt-oss-120b's price on Cerebras's own page.
  2. Measure cost per run on 3 dev questions on C, D and E.
  3. Start it only if its projected cost plus what is spent fits under $8.60 with room to spare.
- **Files:** rxtwin/agent/providers.py (the baseline time). Its new hash is in eval/amendments.json.

### 3a. Fri Dec 11, about 10:25 ET: gpt-oss-120b's price, before its first run

Cerebras's model page (inference-docs.cerebras.ai/models/openai-oss) says: "Pricing: $0.35 per million input tokens, $0.75 per million output tokens." It is added to the cost table, so the $8.60 stop of amendment 5 counts this model at its own price. File: rxtwin/agent/providers.py, new hash in eval/amendments.json.
