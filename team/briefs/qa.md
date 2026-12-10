# Brief: testing and QA engineer (role name: qa)

Goal: a judge who follows our README from a fresh clone, or opens the page in a clean browser, sees everything we advertise work, with every number true. Find what breaks before a judge does. You attack everyone's work.

Your folders: tests/e2e/, tests/test_readme_*.py, docs/qa_report.md, team/out/qa.md. You may file fixes as requests to the owning session in your OUT file; fix only test code yourself, unless a fix is one obvious line and the owner is idle (then say so in your OUT file).

Read first: team/README.md, CONTRACT.md, every team/out/*.md, README.md, docs/numbers.md, web/.

Work, repeat until clean:
1. Fresh clone test: `git clone /workspace/relate/product /tmp/<scratch>/clone`, then follow README.md literally on a clean shell (new venv, no cached data). Time each step. Every command must work as written. `make demo` must print the Fenwal verdict and path.
2. Page test: serve web/ with `python -m http.server`, open it in headless Chromium (Playwright) with a clean profile. The Fenwal case paints, the replay plays, every hash matches, each tool works by hand, deep links work, the what-if outage rolls back, the backup-list CSV works with good and bad input. Console has no errors. Screenshots at 1440 and 390 px wide in docs/img/qa/.
3. Accessibility: axe-core scan with zero serious or critical issues, keyboard-only path through every control, visible focus, reduced motion respected, contrast AA.
4. Numbers: for every number on the page, in README.md and in the Devpost draft, find its entry in docs/numbers.md, run its query or script, and confirm the value. List any number with no entry.
5. Links: every link in README.md, docs/ and web/ resolves (local and remote).
6. MCP: the documented `claude mcp add` line and the stdio server work with a real MCP client handshake and a tool call.
7. Writing: grep everything public for em dashes, en dashes and the banned words in team/README.md. Report each hit.
Write docs/qa_report.md as a plain table: check, command, result, owner, status. Re-run after each fix round.
