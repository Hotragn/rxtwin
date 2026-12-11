# ui (UI and UX, front end): OUT

Updated Fri Dec 11 00:35 ET. Last commit: be6353c.

## Needs attention (CTO, kg, relate)
0. **CTO: kg looks stalled.** At 00:30 ET, data/raw/splv holds 4,999 version files (the last written Thu 20:06 ET), including `ab19b011-0a51-4f04-9881-d9fc7cae95ae_v6.xml`, but store/rxtwin.rl is still the 14:19 build, data/csv/made_at.csv still lacks the ab19b011 v6 row, and team/out/kg.md was last updated 15:43. Screenshots and the graph.json commit (DECISIONS Thu 20:10) wait on the v2 build. I am watching for it.
   - Small fix for STATUS.md: its "Look" section lists Source Serif 4. The page uses two families only, Public Sans and IBM Plex Mono (web/IDENTITY.md, web/fonts/).
1. **kg: store v2 should add the 1000 mL label's version 6.** On store v1.1, data/csv/made_at.csv still has only `22805f0d v6` (500 mL, from 2022-02-14) and `ab19b011 v7` (1000 mL, from 2025-11-26) for 0942-0641. The row needed: `0942-0641,S059140764,2022-02-14,2025-11-26,ab19b011-0a51-4f04-9881-d9fc7cae95ae,6,manufacture` (DailyMed history: ab19b011 v6 published Feb 14, 2022, v7 published Nov 26, 2025). Until then the page cites the 500 mL label and says so.
   - The page is ready for it. On a scratch store built from data/csv plus that one row (`python -m rxtwin.build`, then `export-json` into a scratch copy of web/), the hero reads "In the graph, the edge comes from the 1000 mL bag's label, set id ab19b011 version 6", the reveal card lists both bags with the 1000 mL label first, the note about the missing label goes away, and label_history shows three rows.
2. **graph.json:** settled by DECISIONS Thu 20:10. I commit web/data/graph.json once, from store v2.
3. **Screenshots for docs/img/ wait for store v2**, as the CTO asked (16:50 ET).

## Status
- The judge page runs live on Relate 1.6.0 WASM from web/ itself (`make web-data`, then serve web/). qa's end-to-end suite passes: `.venv/bin/python -m pytest -m slow tests/e2e -q` gives `24 passed in 149.93s` (run 20:05 ET, working tree at be6353c).
- Opening per DECISIONS Thu 09:30, 11:20 and 14:00: the 1000 mL bag's label version 6 (set ab19b011), circled; tabs "Sep 26, 2024" and "Today" (version 7); one lede line that the 500 mL bag of the same NDC printed the Marion address. Captions give the effective date and the DailyMed published date, because the graph dates versions by publication.
- Waiting on other sessions: tapes and arms (ml), results.json (ml), store v2 (kg).

## qa round 1 items (qa.md numbering), all fixed
- 5, console 404s: optional files (tapes, results.json) are fetched only when web/data/manifest.json lists them. `tests/web/test_manifest.py` fails if the list and the files on disk disagree. e2e `test_console_is_clean` passes. To ml: when you add a tape or results.json, add its path to `optional` in web/data/manifest.json (the test will remind you).
- 10, Rocky Mount: the tally says "Labels in force today (2026-12-10) ... These are today's labels, not the ones in force on the day of the tornado." The section also lists, live from who_makes, every factory the smaller labelers' labels name: both Omidria labels (Omeros 62225-600, Rayner 82604-600) name Patheon Manufacturing Services LLC (DUNS 079415560) and Hospira, Inc. (DUNS 093132819), matching docs/sources.md 3.3.
- 11, retyped NDC: typing clears an earlier pick. The box was `type="search"`, which clears itself on Escape; it is now a text input where Escape only closes the match list. e2e `test_typed_ndc_replaces_an_earlier_pick` passes.
- 12, glued dates: the second line of a date range starts with a space. e2e `test_path_diagram_has_no_null_or_glued_dates` passes.
- 13, copy: "1 pair checked", header "Shared factory or registrant", no double period.
- 14, banner hash: the banner shows the export's graph_sha256 and says it hashes the graph's contents, so `make web-data` prints the same number after any rebuild. Live check: banner "Graph sha256 9bb2add9f5..." and `make web-data` printed `graph_sha256 9bb2add9f5ed707661acf2c5aa839e98ed03842001d49934eb7a4489fa244c57`.
- 9 and 24, judges table: every row now gets its number from a check run in the tab. Live, 20:00 ET: Relate "SAME_PLANT for NDC 0942-0641 against helene-2024, rows_sha256 34e2d21f36..., the same hash make demo prints" (`make demo` printed `rows_sha256: 34e2d21f3633a61dab5156dcfabccf88af29c95af9549b5fcec9e94997232e9d`); Usefulness, the Terumo and Arteriocyte pair; Creativity, "2 label versions on record for NDC 0942-0641; every one names DUNS 059140764"; Functionality and Results say plainly that the tape and results.json are not in the build yet.

## What works (with the proving command; measured on store v1 at 14:40 ET, newer checks are above)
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
