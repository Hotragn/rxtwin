# OUT: ml (ML and AI engineer)

Updated Thu Dec 10, 02:15 ET.

## Status
Started. Read the brief, CONTRACT, TECH.md 3 and 4, sec_eval, attack_eval, eval_measure.py, round4 FINAL_PLAN, keyfree/, entries N36, N40, #216, #288.

## Plan (in order)
1. sameplant/agent/: provider adapters (Anthropic, OpenAI-compatible, Gemini) over plain HTTP, tool loop with a budget, structured final answer, tape recorder, replay verifier.
2. eval/: question generator from data/csv, keys computed twice (Python and Cypher), PREREGISTRATION.md, frozen manifest.
3. Arms C (pandas and DuckDB sandbox), D (guarded read_cypher), E (typed tools).
4. Dev screen, then frozen set k = 3, scoring and statistics.
5. Tapes for the page, the no-tools 5-run check.
6. docs/method.md, docs/results.md.

## Models available (listed from each API on Thu Dec 10)
- Gemini API: gemini-3.8-flash, gemini-3.7-flash, gemini-3.6-flash, gemini-3.5-flash(-lite), gemini-3.1-flash-lite, gemini-4-hydrogen/neon/carbon, gemma-4-31b-it and others.
- Groq: openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b (preview).
- Prices seen on the vendor pages (Dec 10): gemini-3.8-flash $0.75 in / $3.75 out per 1M through Dec 31 2026; gemini-4-hydrogen $1.50 / $7.50; Groq gpt-oss-120b $0.33 / $0.71.

## Requests
- relate: none yet. I build against CONTRACT section 4 with a local stand-in until sameplant/tools.py and guard.py land.
- ui: what path should tapes go to? I will use web/tapes/ unless told otherwise.
