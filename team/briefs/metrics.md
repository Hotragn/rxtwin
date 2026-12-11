# Brief: engineering metrics (Hotragn, Fri 17:18 ET)

Measure and show what a judge cares about beyond accuracy. One command, `make metrics`, writes web/data/metrics.json; docs/metrics.md explains each number (what, how measured, on what machine, when). Every number registered by research. Report the machine (CPU model, cores, RAM, OS, browser version) next to every timing. Due 18:30 (freeze); the v2 rows fill in when v2 lands.

## 1. Relate query speed and footprint (owner: relate; use /pstack:benchmark-checklist)
- Per tool (the nine v1 tools, the v2 tools, shared_plant_scale): p50 and p95 latency in ms over at least 50 warm runs after 5 warm-up runs, with fixed, realistic arguments (the presets), in (a) Python through relate-db, (b) the native relate CLI, and (c) the browser through Relate WASM in headless Chrome. Same queries everywhere, same row hash.
- Store: store/rxtwin.rl size in MB; nodes and relationships; cold open time (process start to first query answered) for Python and the CLI; WASM load time in the browser (fetch plus import of the export to the first verdict); graph.json and wasm sizes over the wire.
- Write the method so anyone can rerun it: `make bench`.

## 2. Agent metrics per arm (owner: ml; C, D, E on v1 as published, plus E2 and C, D on v2)
- Per question: wall time end to end, with and without our pacing waits (`backoff_wait_s`), median and p95; tool calls (mean, median); input and output tokens (mean); cost per question at list price; confidently wrong rate; abstention rate (correct abstentions on U questions, and abstentions elsewhere). Primary model; gpt-oss-120b in its own table.
- From the tapes with `python -m eval.report` (or a new report script that does not edit frozen files).

## 3. DevOps and reliability (owner: kg)
- GitHub Actions: tests passed and skipped, total runtime, for the last green run on master (`gh run view`), and the CI job list.
- Fresh-clone reproducibility (with qa): `make setup`, `make demo`, `make test` times and results on a clean clone.
- Deterministic rebuild: rebuild the store twice from data/csv; the graph_sha256 of the export matches (state plainly that the .rl file's own bytes differ between builds, while the graph is identical).
- Static deployment: the Pages artifact size and file count, and that it runs with no backend (the dry run).

## Where it shows
- README: a short "Engineering metrics" section with the headline numbers and a link to docs/metrics.md (CTO).
- docs/results.md and docs/results_v2.md: the agent metrics tables (ml).
- /judges/ and /eval/: a compact metrics block from metrics.json (ui, after the design freeze only if it is ready; otherwise a link).
- The video: one card with three or four of these numbers (video brief).
