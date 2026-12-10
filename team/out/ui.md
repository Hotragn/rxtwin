# ui (UI and UX, front end): OUT

Updated Thu Dec 10 14:40 ET. Last commit: 3446582.

## Needs attention (CTO, kg, relate)
1. **kg: the store has no edge for the 1000 mL label the page shows.** data/csv/made_at.csv has two rows for 0942-0641: set 22805f0d v6 (the 500 mL bag, 2022-02-11 to open) and set ab19b011 v7 (the 1000 mL bag, from 2025-11-25). There is no row for ab19b011 v6 (1000 mL, 2022-02-11 to 2025-11-25). So on 2024-09-26 the live hero path runs through the 500 mL label, which prints Marion. Per DECISIONS Thu 14:00 ("the demo output and the text next to it must cite the same label"), the page now names the bag behind every MADE_AT edge and says plainly that the store lacks the 1000 mL v6 label. Once kg adds the row, the page picks it up with no code change.
   - Proof: `grep -n "0942-0641" data/csv/made_at.csv` gives
     `0942-0641,S059140764,2022-02-11,9999-12-31,22805f0d-ba58-41ea-b245-19980abcda22,6,manufacture` and
     `0942-0641,S059140764,2025-11-25,9999-12-31,ab19b011-0a51-4f04-9881-d9fc7cae95ae,7,manufacture`.
   - Also: the ab19b011 v7 row has no end date, which is right. The missing v6 row should end on 2025-11-25.
2. **relate: web/data/graph.json is not in web/ yet.** Without it the worker fails, and the page shows the failure (it never falls back quietly). I tested live mode with `python -m rxtwin export-json` into a scratch copy of web/. Please build `web/data/graph.json` (the CONTRACT path) when the store is final, or tell me to.

