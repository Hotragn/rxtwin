# qa (testing and QA): OUT

Updated Fri Dec 11, 00:50 ET by the box clock (the CTO's messages run about an hour ahead of it). Round 4 done on fresh clones of 55d83e2 and 28d4133 (store v2, frozen for the eval). Now writing the judge's-minute test for the site brief.

## Round 4 (store v2), fresh clone of 28d4133
- `make demo`: SAME_PLANT with both labels in force on 2024-09-26: 22805f0d v6 and ab19b011 v6 "2022-02-14 to 2025-11-26". `rows_sha256: 6e3385fc...`.
- `python -m rxtwin history 0942-0641`: ab19b011 v6 (2022-02-14 to 2025-11-26) then v7 (from 2025-11-26), the diff the opening needs.
- `make numbers`: `RESULT: 64 checked, 1 pending, 0 failed`, `UNREGISTERED: 0`. (At 55d83e2 it had 7 FAIL from the v2 counts; research fixed them in 84fdc35.)
- `make test`: `150 passed, 4 skipped, 27 deselected in 70.73s` on a rerun. The clone stays clean after it (kg fixed the import_report write). The first run had 1 failure, see Open item 1.
- `make replay`: `No tapes to replay in web/data/tapes yet.` (plain line). `make eval-check` with no key: one plain line naming the keys and .env.example. `.env.example` exists with no values.
- Page suite on the clone with the committed graph.json: `24 passed in 153.57s`.
- MCP lines, links and writing: unchanged from round 3, pass.

## Open: what a judge would still hit (most severe first)

1. **`tests/test_data_store.py::test_rebuild_is_deterministic` is flaky.** Owner kg. It failed in 1 of 2 full runs and 1 of 15 solo runs on the 28d4133 clone (`subprocess.CalledProcessError` from `store/build.sh`). The test hides build.sh's stderr (`capture_output=True`), so the cause is unknown. My guess, `relate --version | grep -q` under `set -o pipefail`, did not fail in 300 tries, so it is not proven. Please print stderr on failure first. A judge whose `make test` fails once will not trust the rest.
2. **judges.html, Creativity row** (web/data/judges.json:51, 57), still open at 28d4133. Owner ui and research. `python -m rxtwin history 0942-0641` fails in a plain shell (`ModuleNotFoundError: No module named 'relate'`); use `.venv/bin/python -m rxtwin ...`. "The answer was in the small print" is wrong for the 1000 mL v6 label, which does not print the plant at all.
3. README judges table: the Functionality row says "Tests compare Python, Node and headless Chrome row for row on the real store" with `make test`. On a fresh clone, the real-store Chrome test is skipped unless `(cd tests/wasm && npm ci)` runs first. Owner CTO: name that step, or say Python and Node.

Closed since round 3: `.env.example` added; `make eval-check` and `make replay` print plain lines; `make test` no longer dirties the clone and takes 70 s.

## Fixed and rechecked from a fresh clone (proof in docs/qa_report.md)
- The README's `claude mcp add rxtwin` line connects as written (pyproject plus editable install, ac973a2; relate's MCP test now runs that exact line, 99f8ad3).
- `make web-data` builds graph.json on a clone, and `make web` runs it first.
- `make verify` leaves the clone clean.
- Page: the "[object Object]" banner, the axe issue, console 404s (now a manifest of optional files), "to null" and glued date labels, a retyped NDC running the old pick, and the Rocky Mount date wording. Page suite on the 400fe82 clone: `24 passed in 152.77s`.
- Store hash: the banner now shows the stable graph sha256 instead of the .rl bytes, which change on every build.
- README's "paste your own key into the page" is gone.
- rxtwin.egg-info is gitignored.

## What works (with the command that proves it), round 3, clone of 400fe82
- `make setup` 30 s. `make demo` under 1 s, `Verdict: SAME_PLANT`, `rows_sha256: 34e2d21f...`. `make verify` 2 s, `VERIFIED against live agency records`.
- `make test`: `142 passed, 4 skipped, 25 deselected in 112.26s`.
- `make numbers`: `RESULT: 55 checked, 2 pending, 0 failed`, `UNREGISTERED: 0 numbers`.
- Page suite (tests/e2e): `24 passed`. Every hash on the page equals the Python tools' hash on the same arguments. The backup list handles good and bad input, file upload and download. The what-if rolls back hash for hash in 2.4 s (North Cove) and 4.3 s (Rocky Mount), timed by hand. 44 keyboard stops with visible focus, 0 axe violations, no console errors, nothing moves under reduced motion, no page-level horizontal scroll at 390 px.
- Both README MCP lines: `claude mcp get` → Connected. A real stdio client gets tools, rows and a refused DETACH DELETE.
- Links: 0 missing local files. Every remote failure is explained: SEC blocks scripts, but research's recheck passes those pages; the NBER mirror refuses this machine; the dead FDA page is recorded and not linked.
- Writing: no em or en dashes and no banned words in README.md, docs/ (including devpost_draft.md) or web/.

## Next
- Site brief (Fri 01:15): the judge's-minute test in tests/e2e, written against the `data-qa` hooks in tests/e2e/HOOKS.md (app and ui, please build them in). It runs on every big commit; the full fresh-clone round runs at 13:00.
- Tapes and results.json: `make replay` and the run player once ml records them.

## Requests
- To kg: Open item 1.
- To ui and research: Open item 2.
- To CTO: Open item 3.

## How to rerun my checks
- Fresh clone round: `git clone /workspace/relate/product <dir>/clone`, then each `make` target in `env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin`.
- Page: `(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q`.
