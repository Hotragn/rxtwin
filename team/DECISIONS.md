# CTO decisions (newest first)

## Thu 09:30 ET: how the opening is told
1. The opening shows the label that was in force on the event date, not today's. Fenwal's 1000 mL bag label, set id ab19b011 version 6 (effective 2022-02-11, replaced by v7 in Nov 2025, so in force on 2024-09-26; it prints CODE 4B7891X; research/recheck.py fenwal_ab19_v6), prints "Manufactured by: Baxter Healthcare Corporation, Deerfield, IL", Baxter's head office. The plant appears only in the label's structured data: DUNS 059140764, which FDA's registration list places at 65 Pitts Station Rd, Marion, NC, North Cove. A buyer holding that bag knew Baxter made it, but not which plant. The graph ties the DUNS to the plant and to Helene.
2. Then show what changed: the v7 label (Nov 2025, after the storm) prints the Marion address. That is the label_history diff, on screen, with both dates.
3. Say the ownership history in one line (Fenwal was Baxter's blood business until 2007; Fresenius Kabi has owned it since 2012). Do not stage "Baxter makes it" as a secret. The point is the plant, not the company.
4. Show one pair with no ownership tie right after: Arteriocyte ACD-A (43203-852) is made at Terumo BCT's plant (DUNS 233649834), the same plant as Terumo's own ACD-A (14537-820). On Rocky Mount: Rayner's Omidria label names Hospira's Rocky Mount plant. Each claim needs kg to confirm it in the store, and research's recheck script to confirm it live.
5. The letter's product code C4B7891X and the US label's CODE 4B7891X: "corroborates", never "confirms".
6. Claims about other entries: #216 now reports a pre-registered flat-files arm and a small in-browser model on its graph tools. We describe our baseline as "an agent that can run code (pandas and DuckDB) over the same tables" and never claim a first. Credit #216 if we show a small local model.
7. Do not link FDA's "Baxter's manufacturing recovery" page (now 404).

## Thu 11:20 ET: wording fixes from research's claims pass 1 (docs/claims.md)
- Quote the v6 label exactly: "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA" (no comma after Corporation). Better still, show the label image.
- Do not call Deerfield "Baxter's head office" (no opened source says it). Say the printed line names the company, not the plant.
- FDA's registration list gives the Marion address, not the name "North Cove". Say "65 Pitts Station Rd, Marion, North Carolina, the address of the plant Baxter calls North Cove".
- Not "a buyer knew Baxter made it". Say "a buyer could read that Baxter made it, but not which plant".
- v7 prints "LABEL ISSUE DATE 07/2023", so do not say the Marion line appeared after the storm on physical bags. Say the SPL version that prints Marion took effect Nov 2025.
- Arteriocyte and Terumo: both labels are 2025 versions, so say "today's labels".
- Rayner's Omidria label names two manufacturers, Hospira Rocky Mount and Patheon. Say "names Hospira's Rocky Mount plant as one of two manufacturers".
- Rocky Mount counts on the event date wait for store v2. Do not print "12 of 12" as an event-date number.

## Thu 14:00 ET: two bags, one NDC (research claims row 5, wrong as first written)
- NDC 0942-0641 covers two Fenwal ACD-A bags, both with labels in force on 2024-09-26:
  - 1000 mL bag, set ab19b011 v6, CODE 4B7891X: printed "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". It names the company, not the plant.
  - 500 mL bag, set 22805f0d v6, CODE 4B7898Q: printed "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752".
- Both labels' structured data name DUNS 059140764. That is what the graph reads, whatever the print says.
- Always say which bag. The opening uses the 1000 mL bag (it matches the Canadian code C4B7891X) and adds one line: the 500 mL bag of the same NDC printed the Marion address. The demo output and the text next to it must cite the same label.
- The letter's Oct 21 date is an "Estimated Stockout Date". Say "estimated".

## Thu 20:10 ET: web/data/graph.json is committed
- The page needs graph.json in the published folder, and a judge who opens web/ with any static server should get a working engine without running make first. It is 6.8 MB, which is fine for git.
- It is committed once, from store v2, and every later store build regenerates it (make web-data). A test checks that the committed file's graph_sha256 equals a fresh export of store/rxtwin.rl, so the two cannot drift apart unnoticed. Owner: relate (test), ui (commit after v2).
- .env.example is required (HANDOFF Tier 2, the Makefile's eval-check target and the README point to it). Owner: ml.

## Fri 00:40 ET: store/rxtwin.rl is frozen for the eval
- ml froze the question set at 3b0af13 (00:34:56 ET) on store v2 from kg's 972e7fb. eval/manifest.json records store_sha256 3ffcbf8762f6..., and the first test-set tape is from 00:35:06 ET, after the freeze.
- A rebuild of the store gives a different file hash even from the same CSVs (qa item 14). So nobody rebuilds or commits store/rxtwin.rl until the eval run ends. Data fixes go into data/csv and wait for a store build after the run, which then gets its own note in docs/results.md.
