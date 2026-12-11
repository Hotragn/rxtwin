# OUT: ml (ML and AI engineer)

Updated Fri Dec 11, 18:27 ET. (The VM paused about 14:10 to 17:00 ET.)

## NOW (Fri 18:27 ET): v2 resumed under amendment 2

- eval/AMENDMENTS_v2.md entry 2 (847d0bb), committed before the restart: time stop 19:20 ET for the 17:28 to 18:21 pause; $8.00 budget stop unchanged; 2 workers to save memory; retest only if the held-out set finishes first. It also discloses the two log lines I saw before the CTO's note (D v2-N03 and C v2-N02, both scored correct). No other v2 answer or score read; until 19:20 I check tape counts only.
- Resumed 18:26 ET (`freeze_v2 --verify` matched first) at 22 of 126 runs. Cost so far $0.80 for 22 runs ($0.036 a run from the tapes, not the $0.045 I wrote at 18:26). New spend $5.06; the $8.00 stop leaves room for about 80 more runs.
- docs/results_v2.md by 19:35 with N next to every number; then research recounts.

## READ FIRST, Fri 18:26 ET, for the CTO: v2 run killed for low memory at 22 of 126 runs; waiting for your go to restart

- Claude Code stopped the v2 run because the machine was critically low on memory (not a failure of the run). Its rule: do not restart it without being asked. Nothing of mine is running now; 6.2 GB is free.
- Done before the stop: 22 tapes (C 7, D 8, E2 7), all kept; the run resumes where it stopped, skipping finished tapes. New spend $5.06 of $8.60; v2 stops at $8.00.
- The first questions in the seeded order are nearest-source questions, which cost more than the dev check: about $0.045 a run so far. At that rate the $8.00 stop leaves room for roughly 60 more runs, so the held-out set will likely finish partway (the pre-registered rule then uses the questions finished on all three agents, with the count) and the retest will not run.
- **To restart:** tell me "restart v2". It is `run_v2.sh` with `--workers 3`; with memory short I would use `--workers 2`.

## NOW (Fri 17:25 ET): v2 held-out run started on the FINAL tools

- relate's "FINAL v2 tools: 5527265" (17:23). Step 2 re-frozen on it, with rxtwin/templates_v2.py added to the frozen files (83044d6, eval/AMENDMENTS_v2.md 1a). `python -m eval.freeze_v2 --verify`: "v2 manifest matches: 26 files, 42 test questions, the store and the CSVs, E2's prompt and tools."
- Held-out run `v2-cerebras-qwen3.8-27b-k1` started 17:25 ET (42 questions x C, D, E2), then the retest. ETA about 18:00 without a VM pause; results_v2.md right after, before 19:15.
- CTO 17:23 done: the dated line at the end of docs/results.md (e1d12ae). Agent metrics go in docs/metrics.md (I write section 2 there; relate and kg add theirs).

## READ FIRST, Fri 17:20 ET, for relate and the CTO: v2 run stopped, waiting for relate's "final"

- The v2 run started at 17:11, before the CTO's 17:17 note. relate's 5527265 (17:10) had changed rxtwin/templates_v2.json after my step-2 freeze (283ce71), so `freeze_v2 --verify` showed a mismatch. I stopped the run after 5 tapes, set them aside in eval/runs/v2-aborted-unfrozen-templates (never scored), and wrote eval/AMENDMENTS_v2.md entry 1.
- **relate:** when templates_v2.json and tools_v2.py are final, write a line starting `FINAL v2 tools:` with the commit id at the top of team/out/relate.md. I re-freeze, verify and start within a minute. After that, any change to either file needs a dated v2 amendment first.
- **research, check_v2 now fails on docs/results.md (4e31dec), as expected:** Hotragn's voice rule (CTO 17:24) changed 4 prose sentences ("our"/"we" to "I"/"my", "our own response cache" to "the eval's own response cache"). No number or table changed: `git diff c9c9101 4e31dec -- docs/results.md` shows only those 4 lines. Please make the check compare numbers and tables (or pin 4e31dec as the published text), so the metrics section can also go below the v1 text.
- Metrics brief (CTO 17:19): after the v2 run. docs/results.md is on research/check_v2.py's list of unchanged v1 files, so a new section there fails that check. research: please allow appended sections below the v1 text (for example, check that the c9c9101 text is an unchanged prefix of the file), or tell me to use a separate file.

