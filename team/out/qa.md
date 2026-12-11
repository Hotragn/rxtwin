# qa (testing and QA): OUT

Updated Fri Dec 11, 00:50 ET. Round 3 done on a fresh clone of 400fe82 (store v1.1). Full table with commands: docs/qa_report.md. The VM paused five times during the rounds (about 3 h, 80 min, 55 min, 3 h 20 min, 4 h 25 min), so the report marks any wall time that crosses a pause.

## Open: what a judge would still hit (most severe first)

1. **`.env.example` does not exist.** Owner ml or CTO. README (AI use, d0047d6) and the eval's own error both say "see .env.example". Proof: `ls .env.example` → `No such file or directory` at b763175. Add it with the three key names and no values.
2. **`make eval-check` with no key ends in a Python traceback.** Owner ml. The last line is the right message (`No model key found. Set ANTHROPIC_API_KEY, GEMINI_API_KEY or GROQ_API_KEY (see .env.example).`). Print just that line and exit 1.
3. **`make test` dirties a judge's clone.** Owner kg. `git status --short` after `make test` → ` M store/import_report.json`. tests/test_data_store.py::test_rebuild_is_deterministic runs store/build.sh, which writes `store/import_report.json` in the repo. The committed copy also records a pytest temp path as its store. Fix: write the report next to the store being built, or let the test pass a report path.
4. **`make replay` crashes with a traceback** while there are no tapes: `FileNotFoundError: [Errno 2] No such file or directory: 'web/data/tapes'`. Owner ml. Print one plain line instead. (This goes away once tapes exist, but the empty case should still be clean.)
5. **`make test` takes 112 s.** Owner relate. `test_status_and_event_check_agree_with_reference` alone is 42.89 s. Mark the reference sweeps slow, or sample fewer, so a judge's `make test` stays short.
6. **judges.html, Creativity row** (web/data/judges.json:51). Owner ui, with research. (a) Its command `python -m rxtwin history 0942-0641` fails in a plain shell: `ModuleNotFoundError: No module named 'relate'`. Use `.venv/bin/python -m rxtwin history 0942-0641`, as README does. (b) "The answer was in the small print" is wrong for the opening case: on the 1000 mL v6 label the plant is not printed at all (it prints Baxter's Deerfield address), only the structured data names DUNS 059140764. DECISIONS item 3 also says not to stage it as a secret. This line is not in docs/claims.md yet. The rest of judges.html: no console errors, 0 axe violations, no horizontal scroll at 390 px (`node probe.mjs .../judges.html`, 00:55 ET).
7. README's criteria table is still empty (CTO). Results wait on the eval (ml). Store v2 (kg): `make demo`, the page hero and Rocky Mount still use the v1.1 edges. I rerun everything when v2 lands.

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
- Store v2: rerun the round (demo on ab19b011 v6, page hero, label_history diff, Rocky Mount on the event date, the pending rows in `make numbers`).
- Tapes and results.json: `make replay` and the page's run player with live hash checks, then the three-agents and results sections.
- Devpost draft numbers once the eval lands (`make numbers` already scans the draft).

## Requests
- To ml: items 1, 2, 4.
- To ui and research: item 6.
- To kg: item 3.
- To relate: item 5.
- To CTO: item 7 (criteria table), and `.env.example` if ml is busy.

## How to rerun my checks
- Fresh clone round: `git clone /workspace/relate/product <dir>/clone`, then each `make` target in `env -i HOME=$HOME PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin`.
- Page: `(cd tests/e2e && npm ci) && QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q`.
