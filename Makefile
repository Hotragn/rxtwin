# Same Plant: the commands a judge runs. Each target maps to a judging criterion in README.md.
PY ?= .venv/bin/python
STORE := store/sameplant.rl

.PHONY: setup demo test store data verify mcp web eval-check replay numbers

setup:            ## create the venv and install pinned Python packages
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

demo:             ## the Fenwal case from the committed store: verdict and path
	$(PY) -m sameplant check 0942-0641 --against-event helene-2024

store:            ## rebuild the store from the committed CSVs
	bash store/build.sh

data:             ## refetch every public source from scratch (slow: about an hour, polite to DailyMed)
	$(PY) -m ingest all

test:             ## every test: data, tools, guard, MCP, parity, eval scoring
	$(PY) -m pytest -q

verify:           ## recheck the Fenwal path live at openFDA and DailyMed
	$(PY) -m sameplant verify 0942-0641

mcp:              ## the typed tools as a read-only stdio MCP server
	$(PY) -m sameplant serve-mcp

web:              ## the judge page at http://localhost:8000
	cd web && python3 -m http.server 8000

replay:           ## re-run every recorded agent tool call against the store and check hashes
	$(PY) -m sameplant.agent.replay web/tapes

eval-check:       ## a 10-question check of the three agents with your own key (see .env.example)
	$(PY) -m eval.run --check 10

numbers:          ## recompute every number in docs/numbers.md
	$(PY) -m docs.numbers --check