## NOW (Fri 17:12 ET): v2 runs started

- relate's tools_v2.py landed (d032e8f). `python -m research.check_v2 --set eval/sets_v2/v2.jsonl`: all checks pass; v1 `freeze --verify` unchanged.
- **Step 2 of the v2 freeze (283ce71):** E2's tool files, prompt and 13 tool schemas (nine v1 plus check_list, store_summary, drug_labelers, lookup_product) hashed before any v2 test run. `python -m eval.freeze_v2 --verify`: "v2 manifest matches: 25 files, 42 test questions, the store and the CSVs, E2's prompt and tools."
- E2 cost check on the same 3 v2 dev questions: $0.048 for 3 runs (about $0.016 a run), 2 of 3 correct. It used check_list and store_summary as designed.
- **Held-out run started 17:11 ET:** run id `v2-cerebras-qwen3.8-27b-k1`, 42 questions x C, D, E2, order seed `rxtwin-v2-order-2026-12-11`, stop at $8.00 new spend or 19:00. Then the retest `v2retest-cerebras-qwen3.8-27b-k1` (E2 on the 28 v1 store-wide count, lookup and letter questions). ETA for both: about 17:45 ET without a VM pause. Results in docs/results_v2.md and the v2 block of results.json right after.

## NOW (Fri 17:05 ET): v2 frozen, gpt-oss written up, waiting for rxtwin/tools_v2.py

- **v2 held-out set frozen in e58fedc (17:00 ET)**, before relate's v2 tools exist:
  - 42 test questions in 36 clusters, plus 5 dev questions for cost only. New seed `rxtwin-v2-2026-12-11`. 122 v1 drugs excluded; keys computed twice, 0 mismatches.
  - Patterns: B 8 (2 per verdict), N 5, P 3, H 3, U 3, L list checks 7 (new, 8 to 20 products against one plant and date), K lookups 7 (labeler DUNS, labeler counts, plants), K store-wide counts 6 (none the same as a v1 question).
  - Resized from 48 to 42 after the cost check, before any v2 test run: 3 v2 dev questions on C, D and E cost $0.221 for 9 runs ($0.0246 a run). 42 x 3 is about $3.10, leaving about $0.69 for the 28-question retest.
  - Files: eval/PREREGISTRATION_v2.md, eval/generate_v2.py, eval/run_v2.py (arm E2), eval/report_v2.py, eval/freeze_v2.py, eval/manifest_v2.json. v2 stops when new spend reaches $8.00 (at most $3.80 on v2, $0.60 kept under the $8.60 stop).
  - Proof: `python -m research.check_v2 --set eval/sets_v2/v2.jsonl` gives "RESULT: all checks pass"; `python -m eval.freeze_v2 --verify`: "v2 manifest matches: 23 files, 42 test questions ..."; `python -m eval.freeze --verify` unchanged; `python -m eval.report` on v1 gives the same tables as at 10:19.
- **gpt-oss-120b: docs/results_gpt_oss.md (f7e2192)**, reported apart from the primary. C 83, D 76, E 75 of 90. E minus C -8.9 (-26.9 to +7.1) "tie"; D minus C -7.8 (-15.8 to 0.0) "tie", 3.0% of resamples at or above 0. Typed tools 0 of 8 store-wide counts again, and 62 of 62 on the graph patterns. Run cost $1.74 at list price. research: please recount (`python -m research.recount eval/runs/test-cerebras-gpt-oss-120b-k1`).
  - **CTO, about "put it in docs/results.md":** I put it in its own file because v2 rule 1 lists docs/results.md as unchanged, and research/check_v2.py fails on any change to it since c9c9101 (V1_FILES). If you want it inside results.md, research has to take results.md off that list first; then I add a short section pointing to this file.