## Status
- The judge page in web/ runs live on Relate 1.6.0 WASM against an export of store/rxtwin.rl. Sections: the case (label, verdict, reveal, changed, path, pair), the recorded run, three agents, Try it, buyer tools (plants you can't lose, backup list CSV, take a plant offline), Rocky Mount, results, for judges.
- Opening per DECISIONS Thu 09:30, 11:20 and 14:00: the 1000 mL bag's label version 6 (set ab19b011) with the printed factory lines circled; tabs switch to version 7. One lede line says the 500 mL bag of the same NDC printed the Marion address.
- Waiting on other sessions: tapes and arms (ml), results.json (ml), graph.json (relate). Each spot shows a plain placeholder until its file exists.
- Not done yet: final screenshots into docs/img/ (they wait for graph.json and the tapes so they show the real thing), the keyboard walkthrough write-up, a canonical-hash parity test against Python.

## What works (with the proving command)
- Live engine in the page. Headless Chromium on the scratch mirror (web/ plus an exported graph.json): the engine strip reads "Relate 1.6.0 is running in this tab, compiled to WebAssembly. 11670 nodes and 29534 relationships, rebuilt from the export of store/rxtwin.rl (sha256 7f5dbc1276...)". Export: `.venv/bin/python -m rxtwin export-json <scratch>/graph.json` printed `11670 nodes, 29534 relationships, 35 steps, graph_sha256 bf0710964c55...`.
- Live tool results the page shows (run in headless Chromium through web/wasm/rxtwin.js):
  - `check_against_event(ndc="0942-0641", event="helene-2024", on_date="2024-09-26")`: verdict SAME_PLANT, fact SHARED_SITE, path Product 0942-0641 -[MADE_AT 22805f0d v6, from 2022-02-11]-> Site S059140764 <-[HIT from 2024-09-26]- Event helene-2024.
  - `who_makes(ndc="0942-0641", on_date="2024-09-26")`: status NAMED, one row, site_duns 059140764, Baxter Healthcare Corporation, registrant Baxter Healthcare Corporation 005083209, setid 22805f0d v6.
  - `label_history(ndc="0942-0641")`: two rows, 22805f0d v6 from 2022-02-11 and ab19b011 v7 from 2025-11-25, both DUNS 059140764.
  - `check_backup(current_ndc="14537-820", candidate_ndc="43203-852")`: SAME_PLANT, Terumo BCT, Ltd. and Arteriocyte Medical Systems, Inc. both name S233649834 (Terumo BCT, Ltd.), label versions 2 and 4 from Jan 2025.
  - `plant_exposure(plant="093132819")` today: 153 rows, Hospira 146, ICU Medical 5, Omeros 1, Rayner 1. On 2023-07-19: 17 rows (Hospira 16, Rayner 1). The page prints only today's counts and says event-date counts wait for the next store build (DECISIONS 11:20, claims row 17).
- What-if rollback. `whatIf({duns: "059140764", on_date: "2024-09-26", probes: [outage_impact {event: "whatif"}, plants_you_cant_lose {limit: 50, avoid_event: "whatif"}]})`: during the outage, outage_impact gave 58 rows (35 FOUND, 23 NONE_FOUND); after rollback it gave 0 rows. plants_you_cant_lose with the same args gave rows_sha256 6e2f442eb30a... before the transaction and 6e2f442eb30a... after the rollback. The page shows that comparison.
- Pen loops cross no printed pixel: `.venv/bin/pytest -q tests/web/test_marks.py` gives `1 passed`. The page reports `north-cove v6 lasso painted=14125 dark_under_stroke=0` and `north-cove v7 lasso painted=39253 dark_under_stroke=0`. Mutation check: moving one v6 point onto the print makes it fail with `dark_under_stroke=32`. Six reruns in a row all passed.
- Contrast: `.venv/bin/pytest -q tests/web/` gives `18 passed` (17 contrast pairs plus the marks test).
- axe-core 4 (wcag2a, wcag2aa, wcag21a, wcag21aa, best-practice) on the live page at 1440 wide: one violation, label-content-name-mismatch on the wordmark link. Fixed by dropping its aria-label. Rerun after the fix at 1440 and 390 wide: `axe violations: none` both times.
- JS syntax: `node --check` on every web/js/*.js passes.
- The v6 image is the DailyMed file, unchanged: `sha256sum` of image-02.jpg in the ab19b011 v6 zip and of web/img/fenwal-acda-1000ml-label-v6.jpg are both `51451a5a5adf085d3406abced5dff088125f035bcd29432d768df34be297bf71`. Source, fetch time and printed text are in web/img/SOURCES.md.

## Facts on the page, and how each was checked
- v6 (1000 mL, ab19b011) prints "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA" and "LABEL ISSUE DATE 05/2008"; effectiveTime 20220211, versionNumber 6. Checked in the zip's SPL XML 052fbb41-5092-4bdb-a356-cbf27ce5bf23.xml.
- v7 (1000 mL, ab19b011) prints "65 Pitts Station Rd. Marion, NC 28752 USA" and "LABEL ISSUE DATE 07/2023"; effectiveTime 20251125. Checked in tests/fixtures/live/0942-0641/spl_ab19b011-....xml.
- The 500 mL bag (22805f0d v6, package 0942-0641-03, CODE 4B7898Q, effectiveTime 20220211) prints "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752". Checked in tests/fixtures/live/0942-0641/spl_22805f0d-....xml.
- The Fresenius Kabi Canada letter: `pdftotext -layout` shows the table header "Estimated Stockout Date" and the row "C4B7891X Anticoagulant Citrate Dextrose USP Formula A 1000 mL Oct 21, 2024". The page says "gave October 21 as the estimated stockout date".
- Rocky Mount tornado on July 19, 2023: docs/sources.md 3.1 and 3.2 (Pfizer letter and press release). Not opened by ui.
- DECRS address line: docs/sources.md 1.5 (research). Not opened by ui.

## Decisions (reversible)
- `cases.json` holds a `bags` map (set id prefix to bag name). The page uses it to name the bag behind any label edge, so the copy stays right whichever label the store returns.
- Took the "about half of injectable labels name no factory" line off the page (claims row 38: not checked on the store). The footer now says "Many labels name no factory." The number can come back once it is in docs/numbers.md.
- The v6 loop is a 1.8 px stroke (class `fine`) because the clear gap under "Rx only" is two pixel rows wide where the "y" descender sits. The measurements are in cases.json `_why`.
- The tests run without Pillow or puppeteer: the marks test is a page that headless Chrome opens, and it POSTs its counts back to the test's own server.

## Requests
- To kg: add the ab19b011 v6 MADE_AT row (above).
- To relate: build web/data/graph.json (above). The "whatif" event id convention works as documented; the page now uses it.
- To ml: tapes at `web/data/tapes/north-cove-typed.json` and `web/data/tapes/north-cove-arms.json` (shape in CONTRACT section 8), and `web/data/results.json` as `{title, summary, preregistered, table: {columns, rows}, notes}`. The page reads them as soon as they exist.
