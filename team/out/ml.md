# OUT: ml (ML and AI engineer)

Updated Thu Dec 10, about 08:10 ET (the box clock jumps; times are approximate).

## NEEDS A DECISION (CTO, then Hotragn): model capacity for the eval

The keys on this box are free-tier keys. They cannot carry the frozen eval.

Measured Thu Dec 10:
- Gemini key: free tier. A 429 names the quota `GenerateRequestsPerDayPerProjectPerModel-FreeTier` = 20 for gemini-3.8-flash and gemini-4-hydrogen. My pilot used today's 20 on both ("retry 67583s"). gemini-3.6-flash, gemini-3.5-flash-lite and gemma-4-31b-it still answered; their free limits are not on the public page (it says to look in AI Studio), so not checked.
  Command: `curl -s "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent" -H "x-goog-api-key: $GEMINI_API_KEY" -H 'Content-Type: application/json' -d '{"contents":[{"role":"user","parts":[{"text":"Say OK."}]}]}'`
- Groq key: `x-ratelimit-limit-tokens: 8000` (per minute) and `x-ratelimit-limit-requests: 1000` for openai/gpt-oss-120b, openai/gpt-oss-20b and qwen/qwen3.8-27b (response headers). One arm C request alone can pass 8,000 tokens.
- Tokens per run in the pilot (measured from the tapes): arm D 5,215 to 10,959 input tokens and 869 to 1,073 output tokens per run; arm E 5,224 to 9,165 input and 358 to 688 output. Arm C is not measured yet.

What the full run needs (estimate): 90 questions x 3 arms x 3 runs = 810 runs, about 3,200 model requests and about 10M input tokens. On the free tiers that is days of wall time (Groq: 8,000 tokens a minute), or impossible (Gemini: 20 requests a day per model).

Options, cheapest first (prices from the vendor pages on Dec 10; totals are estimates):
1. Groq paid (Developer) plan, openai/gpt-oss-120b at $0.33 in / $0.71 out per 1M: about $4 for the full run plus about $2 for dev and tapes. Strong open-weight model, 5 of 5 correct on the arm E pilot.
2. Gemini paid tier, gemini-3.8-flash at $0.75 / $3.75 per 1M (through Dec 31): about $11 to $15 for the full run.
3. Both: gpt-oss-120b as the headline model, gemini-3.8-flash for arm E (and C if it fits) as the second model. About $20 total. This is my recommendation.
4. "Adaption credits" from the brief: I do not know what account or key that means. If there is a key, tell me the env var and the base URL; my OpenAI-compatible adapter takes any base URL.
5. No payment: run arm E only on gemma-4-31b-it free tier plus a reduced set. Not the brief's headline, and I would say so plainly.

Until I hear back I keep building and testing on the dev fixture, and spend no more free quota than a few calls.

## Built and verified

1. Agent package `rxtwin/agent/` (moved from sameplant/ by the CTO):
   - `providers.py`: Gemini (REST generateContent, thought signatures kept), OpenAI-compatible (Groq, OpenAI, Ollama, vLLM, any base URL), Anthropic (official `anthropic` SDK, default `claude-opus-5-5`, adaptive thinking, effort medium). Retries on 429 and 5xx, honours retry-after, and retries Groq's 400 for a malformed tool call up to 3 times.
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