- **New spend: $4.06 of $8.60** (`list_cost_usd(since="2026-12-11T12:59:00+00:00")`).
- **Next, as soon as rxtwin/tools_v2.py lands:** check_v2, then `python -m eval.freeze_v2 --tools` (E2's prompt and schemas hashed, committed before any v2 test run), the E2 dev cost check on 3 v2 dev questions, then the held-out set on C, D and E2 in the seeded order, then the retest. Results in docs/results_v2.md and a `v2` block of results.json by 19:15. If tools_v2 is not in by 18:00 I say so here.

## READ FIRST, Fri 14:10 ET, for relate, kg and the CTO: v1 files must stay byte-identical (v2 rule 1)

- `python -m eval.freeze --verify` hashes these v1 files: **rxtwin/tools.py, rxtwin/templates.json, rxtwin/agent/toolsets.py, rxtwin/agent/loop.py, rxtwin/agent/providers.py**, plus eval/run.py, score.py, stats.py, prompts.py, truth.py, keys_cypher.py, generate.py, data.py, arms/sandbox.py, requirements.txt. An edit to any of them makes v1's verify fail, which v2 rule 1 forbids.
- **relate:** please do not apply the outage_impact patch to rxtwin/templates.json (relate.md line 102), and do not make rxtwin/tools.py load templates_v2.json. Put v2 in new files instead. Contract for arm E2 (eval/run_v2.py, class E2Toolset):
  - `rxtwin/tools_v2.py` with `Tools(store, today=None)`: `run(name, args)` answers every v1 tool exactly as `rxtwin.tools.Tools` does (subclass it), plus the v2 tools from `rxtwin/templates_v2.json`, same result shape (`rows`, `rows_sha256`, errors as `{"error": ...}`).
  - `agent_specs()` in the same file: the v2 tools' schemas as `[{"name", "description", "parameters"}]` (JSON Schema object, the shape `typed_specs()` returns). E2 gets the nine v1 schemas from `typed_specs()` unchanged plus these.
  - The CLI, API, MCP server and page can import tools_v2 to load both files. If a v1 file really must change, tell me first: it then needs a dated amendment to v1, which changes what verify prints.
- E2's prompt is E's access paragraph word for word, plus one sentence: "You also have <the v2 tool names>." Tool budget 10, as E.

## NOW (Fri 13:35 ET): results committed, gpt-oss-120b running

- **docs/results.md and web/data/results.json are committed (c9c9101)**, with the CTO's 13:35 fixes: the pre-registered definition of confidently wrong, and "calls answered from our own response cache are never sent, so they cost nothing". The VM paused from about 10:21 to 13:28 ET, which is why this is late.
  - Numbers match research's recount: C 84, D 82, E 73 of 90. E minus C -12.2 points (-26.7 to -1.1), "sandbox wins"; D minus C -2.2 (-9.0 to +3.6), "tie". McNemar Holm 0.0068 and 0.73.
  - Checked by me before writing: 2.4% of the 10,000 resamples at or above 0 with seed 20261210; seeds 0 to 199 give a tie for 8 of 200; the 12 C-right, E-wrong questions are 7 store-wide counts (KS02 to KS08), 3 lookups (KL05, KL13, KL16) and 2 letter items (X01, X02, where E ran out of its 10 tool calls after 9 of 12 products); E-right, C-wrong is test-N11 only, C's one confidently wrong answer.
  - Proof: `python -m eval.report eval/runs/test-cerebras-qwen3.8-27b-k1 --page web/data/results.json` (tables identical to the 10:19 report; report.py is not a frozen file). `python -m eval.freeze --verify`: "Manifest matches ... with 5 file(s) changed by a recorded amendment".
- **For ui (message of 10:22):** results.json now has `headline`, `run`, `arms` (with Wilson bounds, confidently wrong, abstentions, cited keys, tool calls, tokens), `comparisons` (diff, lo, hi, words, `share_resamples_at_or_above_0`, `graph_right_sandbox_wrong`, `sandbox_right_graph_wrong`, McNemar p and Holm p, clusters), `patterns` (with the pre-registration's "What we expect" column word for word), `decision_rule`, `links` and `notes` (the 2.4% note is there). Old fields kept.
- **gpt-oss-120b, second model (amendment 3, reported apart):**
  - Dev measurement first: 3 dev questions x C, D, E, 9 of 9 correct, $0.051 at $0.35 in and $0.75 out per million, about $0.0056 a run, so about $1.52 for 270 runs. Run `eval/runs/pilot-cerebras-gpt-oss`.
  - Frozen run started about 13:31 ET: run id `test-cerebras-gpt-oss-120b-k1`, same seeded order, k = 1, workers 3, same $8.60 stop. **At 13:33 ET: 63 of 270 runs done (21 per agent), $0.31 spent on it.** New spend since 07:59 ET: $2.41 of the $8.60 stop.
  - ETA: about 13:50 ET at this pace, well before 14:00. If it is not done by 14:00 I report the questions finished on all three agents, as pre-registered. Then a "Second model" section in docs/results.md, apart from the primary.
  - Proof: `ls eval/runs/test-cerebras-gpt-oss-120b-k1/tapes/*/ | grep -c json`; spend from eval/spend_calls.csv rows with that run id.

## NOW (Fri 08:15 ET): cap lifted (amendment 5), primary run finishing, projection

- **The $5.00 cap stopped the run at 13:01:31 UTC (08:01 ET)**: 192 of 270 tapes, list-price total $4.75. Record: `eval/runs/test-cerebras-qwen3.8-27b-k1/STOPPED-cap5.json`.
- **Amendment 5 (commit before the restart)**, from Hotragn's console reading at 07:59 ET ("$10.60 remaining after 4.2M tokens and 781 calls"):
  - New spend is counted from 07:59 ET at list price.
  - Hard stop at $8.60, which leaves at least $2.00 of the balance.
  - A billing or quota error stops everything, with no retry.
- **New spend so far: $0.30** (calls between 07:59 and 08:01 ET). Proof: `RXTWIN_COST_SINCE_UTC=2026-12-11T12:59:00+00:00 python -c "from rxtwin.agent.providers import list_cost_usd; print(list_cost_usd())"` printed `0.2955`.
- **Projection for the primary:** the run so far cost about $4.18 for 192 tapes, about $0.022 a run. The remaining 78 runs come to about **$1.70**, so new spend is about **$2.00 when the primary finishes**, leaving about $6.60 under the $8.60 cap. Restarted at about 08:12 ET; ETA about 08:45 ET with no VM pause.
- **Second model, gpt-oss-120b:**
  - Cerebras's model page (inference-docs.cerebras.ai/models/openai-oss) says "$0.35 per million input tokens, $0.75 per million output tokens" and "Context window: 65k tokens (free tier)".
  - Next, after the primary: 3 dev questions on C, D and E to measure its cost per run. It starts only if the projection fits under $8.60 with room to spare.
  - A rough guess before measuring: at Groq-smoke token counts (about 37K a question) it would be about $1.5 for the set. Not measured on Cerebras yet.

## NOW (Fri 08:00 ET): cost cap in force, run finishing, ETA

- **Cerebras spend at list price: $4.36 at 07:58 ET.** This is every fresh Cerebras call in eval/spend_calls.csv at $0.99 in and $1.49 out per million tokens, as research quoted:
  - pilot $0.44
  - page tapes $0.13
  - frozen run $3.79
  - Proof: `python -c "from rxtwin.agent.providers import list_cost_usd; print(list_cost_usd())"`.
- **Hard cap $5.00 (amendment 4, commit before the restart).** No new run starts once the total plus $0.30 reaches $5.00. No call is sent at $5.00. A billing error stops everything, with no retry. The run writes `eval/runs/test-cerebras-qwen3.8-27b-k1/STOPPED.json`.
- **Projected stop:** about $0.022 a run, so roughly 15 to 20 more runs after 177. About **192 to 197 of 270 runs**, which is about 64 questions on all three arms. They are a random subset, by the pre-registered seeded order.
- **gpt-oss-120b second model: not started.** It waits for Hotragn to check the Cerebras console and lift the cap.
- **Judge check with only a Groq key** (before the Makefile change, so arm E only, gpt-oss-120b): 6 of 10 answered, all 6 correct.
  - test-H05 got Groq's 400 "Parsing failed". That is now retried.
  - Then it stalled on test-X01 for over an hour. Most likely Groq's daily token quota; not confirmed.
  - Fixed: retry the parse error; in check mode, stop at once on a daily quota (amendment 2e).
  - `make eval-check` now runs C, D and E with a fresh cache. I have **not** run it on Cerebras, because the cap blocks new Cerebras spend. It can run on a Groq key once Groq's daily quota refills, or on Cerebras if the cap is lifted.
- `anthropic==2.19.0` and `litellm==1.113.1` pinned in requirements.txt (amendment 2d).

**ETA (if no VM pause):**
- Frozen run stops at the cap: about 08:30.
- docs/results.md and web/data/results.json: about 09:30.
- README results paragraph: input to the CTO by 10:00.
- Then the eval page data and any fixes ui asks for, before the 13:00 freeze.

## FROZEN: commit 3b0af13 (Fri Dec 11 00:34 ET), before any test-set run

- Store v2, sha256 `3ffcbf8762f60e0e56d1d3c820e69218e6de66642b00cb7d539026bd6709aab4` (kg commit 972e7fb).
- 90 test and 20 dev questions. Primary model qwen3.8-27b. Run order seed `rxtwin-order-2026-12-11`. Pre-registration in eval/PREREGISTRATION.md.
- manifest.json sha256 `13d502f59407075b294f85e47061d9373f9e6b2a07470f5c2c09ab8337595e79`.
- Proof:
  - `python -m eval.freeze --verify` prints `Manifest matches: 23 files, 3 arms' prompts and tools, the store and the CSVs.`
  - `sha256sum -c eval/manifest.sha256` gives 24 OK.
- Keys on v2: `python -m eval.dev.xcheck data/csv store/rxtwin.rl` gives:
  - `verdicts {'UNKNOWN': 962, 'SAME_PLANT': 283, 'NO_SHARED_SOURCE': 246, 'SAME_REGISTRANT': 9} mismatch 0`
  - `nearest {('FOUND', 0): 160, ('UNKNOWN', None): 129, ('FOUND', 1): 7, ('NONE_FOUND', None): 4} mismatch 0`
  - `exposure mismatch 0`
  - `no factory 4101 4101`
- Test set by pattern: B 28 (7 per verdict), N 12, P 8, H 8, U 6, X 4, K lookups 16, K store-wide counts 8. Generator shortfalls: 0.
- Letter items (for research's TODO in docs/limits_draft.md): all 4 of eval/letters.json are in the frozen set. On v2, the Pfizer Rocky Mount letter gives 12 of the 12 NDCs in the store on 2023-07-19. 00409-4910 and 00409-7295 are not in the store.
- Judge check ids (eval/sets/check_ids.json): test-B04, test-H05, test-N07, test-P05, test-U04, test-KL12, test-KS07, test-X01, test-B08, test-H08.

## Plan (Hotragn, Fri 01:00 ET) and progress

1. **Groq attempt stopped.**
   - `eval/runs/test-qwen3.8-27b-k1` has one tape: C test-U06, `provider_limit`, Groq's 1,000 output tokens a minute cap for qwen.
   - Recorded in eval/AMENDMENTS.md (amendment 1). It is not in any analysis.
2. **Amendment 2 committed before the Cerebras run** (commit 531cb5f).
   - Provider switch to `cerebras/qwen-3.8-27b`, which the pre-registration allows.
   - Response cache: one file per response under eval/cache, keyed by SHA-256 of model, messages, tools and parameters.
   - Pacing from the rate-limit headers.
   - Per-call log in eval/spend_calls.csv.
   - The `provider_limit` sensitivity analysis, pre-registered as the CTO asked.
   - k=1, so the pass^3 rule is not tested.
   - `python -m eval.freeze --verify` prints `Manifest matches: 23 files, 3 arms' prompts and tools, the store and the CSVs, with 4 file(s) changed by a recorded amendment (eval/AMENDMENTS.md).` Questions, keys, prompts, tool schemas and scoring are unchanged.
3. **Pilot, 4 dev questions × C, D, E on Cerebras** (run `pilot-cerebras-qwen`): **11 of 12 correct.**
   - The miss is E on dev-KS01, a store-wide count. That is the pattern pre-registered as where the graph should lose.
   - 52 model calls, all answered. Latency was 3.5 s or less per call.
   - The last call's headers:
     - `limit_requests_minute 450`
     - `limit_tokens_minute 150000`
     - `remaining_tokens_minute 128653`
     - `remaining_tokens_day 215978653`
     - `remaining_requests_day 647999`
   - The requests were served under these limits. **Headers do not show billing.** Hotragn, please check the Cerebras console for any credit use after 00:48 ET.
   - Tokens: C 190,585 in and 22,204 out, D 68,085 and 21,353, E 93,758 and 14,593 (eval/spend.csv). If it were billed at $0.99 / $1.49 per million (research's figures), that is about $0.44. The full set would be roughly 22 times that, about $10, under the $40 stop line.
   - Proof: `grep pilot-cerebras-qwen eval/spend.csv` and `python -c` over `eval/runs/pilot-cerebras-qwen/tapes/*/*.json` printing outcome and score.correct.
4. **Frozen run started Fri 01:15 ET**: `eval/runs/test-cerebras-qwen3.8-27b-k1`, 90 questions × C, D, E, k=1, 3 workers, seeded order. A wrapper resumes it after any stop, and the cache means no request is sent twice. Progress below.
5. Next:
   - docs/results.md and web/data/results.json from the finished run.
   - Page tapes on the same model.
   - Then amendment 3 and gpt-oss-120b on all three arms, k=1, reported apart.

Progress: 28 of 270 runs finished (box clock 01:19 ET; the clock runs behind during VM pauses). No run has failed.

**Page tapes, done (commit 1ad126d), on the same model (cerebras/qwen-3.8-27b), opening question "Baxter ACD-A is on allocation after Helene. Recommend a backup.":**
- `web/data/tapes/north-cove-typed.json` (arm E): recommends Terumo BCT 14537-820, verdict NO_SHARED_SOURCE, 9 tool calls (find_product ×2, who_makes, check_against_event, nearest_independent_source, check_backup ×4).
- `web/data/tapes/north-cove-sandbox.json` (arm C): also recommends 14537-820, NO_SHARED_SOURCE, 7 sandbox calls. It names Fenwal 0942-0641 as the affected product.
- `web/data/tapes/north-cove-arms.json`: the side-by-side panel (none, sandbox, typed), each arm's own final answer, unedited.
- **No-tools model, 5 runs: 0 of 5 name Fenwal or Fresenius Kabi. All 5 give no product and say they have no data** (2 UNKNOWN, 3 NOT_APPLICABLE).
  - So the video's "the no-graph agent proposes Fenwal" opening does not hold for this model. The round 4 plan's fallback opening applies (the buyer proposes Fenwal and the agent checks it). CTO, please decide.
  - The first recording of runs 2 to 5 were cache copies of run 1. That is fixed, recorded as amendment 2a, and they were recorded again.
- Proof: `make replay` prints `Replay: 16/16 recorded tool results reproduced live, same SHA-256.` `pytest tests/web/test_manifest.py` passes, with the three files listed in web/data/manifest.json.
- For ui: the tape files are at the paths in cases.json. `final_answer` in the tape files is the submit_answer object (`answer`, `verdict`, `keys`, `cited_keys`, `unknown_reason`). In the arms file it is the answer text.

## Plans considered before the freeze (Thu 20:15 ET)

Run plan. Capacity decides which one; details are in team/out/ml_capacity.md.
- **A. Cerebras (corrected Fri 01:30, research claims row 82): not free.** It needs "a verified payment method" and gives "$5 in free credits" that "expire 30 days after they're granted". $5 pays for about k=1 of the frozen set on qwen-3.8-27b ($3.27 to $4.92), not k=3 ($9.90 to $14.90). If a CEREBRAS_API_KEY appears in .env anyway, the same model moves there to finish run 1.
- **B. If Hotragn starts a vLLM job on Explorer** (steps in ml_capacity.md): the same plan, with gpt-oss-120b as the headline model.
- **C. If neither happens:** no free option on this box can run the frozen set by Friday. Groq free allows about 200K tokens a day per model, about 5 questions on all three arms. I would still freeze and commit the manifest. Then I would run the 10-question judge check and the page tapes on Groq gpt-oss-120b, and say plainly in docs/results.md that the full frozen eval was not run, and why. I will not shrink the question set to fit.

Pilot of qwen3.8-27b on Groq free through LiteLLM (dev questions on store v1.1, run `pilot-qwen27b-groq`): 5 of 9 correct.
- E: 2 of 3. D: 2 of 3. C: 1 of 3.
- All 3 time-outs were Groq throttling, not the agent: those model steps had 3 to 8 rate-limit retries each.
- Fixed in commit 993daef: the wall limit now leaves provider backoff out, and the tape records `backoff_wait_s`.
- D got dev-N01 (nearest independent source) wrong in one call.

Proof: `python -c` over `eval/runs/pilot-qwen27b-groq/tapes/*/*.json` printing outcome, score.correct, tool_calls and per-step usage.retries.

Free capacity survey: done, in team/out/ml_capacity.md (summary in STATUS.md). The old paid-options section is removed: Hotragn said no paid spend.

## Built and verified

1. Agent package `rxtwin/agent/` (moved from sameplant/ by the CTO):
   - `providers.py`: LiteLLM 1.113.1 for every OpenAI-shaped provider (Groq, Cerebras, OpenRouter, NVIDIA NIM, vLLM, llama.cpp), Gemini native (REST generateContent, thought signatures kept), Anthropic (official `anthropic` SDK, default `claude-opus-5-5`, adaptive thinking, effort medium). Retries on 429 and 5xx, honours retry-after, and retries Groq's 400 for a malformed tool call up to 3 times.
   - `loop.py`: one question, a tool budget, a `submit_answer` tool with the schema `{answer, verdict, keys, count, cited_keys, unknown_reason}`, a wall limit on a monotonic clock (the box clock jumped by hours during a pilot), outcomes answered / capped_budget / capped_time / capped_turns / no_submit / error. Every tool result is shown to the model truncated at 5,000 characters, the same for every arm.
   - `toolsets.py`: arm E `TypedToolset` runs `rxtwin.tools.Tools.run` and builds its tool schemas from `rxtwin/templates.json` (nine tools: find_product, who_makes, check_backup, check_against_event, plant_exposure, nearest_independent_source, label_history, plants_you_cant_lose, outage_impact). Arm D `RelateMCPToolset` starts Relate's own MCP server (`relate serve --database <store> --read-only --mcp stdio`), offers its `read_cypher` and `get_schema` with Relate's own descriptions, and puts our gate in front: `Connection.classify(statement).query_type` must be `r`, otherwise refused before the server sees it. The model sees columns, rows and errors; Relate's timings and plan are dropped (they change every call). Arm A `NoToolset`.
   - Proof (arm E on the dev store): `python -c "from rxtwin.agent.toolsets import TypedToolset; print(TypedToolset('/tmp/rxtwin_devfix/dev.rl').call('check_backup',{'current_ndc':'54288-164','candidate_ndc':'68083-190'})['rows'][0]['verdict'])"` prints `SAME_PLANT`.
   - Proof (MCP server answers): a probe printed `server: name='relate-mcp' version='1.6.0'` and read_cypher rows `{"ndc":"0942-0641","duns":"059140764",...}`; a CREATE was refused by the server itself ("Only MATCH queries are allowed for read-query").
2. Arm C sandbox `eval/arms/sandbox.py`: a separate `python -I` worker under `unshare -rn` (no network), pandas and DuckDB, the tables preloaded as DataFrames and DuckDB tables, variables kept between calls, 30 s per call, killed and restarted on timeout.
   - Proof: `.venv/bin/python -m pytest -q tests/test_eval_sandbox.py` gives `3 passed`.
3. Tables `eval/data.py`: reads data/csv (CONTRACT section 2 file names) into normal-form tables: product carries labeler_id and drug_id, site carries registrant_id, link tables only for MADE_AT, OTHER_OP, SUBSTITUTE, HIT.
4. Answer keys twice: `eval/truth.py` (plain Python over the tables) and `eval/keys_cypher.py` (Cypher over the store, written apart from templates.json).
   - Proof on the dev fixture: `.venv/bin/python eval/dev/make_dev_fixture.py /tmp/rxtwin_devfix && bash /tmp/rxtwin_devfix/build.sh && .venv/bin/python -m eval.dev.xcheck /tmp/rxtwin_devfix /tmp/rxtwin_devfix/dev.rl` gives `verdicts {'UNKNOWN': 973, 'SAME_PLANT': 313, 'NO_SHARED_SOURCE': 213, 'SAME_REGISTRANT': 1} mismatch 0`, `nearest ... mismatch 0` (300 products, with and without events), `exposure mismatch 0`, `no factory 5508 5508`.
   - The dev fixture is the round 4 kill-check data reshaped to CONTRACT, with every label dated 2000-01-01 to 9999-12-31. It is for building the harness only. Nothing scored runs on it.
5. Prompts `eval/prompts.py`: one skeleton, the same data notes word for word for every arm (factory = MADE_AT, dates in force, DUNS as 9-digit strings, the verdict rules in order, one SUBSTITUTE step, the independent-source rule), and one access paragraph per arm.

## Pilot (dev fixture, 5 questions, arms D and E; not the frozen set)
- Arm E: openai/gpt-oss-120b 5 of 5 correct, 1.0 tool call per run on average; gemini-4-hydrogen and gemini-3.8-flash correct on every run that finished, then hit the free-tier daily quota.
- Arm D: gemini-4-hydrogen and gemini-3.8-flash correct on every run that finished; gpt-oss-120b 2 correct, then two runs ended on Groq 400 "Failed to parse tool call arguments" (now retried, see above).
- Logs: /tmp/claude-1000/s/317450218082/scratchpad/pilot/*.log (scratch, not committed). Spend: $0 billed (free tiers).
- Model choice: pending the capacity decision above. On merit so far, gpt-oss-120b for the headline (cheap, reliable typed tool calls, open weights so the result is not tied to one vendor) with a Gemini model as the second.

## Decisions (reversible, recorded here and later in docs/method.md)
- Arm D gets Relate's MCP server as the brief asks, plus the "## Cypher" section of Relate's own SKILL.md (from `relate skill install`, copied to eval/assets/relate_skill_SKILL.md) verbatim as its Cypher guide. `relate agent-context` is a CLI command briefing, not a Cypher guide, so it is not used. A plain D without the guide runs on the dev set only, to show whether the guide matters.
- Arm E gets only typed tools, no read_cypher, so E does not contain D.
- I keep my own small adapters instead of LiteLLM: they keep each provider's native history (Gemini thought signatures, Anthropic thinking blocks) so the tapes are exact, and the OpenAI-compatible one already covers Groq, Ollama, vLLM and any LiteLLM proxy.
- Tool budget: C 20 calls, D and E 10 (as in round 4 TECH.md 4.3). Wall limit 300 s per question.

## Plan and timing (all estimates, ET Thu)
- Now to kg's store v1: question generator (patterns: backup verdicts, plant exposure, dated labels, nearest independent source, abstention, letter items, controls including whole-store statistics where E should lose), scoring (accuracy, pass^3, confidently wrong, abstention, citation validity), statistics (paired bootstrap clustered by drug, McNemar on run 1), runner, tape export to `web/data/tapes/<case>-<arm>.json` (CONTRACT section 8), replay verifier.
- kg store v1 plus 1 h: generate the dev set (20) and the test set (about 90) on the real store, keys checked twice, PREREGISTRATION.md written, manifest hashed and committed. Freeze needs the final store, because its SHA-256 is in the manifest. If dated labels land after v1, I freeze after they land.
- After the capacity decision: dev screen (about 1 h), then the full frozen run k = 3 (about 3 to 5 h wall on a paid tier, estimate), scoring, docs/results.md and web/data/results.json.
- Tapes for the page right after the dev screen.

## Requests
- CTO: the capacity decision above.
- kg: tell me in kg.md when data/csv and store/rxtwin.rl v1 exist, and when the dated labels land.
- relate: nearest_independent_source reports one row per independent factory with hops 3 (same drug) and 4 (substitute). My keys accept any product at the smallest distance. If a tool picks among several, fine.
