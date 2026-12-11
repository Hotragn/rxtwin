# RxTwin: the commands a judge runs. Each target maps to a judging criterion in README.md.
PY ?= .venv/bin/python
STORE := store/rxtwin.rl

.PHONY: relate docker smoke pages-dry-run bench serve setup demo test store data verify mcp web web-data eval-check replay numbers

relate:           ## install Relate 1.6.0 to ~/.local/bin, after checking its signature and SHA-256
	bash scripts/install-relate.sh

setup:            ## create the venv and install pinned Python packages
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt -r requirements-api.txt && .venv/bin/pip install -q --no-deps -e .

demo:             ## the Fenwal case from the committed store: verdict and path
	$(PY) -m rxtwin check 0942-0641 --against-event helene-2024

store:            ## rebuild the store from the committed CSVs
	bash store/build.sh

data:             ## refetch every public source from scratch (slow: about an hour, polite to DailyMed)
	$(PY) -m ingest all

test:             ## every test: data, tools, guard, MCP, parity, eval scoring
	$(PY) -m pytest -q

verify:           ## recheck the Fenwal path live at openFDA and DailyMed
	$(PY) -m rxtwin verify 0942-0641

mcp:              ## the typed tools as a read-only stdio MCP server
	$(PY) -m rxtwin serve-mcp

web-data:         ## export the store as JSON for the page (the browser engine cannot open a .rl file)
	$(PY) -m rxtwin export-json web/data/graph.json
	$(PY) store/scale_json.py web/data/scale.json

web: web-data      ## the judge page at http://localhost:8000
	cd web && python3 -m http.server 8000

replay:           ## re-run every recorded agent tool call against the store and check hashes
	$(PY) -m rxtwin.agent.replay web/data/tapes

eval-check:       ## the three agents (C, D, E) on 10 frozen questions with your own key and a fresh cache (see .env.example)
	$(PY) -m eval.run --check 10 --arms C,D,E

numbers:          ## recompute every number in docs/numbers.md
	$(PY) -m docs.numbers --check

docker:           ## build the image and serve the site and API at http://localhost:8000 (needs Docker)
	@command -v docker >/dev/null || { echo "make docker needs Docker. Without it: make serve"; exit 1; }
	docker build -t rxtwin:local . && docker run --rm -p 127.0.0.1:8000:8000 rxtwin:local

bench:            ## p50 and p95 per tool in Python, the relate CLI and WASM, store size and load times; into web/data/metrics.json (key relate)
	$(PY) -m rxtwin.bench

serve:            ## the site and the read-only API at http://127.0.0.1:8000 (API docs at /api/docs)
	$(PY) -m rxtwin.api --port 8000

pages-dry-run:    ## build the GitHub Pages artifact as deploy-pages.yml would, serve it, run the judge's minute on it (publishes nothing)
	bash scripts/pages-dry-run.sh

smoke:            ## check a running server (make serve or make docker in another terminal)
	bash scripts/smoke.sh http://127.0.0.1:8000
