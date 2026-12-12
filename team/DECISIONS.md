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

## Fri 01:15 ET: the full RxTwin site and app (Hotragn's request)
Goal: a complete, custom-designed product site and app (database, API, interactive frontend, clean deployment), without breaking the key-free judge demo at any commit.

Architecture (why each part is there):
- **Database:** the frozen Relate 1.6.0 store, store/rxtwin.rl. Nothing new: every surface reads the same file or its JSON export.
- **One query layer:** rxtwin/templates.json stays the only place a query lives. Python, MCP, the new HTTP API and the browser all run those templates and return the same envelope (verdict, rows, path, template id, rows_sha256).
- **API (relate owns):** `rxtwin/api.py`, FastAPI on uvicorn, read-only. `GET /api/health` (Relate version, store and graph hashes), `GET /api/tools` (names and JSON schemas from the templates), `POST /api/tools/{name}`, `POST /api/cypher` (the classify gate, timeout, row cap), `POST /api/what-if` (on a temporary copy, rolled back, store bytes unchanged), OpenAPI at `/api/docs`. Per-IP rate limit, request size limit, CORS limited to the site origin. FastAPI because the OpenAPI page documents the API for free and validation comes from the same schemas.
- **Frontend (ui leads design, new session app builds the workspace):** still static HTML, CSS and ES modules with no build step, so `make web` and any static host work and a judge can read the source. Pages: `/` the story, `/app/` the buyer workspace, `/eval/` three agents and results, `/docs/` how it works (Relate, API reference, method, sources, limits), `/judges/`. One client module, `web/wasm/rxtwin.js`, gets a second backend: the in-tab WASM engine by default (key-free, no server), or the API when the site is served by `make serve` or Docker. The page can show both answers with the same hash.
- **Motion:** Lenis 1.3.30 (MIT) for smooth scrolling where it helps reading, vendored in web/vendor (no CDN), off under prefers-reduced-motion and for keyboard scrolling to anchors. Scroll-driven reveals in CSS where the browser supports them, plain content where it does not.
- **DevOps (kg owns):** a multi-stage Dockerfile (Python 3.13 slim, Relate 1.6.0 from the official installer with its signature checked, non-root user, healthcheck) serving the API and the static site from one container; `docker compose up`; `make serve` without Docker; `.github/workflows/ci.yml` (setup, make test, make numbers) on the private repo; a static deploy workflow that runs only by hand (`workflow_dispatch`) and is not run until Hotragn approves publishing; docs/deploy.md.
- **Rules that do not bend:** the key-free demo works at every commit (qa's page suite stays green); no CDN, trackers or remote fonts; WCAG AA and reduced motion; every number on any page registered in docs/numbers.json; the writing rules apply to all copy; store/rxtwin.rl stays frozen until the eval ends.

Timeline (ET, Fri): API, client backend and Docker by 08:00. Site structure and app by 11:00. Polish 11:00 to 13:00. Code freeze 13:00, qa full rerun from a fresh clone 13:00 to 14:30. Package for Hotragn 15:00.

## Fri 01:20 ET: site-only queries live in a second file
- rxtwin/templates.json is part of the frozen eval manifest (its hash is in eval/manifest.sha256), and it defines the typed tools arm E sees. It does not change until the eval ends.
- Queries the site needs and the agents do not (the explorer's bounded neighbourhood, label timeline helpers, the Cypher console's examples) go in rxtwin/templates_site.json, loaded by the same code, with the same template id and rows_sha256 rules and the same tests (Python, WASM and API return the same hash). Owner: relate.
- If a site query turns out to be one the agents should have too, it moves into templates.json after the eval, with a note in docs/results.md.

## Fri 06:40 ET: revised timeline after a 4.5 h VM pause
- The VM paused from 02:07 to 06:39 ET. The 13:00 code freeze and the 15:00 package stay. Core site and app by 10:30, polish to 12:30.
- Cut order if short: (1) the key-free judge's minute; (2) README, results, eval page; (3) buyer tools in /app; (4) API, Docker, Cypher console; (5) extra motion.

## Fri 13:33 ET: timeline after the 10:20 to 13:32 pause
- The VM paused again for about 3 hours 10 minutes. New times: code freeze 15:00; qa fresh-clone round 15:00 to 16:30 (fixes only for what it finds); package for Hotragn 17:00. That leaves 4 hours before the 21:00 deadline for Hotragn's review, the public steps he approves, the video and the Devpost submission.
- Cut order if time runs short: new polish first, then the gpt-oss-120b write-up (report whatever finished, as the pre-registration says), never the qa round or the result.
- The eval result is final as published in docs/results.md (c9c9101). Nobody changes tools, prompts or questions in response to it.

## Fri 14:00 ET: RxTwin v2 from the eval's findings (Hotragn's FDE request)
- Hotragn asked us to fix what the eval exposed (whole letters in one call, store-wide counts, labeler lookups) and report a before and after. Brief: team/briefs/v2.md.
- v1 stays exactly as published. New tools go in rxtwin/templates_v2.json, so the frozen templates.json and manifest do not change.
- v2 is judged on a new held-out question set on drugs outside the v1 test set, frozen and hashed before any v2 run, on all three agents. Rerunning v1 questions with the new tools is reported only as a retest of questions we had already seen.
- Budget: the $8.60 new-spend stop stays; v2 plans at most $3.8 of it.
- Timeline: 15:00 freeze for all but the v2 work; 15:15 v2 questions frozen; 15:30 v2 tools; 15:30 to 17:00 runs; 17:30 results_v2 and recount; 18:00 package for Hotragn (was 17:00).

## Fri 17:02 ET: redesign, and the timeline after the 14:06 to 16:59 pause
- Hotragn: the site and /app/ look messy and generated. Brief: team/briefs/redesign.md. ui owns / and the shared system, app owns /app/. Design freeze 18:30.
- `/` goes from about 12,300 px to four screens; the long sections move to /app/ presets and /eval/, with no fact deleted from the repo.
- Timeline: 17:30 v2 tools; 17:30 to 18:45 v2 runs; 18:30 design freeze; 18:30 to 19:15 qa's final round; 19:15 results_v2; 19:30 package for Hotragn (was 18:00), leaving 90 minutes before 21:00.
- Cut order if late: v2 retest first, then the v2 eval (the v2 tools still ship, with tests), then /app/ secondary panels. Never the qa round or the published v1 result.

## Fri 17:10 ET: final review and the video (Hotragn's go, conditional)
- After the redesign, v2 and the fresh-clone checks: the CTO's pass against the official submission checklist and a harsh judge-panel review on every criterion, 19:15 to 19:35.
- If it passes, the video is made 19:35 to 20:30 (brief team/briefs/video.md): real recordings of the running product, open-source TTS, HyperFrames or FFmpeg, a plain script with registered numbers only. Toolchain, script and shot list are prepared before 18:45.
- Hand-off to Hotragn moves to 20:30 with the video. Repo, Pages and Devpost stay private and unsubmitted until he approves.

## Fri 18:26 ET: timeline after the 17:28 to 18:21 pause; v2 time stop moved by amendment
- The VM paused again (about 17:28 to 18:21). New times: design freeze 18:50; qa final round 18:50 to 19:20; v2 runs stop at 19:20 and docs/results_v2.md by 19:35; the CTO's checklist and judge-panel review 19:20 to 19:40; video 19:40 to 20:20; hand-off to Hotragn 20:20 (40 minutes before 21:00).
- v2's pre-registered time stop (17:30) was set before the pause. ml moves it to 19:20 in a dated v2 amendment written now, before any v2 score is looked at, giving the VM pause as the reason. The budget stop ($8.00 of new spend) does not move. The analysis still uses every held-out question that finished on all three agents, with N printed next to every number.
- Cut order if late: the v2 retest; then v2 metrics rows; then video polish (a plain cut over a styled one). Never the qa round or the honest v1 and v2 reporting.

## Fri 19:02 ET: last design and copy pass (Hotragn asked the CTO, judge and UI personas to decide)
- Ship: (1) a quiet "Start here" line under the hero on / with three anchors (the problem, check a drug or plant, what I measured); no modal tour. (2) Copy that answers a judge's four questions on / and in the README: what I built, why I chose Relate, what I measured, why the measurements matter. On / that adds a three-line "Why Relate" under How it works and one line under Results on why the measures matter.
- Keep: the hero diagram and the two draw-once animations. No background imagery, no Canva art, no new graphics: they would compete with the live answer and risk the freeze.
- Window: ui until 19:30, then qa rechecks / at 1440 and 390. Video moves to 19:45 to 20:20; hand-off stays 20:20.

## Fri 19:09 ET: public repo hygiene (Hotragn)
- The tracked tree holds only project files. Untracked and git-ignored (local copies kept, nothing deleted from disk): team/, STATUS.md, HANDOFF.md, CLAUDE.md, docs/devpost_draft.md, docs/site_copy.md, docs/qa_report.md, docs/img/qa/. Coordination continues locally through these files; sessions stop committing them.
- Owners: kg does the untracking and fixes references in non-frozen files (comments pointing at team/ briefs are reworded or removed); research makes docs/numbers.py treat docs/devpost_draft.md as optional (checked when present, skipped when absent); the CTO writes a public AGENTS.md and fixes the README layout and docs index; qa proves CI, a fresh clone and make numbers --strict are green afterwards.
- Frozen eval files keep their comments as they are (they cannot change); a comment there naming a team/ brief is acceptable.
- Git history still contains the removed files. Rewriting history is Hotragn's call at publish time.
