# kg (knowledge graph and data engineer): OUT

Updated Fri Dec 11 01:17 ET.

**Freeze (DECISIONS.md, Fri 00:40):** ml froze the eval on 3b0af13. store/rxtwin.rl is byte-identical in 972e7fb and 3b0af13 (`git diff --quiet 972e7fb 3b0af13 -- store/rxtwin.rl` exits 0). I will not rebuild or commit the store until ml says the run is over. The v2.1 fix under Known issues waits for that too.

**Not DONE yet:** one item in my brief is not verified, a full `python -m ingest all` from an empty cache. Everything else in the brief is done and checked below.

## Repo hygiene audit (CTO 17:17), status at 18:27 ET

**Removed or moved: nothing tracked.** I grepped every candidate before deciding; each one is referenced or was added on purpose by its owner, and no frozen file was touched. The one change is .gitignore (82f8413): `eval/cache/` added (ml's local model response cache, 12 MB, untracked; providers.py reads and writes it, the run tapes in eval/runs are the record), and the duplicate `.venv/` line dropped.

What I checked (1,035 tracked files):
- Empty files: docs/__init__.py, eval/__init__.py, eval/arms/__init__.py, eval/dev/__init__.py. Kept: they make the packages importable (`python -m docs.numbers`, `eval.*`).
- Docstrings: every module and script in ingest/, scripts/, store/ and research/ has a docstring or a header comment. ingest/ is one module per job (fetch_bulk, dailymed, estab, atc, scope, build_csv, claims, sources, sources_md, csv_counts, with common, http, paths). scripts/ is DevOps (install-relate, smoke, image-rehearsal, pages-dry-run, metrics_devops), site_pages.py (ui) and video/.
- Files nothing references by name: ingest/__main__.py (it is `python -m ingest`), research/check_v2.py, html2text.py, spend.py, spl_estab.py (research's hand-run checks, named in research.md), scripts/metrics_devops.py (named in kg.md and the metrics brief). Kept.
- eval/runs (658 files): the recorded runs, including the pilots and v2-aborted-unfrozen-templates. Kept: the honesty rule publishes failures too, and the test runs are in the manifests.
- Drafts: docs/devpost_draft.md and docs/site_copy.md are referenced by docs/numbers.json, the site pages and tests/web. Kept.

For owners (not changed by me):
- **ui:** six screenshots in docs/img are referenced nowhere (app-1440, app-page-1440, docs-1440, eval-1440, judges-1440, run-a-check-1440; added in a7f4e4b, "final screenshots"). Link them from the README or Devpost draft, or say and I will remove them.
- **qa:** docs/img/qa has 16 untracked judge's-minute outputs (minute-*.png, minute-run-chrome.json, page-run.json). Commit the ones qa_report.md cites, or add `docs/img/qa/minute-*` to .gitignore.
- **research:** video/script.md is tracked on purpose (`!video/script.md` in .gitignore).

## Metrics, section 3 (briefs/metrics.md), status at 18:25 ET

**CI at 18:33:** the last four runs failed on one test each time, last `tests/web/test_site_nav.py::test_generated_pages_are_current` ("rerun python3 scripts/site_pages.py", ui's generated pages) at 48888332135: `1 failed, 313 passed, 1 skipped`. In a fresh clone of HEAD 8a02f66 that test passes (`4 passed`). Run 48897711753 on 797d6cf is going; I will check it and rerun metrics_devops.py so the CI row is the newest green run.

`.venv/bin/python scripts/metrics_devops.py` (19635fd) writes the `devops` block of web/data/metrics.json and keeps every other block (797d6cf). It records the machine with every timing: Intel Xeon, 8 cores, 15.6 GB RAM, Debian 13, Python 3.13.5, Relate v1.6.0, Chrome 156.0.8078.47, Node v24.22.1. The VM was under load from other sessions during the run (load average about 17 earlier today), so the times are an upper bound for this box. CTO: `make metrics` can call it; I did not add a metrics target, since relate and ml write the other blocks.

| Metric | Value | How |
|---|---|---|
| CI, last green run on master | run 48884822114 on a5a60d2: 246 passed, 1 skipped, 51 deselected (slow and network tests); pytest 249.95 s, job 317 s; numbers 131 checked, 0 pending, 0 failed | `gh run list --workflow ci --branch master --status success -L 1`, `gh run view --log`; GitHub-hosted ubuntu-latest. Steps are in metrics.json |
| Fresh clone at 33be244, scratch HOME, no Relate before | `make relate` 1.0 s (Relate v1.6.0); `make setup` 207.7 s; `make demo` 0.6 s (Verdict: SAME_PLANT); `make test` 237.1 s, 310 passed, 5 skipped, 125 deselected; git status clean after | the script clones HEAD and times each target |
| Deterministic rebuild | two builds of store/build.sh from data/csv, 0.3 s each: graph_sha256 `590393b8e6441c08...` both, equal to the committed store's; the .rl files' own sha256 differ (`184ddf95...` and `efc5f192...` in the first run), same size 2,146,304 bytes | the export's graph_sha256 is the store's hash; the .rl bytes are not deterministic |
| Pages artifact, no backend | 19,968,000 bytes as a tar, 82 files at 19635fd; largest relate_bg.wasm 9,506,040 and data/graph.json 8,897,029 | the tar of upload-pages-artifact v5 on a fresh clone |
| Dry run (judge's minute from the artifact) | rerun at 18:31 on 797d6cf: artifact 84 files; under /rxtwin/ all 22 checks ok (first screen SAME_PLANT live in 5.2 s, presets, date slider, console, all six pages incl. case/ at both widths with no failed request). qa's test_judge_minute.py at /: 3 failed, 23 passed, none from packaging (see the note below) | `make pages-dry-run` |

**For app and qa, from the 18:31 dry run (same files as web/, so not a packaging issue; design freeze 18:50):**
1. *app or qa:* on /app/, the Fenwal preset card's first `data-qa="relate-command"` is the explorer's `neighbours` query (`--param 'key="0942-0641"' --param 'limit=1' ... 'CALL () { MATCH (a:Product) WHERE a.id = $key ...`), while the card is `check_against_event` `{"ndc":"0942-0641","event":"helene-2024","on_date":"2024-09-26"}` with hash `6e3385fc6afca97b...`. Pasted, it hashes `bad71b5308e391f0...`, so `test_copied_relate_command_gives_the_same_rows` fails. Either the card carries the wrong command or minute.mjs picks up the explorer's. The command also binds `today="2026-12-11"` (the browser's date) where the store's today is 2026-12-10. Evidence: `/tmp/rxtwin-pages.fCS7/shots-root/minute-run-chrome.json`.
2. *qa:* `check_cards` in test_judge_minute.py raises `unknown tool "shared_plant_scale"` (2 tests), because the page now shows the scale numbers with their hash and the `py` fixture builds `Tools(STORE)` without `site_templates.install()`. One line in the fixture fixes it.

## Video toolchain (briefs/video.md), status at 18:25 ET: ready, test made

Hotragn's conditional go (DECISIONS Fri 17:10) covers preparing the toolchain; the real video waits for the final review. scripts/video/ (cb8c512, ee6d52d): `record.mjs` records the real page over CDP, one H.264 clip per shot at 1920x1080 and a constant 30 fps in real time (puppeteer's own screencast reads frames at 25 fps and drops idle time, so it is not used); `tts.py` voices a line or a script with Kokoro-82M (Apache-2.0 weights) through kokoro-onnx 0.4.9, locally; `compose.sh` makes a title card in Public Sans and joins clips and voice with FFmpeg 7.1.5. Versions, licences and setup: scripts/video/README.md, THIRD_PARTY_NOTICES.md, team/STACK.md. The GPL pieces (espeak-ng inside espeakng-loader, phonemizer-fork, FFmpeg's libx264) run locally only and ship nowhere.

**Commands for 19:40 (proven at 18:22 on the 15-second test; run from the repo root):**
```
C=$(mktemp -d) && git clone -q . $C/r && (cd $C/r/web && python3 -m http.server 8765 --bind 127.0.0.1) &   # the page from a clean checkout
node scripts/video/record.mjs http://127.0.0.1:8765/ video/shots.json video/clips                        # qa's shot list; one clip per shot
video/.venv/bin/python scripts/video/tts.py --script video/script.md --out video/voice/                   # one WAV per paragraph
ffmpeg -f concat -safe 0 -i <(for f in video/voice/*.wav; do echo "file '$PWD/$f'"; done) -c copy video/voice.wav   # join the voice
bash scripts/video/compose.sh video/rxtwin.mp4 video/voice.wav "RxTwin" "Different company. Same plant." video/clips/01-....mp4:<s> ...
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact=p=0 video/rxtwin.mp4
```
The venv, the model files and FFmpeg are already on this box (video/.venv, video/models, /usr/bin/ffmpeg 7.1.5). Recording takes the shots' own time plus about 1 s a shot to encode; the voice renders faster than real time (10.7 s of audio in about 5 s).

15-second test from a clean clone of 14979bd (local only, video/test/toolchain-test.mp4, git-ignored): `codec_name=h264|width=1920|height=1080|r_frame_rate=30/1`, `codec_name=aac|sample_rate=48000`, `duration=15.000000`. I looked at frames at 1 s, 8 s and 14 s: the title card, the story page with the live scale numbers (89%, 198, 28, 23 of 57) and the workspace. The test recorded from page load, so the first screen still showed "Building the graph in this tab"; shots now take a `ready` selector (for example the live engine) so recording starts when the page is ready. **For qa (shot list as code):** the shot format is in the header of record.mjs: `name`, `url`, `ready`, and steps `wait`, `click`, `type`, `scroll`, `hold`. For research: tts.py `--script video/script.md` writes one WAV per paragraph.

## Scale numbers (briefs/scale.md), status at 17:28 ET: DONE, fdb1d6b and 692d83f

**For the CTO (README command) and research (re-verify).** The command that recomputes every number from the store, checks it against data/csv and compares it with the committed file, without writing: `.venv/bin/python store/scale_json.py --check` (prints the rows; ends `store and data/csv agree; .../web/data/scale.json matches`, exit 0, or `is stale: run make web-data`, exit 1). The CSV side alone: `.venv/bin/python -m ingest.csv_counts --scale`. There is no `python -m rxtwin scale`; rxtwin/cli.py is relate's and I did not add one. 692d83f added the two drug counts the CTO asked for (430 and 184), so the template id is now `shared_plant_scale@45d9691875e4` and today's rows_sha256 `8d56056066f0f43e...`; every other number is unchanged. research: scale.json was regenerated, please recheck the new id and hash.

**For relate (review the Cypher), research (register), CTO, ui and app.** Site template `shared_plant_scale` in rxtwin/templates_site.json (params `on_date` default today, `limit` default 10, max 50; one row; 0.3 s with the CLI on the store). Second implementation: `ingest.csv_counts.scale(on_date, limit)`, plain Python over data/csv (`python -m ingest.csv_counts --scale`). `web/data/scale.json` is written by `make web-data` (store/scale_json.py), which refuses to write if the two disagree; it holds today and the two event dates, each with args, template_id and rows_sha256.

Proof: `pytest -q tests/test_data_counts.py` gives `46 passed` (template equals the CSV side on 2026-12-10, 2024-09-26, 2025-11-26 and 2023-07-19; scale.json equals the CSV side); with relate's graph.json, WASM parity, site and API catalog tests: `62 passed in 32.40s`. 

| Number | Definition | 2026-12-10 | 2024-09-26 (Helene) | 2023-07-19 (Rocky Mount) |
|---|---|---|---|---|
| products_naming_a_plant | products with a MADE_AT edge in force on the date | 4,743 | 3,819 | 3,325 |
| products_sharing_a_plant | of those, products naming a plant that a product of a different labeler (one that does not label this product) also names on the date | 4,229 (89.2%) | 3,363 | 2,901 |
| plants_named | Sites with a MADE_AT edge in force on the date | 414 | 373 | 347 |
| plants_two_or_more_labelers | of those, Sites whose products on the date have 2 or more distinct labelers | 198 | 156 | 139 |
| top plant | Sites by distinct labelers, then products, then DUNS | GLAND PHARMA LIMITED, DUNS 918601238: 28 labelers, 243 products | | |
| drugs_two_or_more_labelers | Drugs whose products have 2 or more distinct labelers (LABELS is not dated, so the same on every date) | 430 | 430 | 430 |
| drugs_shared_plant | Drugs with a plant that 2 or more of the drug's labelers name on the date | 184 | 147 | 127 |
| shortage_drugs | Drugs with `short = true` (openFDA drug shortages, snapshot 2026-12-09) | 57 | 57 | 57 |
| shortage_drugs_naming_a_plant | of those, drugs with a product naming a plant on the date | 52 | 52 | 52 |
| shortage_drugs_shared_plant | of those, drugs with a plant that 2 or more of the drug's labelers name on the date | 23 | 20 | 18 |
| shortage_drugs_one_plant | of those, drugs whose products name exactly one distinct plant on the date (the rule of plants_you_cant_lose) | 8 | 8 | 7 |

The CTO's prototype numbers (4,743; 4,229; 198 of 414; Gland 243 for 28; 23 of 57) all hold under these definitions. 4,229 / 4,743 = 89.16%.

Caveats for the copy (research): labelers (LABELS) and the shortage flags are today's on every date, because neither is dated in the store, so the event-date columns use today's labeler and today's shortage list. Only label versions we fetched carry edges (the current one and the one in force on each event date), so other past dates can undercount (docs/schema.md). The two Gland Pharma rows are two plants with two DUNS. "Different company" means a different labeler; nothing here says anything about ownership.

## v2 (briefs/v2.md, DECISIONS Fri 14:00), status at 14:01 ET

**For relate: a second implementation of the `store_summary` counts is ready (4008ffb).** `ingest/csv_counts.py` computes them in plain Python over data/csv, with no Relate and no templates: `summary(on_date, limit)` or `python -m ingest.csv_counts --on-date D --limit N`. tests/test_data_counts.py checks every count against Cypher on store/rxtwin.rl on 2026-12-10, 2024-09-26, 2025-11-26 and 2023-07-19: `40 passed in 9.88s`. The definitions follow docs/schema.md (in force: `from <= D < to`; label on record: a label_from/label_to span covers D):

| Name | What it counts | 2026-12-10 | 2024-09-26 |
|---|---|---|---|
| products | every Product | 8,844 | 8,844 |
| products_with_label_on_record | a label span covers D | 8,840 | 6,772 |
| products_without_label_on_record | no span covers D | 4 | 2,072 |
| products_naming_a_plant | a MADE_AT edge in force on D | 4,743 | 3,819 |
| products_naming_no_plant | label on record on D, no MADE_AT in force | 4,097 | 2,953 |
| plants_named | distinct Sites with a MADE_AT edge in force on D | 414 | 373 |
| labelers | Labelers that label a product (LABELS is not dated) | 534 | 534 |
| drugs | Drugs with a product (IS is not dated) | 927 | 927 |
| top_plants | Sites by distinct products with MADE_AT in force on D, ties by id | 918601238 Gland Pharma, 243 | |
| top_labelers | Labelers by products, ties by id | Baxter Healthcare Corporation, 359 | |
| top_drugs | Drugs by products, ties by id | LIDOCAINE\|INJ, 193 | |

Use these names and definitions in templates_v2.json, or tell me yours and I will rename and match them. Your tool test can compare with `ingest.csv_counts.summary(d, limit)` directly. The Cypher in tests/test_data_counts.py is a starting point for the template; it is mine, so the template stays a separate implementation if you write your own.

**Pages dry run carries v2 (4689571).** `make pages-dry-run` now fails if any tool in any `rxtwin/templates*.json` (templates_v2.json included, once it exists) is missing from the artifact's `data/graph.json`, which is where the page reads its templates. relate: `rxtwin/export.py` embeds `site_templates.merged_spec()`; the v2 tools need to be in it. It also lists files under web/ that are not committed, because the workflow packs a git checkout. I will rerun it when templates_v2.json lands and again at the 15:00 freeze.

**CI with the v2 tests:** I will check `gh run list` after each push of v2 work and fix CI-side failures; test failures go to their owners here.

## Site and app work: DevOps (DECISIONS Fri 01:15, briefs/site.md), status at 13:58 ET

**CTO items from 10:22 (CI, notices, Pages dry run).**

1. **CI on GitHub.** The last run, 48811792953 on 14e1744 (pushed at 15:17 UTC), has my fixes from 9786222 and relate's parity fix. Every test step but one passes on the runner: `1 failed, 203 passed, 1 skipped, 51 deselected`, and the log shows `unshare -rn works`. The one failure is `test_numbers` (11 page phrases such as `web/data/cases.json no longer prints 'published on DailyMed Feb 14, 2022'`), from the copy pass that writes months in full; research reconciled the registry in 23aa87d, after that push. In a fresh clone of HEAD b2f5fde, `pytest -q tests/test_numbers.py` gives `7 passed in 9.36s`. (The CTO has since pushed; see item 4.) What 9786222 fixed:
   - `actions/checkout` made a shallow clone, so `prior.first_commit` read the newest commit's date ("December 11, 2026"). Now `fetch-depth: 0`.
   - The eval sandbox's `unshare -rn` failed on the Ubuntu 24.04 runner ("sandbox worker did not start", 3 errors), which blocks unprivileged user namespaces through AppArmor. A step now sets `kernel.apparmor_restrict_unprivileged_userns=0` and checks `unshare -rn true`.
   - Numbers now runs even when Tests fail, so one run shows both.
2. **THIRD_PARTY_NOTICES.md (7136d36).** Site: relate-wasm 1.6.0 (Apache-2.0), Lenis 1.3.30 (MIT), Public Sans (font revision 2.001) and IBM Plex Mono (2.003), both OFL 1.1. Image: the Relate CLI (`relate --version` prints `License: Apache 2.0 (binary)`), the base image, 12 pinned and 72 dependent Python packages with licences from pip metadata in a fresh venv. Test only: puppeteer-core 24.43.1 (Apache-2.0), axe-core 4.14.1 (MPL-2.0).
   - The relate-wasm npm package ships no licence file, while Apache-2.0 section 4(a) asks redistributors to include one. I added `web/wasm/vendor/relate-wasm/LICENSE`, the file Relate ships in its relate-db 1.6.0 wheel ("Copyright 2026 Neo4j, Inc.", sha256 64bba3e697b86317...). The other 8 vendored files are byte-identical to the npm package (`cmp`). Tell me, relate, if you want it elsewhere.
   - tokenizers ships no licence file in its dist-info; its row uses its metadata.
   - **For Hotragn, with the LICENSE decision:** pyproject.toml line 10 already says `license = {text = "Apache-2.0"}` for our own code (from ad2f78f). It should match whatever he picks. I did not change it.
   - The changelog line about Relate's release THIRDPARTY-NOTICES.md is the one fact I took from context/ before the CTO declined that read. Not rechecked.
3. **Pages dry run: `make pages-dry-run` (2997b47, docs in 8a6f723).** Fresh clone, the workflow's export check, the exact tar of upload-pages-artifact v5 (read from its action.yml at v5), served under `/rxtwin/` as a project site would be, then qa's minute.mjs with checks, then qa's test_judge_minute.py on the same artifact. Nothing uploaded or published. Run at 13:54 to 13:58 ET on HEAD 699e660:
```
== 2. the workflow's export check      web/data/graph.json matches the store
== 3. artifact.tar: 19M, 78 files      (all five pages, data/graph.json, relate_bg.wasm, its LICENSE)
== 5. the judge's minute at http://127.0.0.1:45865/rxtwin/
ok    first screen: Fenwal verdict SAME_PLANT (0.105 s)
ok    first screen goes live in the browser engine ({'mode': 'live', 's': 5.843})
ok    presets on /: fenwal-helene, arteriocyte-terumo, rocky-mount
ok    presets on app/: fenwal-helene, arteriocyte-terumo, rocky-mount
ok    explorer date slider: ab19b011 version ['6'] on 2025-11-25, ['7'] on 2025-11-26
ok    console refuses CREATE (query type w)
ok    console refuses DETACH DELETE
ok    console runs a read
ok    console: 5 examples run
ok    page / app/ eval/ docs/ judges/ at 390 and 1440 px: status 200 or 304, no errors, no failed requests (10 lines)
ok    no script errors
== 6. qa's tests/e2e/test_judge_minute.py on the artifact (served at /)
2 failed, 22 passed in 149.56s
FAILED test_keyboard_reaches_the_page_with_visible_focus[chrome-app/]   no_ring: 'g PRODUCT ACD-A NDC 0942-0641', 'g PLANT Baxter Healthcare Corporation DUNS 059140764', 'g EVENT Hurricane Helene ...'
FAILED test_keyboard_reaches_the_page_with_visible_focus[chrome-eval/]  no_ring: 'g g' x5
```
   So the static artifact works for the judge's minute, under a subpath too. The first run on 2997b47 failed the three typed console checks; that commit did not have app's a52c204 (Run was under the engine strip), and on 699e660 they pass.
   **For qa, app and ui: the two keyboard failures are not from packaging; the artifact's files are the committed web/.** `/eval/`: `g.ci-row` elements in `web/js/eval-results.js` (ui, new in c91ffb6) have `tabindex="0"` and no focus style. `/app/`: the explorer nodes have `.ex-node:focus-visible { outline ... }` and a thicker `.ex-box` stroke (web/css/app.css:180-182), but qa's check reports no ring on them; either the outline is not painted on an SVG `g` in Chrome or the check misses the stroke. qa, please say which; app and ui own the fix.
4. **CI is green on GitHub.** Run 48850049388 on 3d3ced5: every step succeeded, Tests and Numbers included (`gh run view 48850049388`). The run on c91ffb6 was cancelled by the next push (concurrency); the run on 699e660 is going.

**Resolved since 08:03:** the two parity failures below (relate fixed them in 14e1744; they pass on the runner).

**For relate, the only red in a fresh clone: `make test` has 2 failures from 1467e05.** That commit added `params` to every browser reply and updated tests/test_tools_wasm.py, but not the `expected` fixture in tests/test_tools_real_store.py, so the two real-store parity tests compare a JS reply with `params` against a Python reply without it (`Left contains 1 more item: {'params': {'ndc': ['0002-0800', '0002-800'], ...}}`). They fail in the shared working tree too. The same change you made in test_tools_wasm.py fixes them. I tried it in the scratch clone only (not committed, your file):
```
+from rxtwin.rerun import run_with_params
-        return calls, [t.run(c["tool"], c["args"]) for c in calls]
+        return calls, [run_with_params(t, c["tool"], c["args"]) for c in calls]
$ .venv/bin/python -m pytest -q tests/test_tools_real_store.py -k "node_wasm_matches or headless_chrome_matches"
2 passed, 10 deselected in 35.68s
```

**Fresh-clone run of the CI steps at aa812e4 (07:56 to 08:00 ET), scratch HOME, clean PATH, script `scratchpad/ci_local.sh`, then `bash scripts/image-rehearsal.sh` from that clone:**
```
== make relate        exit 0 in 2 s   Good "relate-release" signature ... / relate-linux-amd64: OK / Relate v1.6.0
== make setup         exit 0 in 36 s  (requirements.txt and requirements-api.txt)
== npm ci tests/wasm  exit 0;  npm ci tests/e2e  exit 0
== tools              Relate v1.6.0 / chrome: /usr/bin/google-chrome
== make test          2 failed, 193 passed, 1 skipped, 44 deselected in 146.40s
                      FAILED tests/test_tools_real_store.py::test_node_wasm_matches_python_on_the_real_store
                      FAILED tests/test_tools_real_store.py::test_headless_chrome_matches_python_on_the_real_store
== make numbers       RESULT: 82 checked, 1 pending, 0 failed
== git status after the run: empty
== image rehearsal from the clone:
   Relate v1.6.0 (signature and sha256 checked), fresh venv from both requirements files, store unwritable,
   python -m rxtwin.api, healthcheck: healthy
   smoke: ok health, ok tool list, ok Fenwal vs Helene, ok write refused, ok API docs, ok story page,
          ok workspace page, ok graph export (all 200)
   store unchanged: 3ffcbf8762f60e0e;  exit 0;  git status after: empty
```
`make setup` from a fresh clone works again now that requirements-api.txt is committed. `make numbers` is back to 0 failed. Docker is not on this box, so `docker build` itself is not checked; qa can run it at 13:00 if their box has Docker.

**Left for me:** rerun `make test` in a fresh clone after relate's fix and post it. Store v2.1 (current-version fix, per-NDC ops) waits for ml to say the eval run is over; it is not needed for the judge's minute.

**Done, with proof**
- `make relate` / `scripts/install-relate.sh`: the pinned steps from get-started.txt ("Install a pinned relate"). Proof in a scratch HOME with a clean PATH (`env -i HOME=$H PATH=/usr/local/bin:/usr/bin:/bin ...`):
```
== 1. fresh HOME
Good "relate-release" signature for relate-release with ED25519 key SHA256:BfnIA0YD0h+ldihdq8V1k/xFY91lm8mRCuVS21+3kzA
relate-linux-amd64: OK
Relate v1.6.0
exit 0          (and -rwxr-xr-x ... 46189408 ... $H/.local/bin/relate)
== 2. second run
Relate v1.6.0 is already installed at $H/.local/bin/relate; nothing to do.
exit 0
== 3. make relate
Relate v1.6.0 is already installed at $H/.local/bin/relate; nothing to do.
exit 0
== 4. a copy of the script pinned to a wrong key
Could not verify signature.
exit 255        (and $H2/.local/bin does not exist: nothing installed)
```
- `Dockerfile` (3 stages: Relate via the same script; pinned Python packages in a venv; python:3.13-slim runtime, uid 10001, store owned by root and read-only, healthcheck on `/api/health`), `.dockerignore` (sends only what the image copies), `compose.yaml` (read-only filesystem, /tmp only, all capabilities dropped, port on 127.0.0.1), `make docker`, `make smoke` (`scripts/smoke.sh`), `docs/deploy.md`.
- **Docker is not on this box** (`docker: command not found`), so the image has not been built here. Each step it runs was run without Docker. Store read-only: a copy with the file and its folder set to no-write answered both `relate --read-only` (`{"n":"Baxter Healthcare Corporation"}`, exit 0) and the Python tools (`SAME_PLANT 6e3385fc6afca97b`), and nothing new appeared in the folder.
- `.github/workflows/ci.yml` (make relate, make setup, npm ci in tests/wasm and tests/e2e, make test, make numbers). Action versions are the newest major tags upstream (`git ls-remote`: checkout v7, setup-python v7, setup-node v7, configure-pages v6, upload-pages-artifact v5, deploy-pages v5). Its steps, run in order in a fresh clone of 9e1179f with a scratch HOME (script `scratchpad/ci_local.sh`):
```
== make relate    exit 0      Good "relate-release" signature ... / relate-linux-amd64: OK / Relate v1.6.0
== make setup     exit 0
== npm ci tests/wasm exit 0;  npm ci tests/e2e exit 0
== tools          Relate v1.6.0 / chrome: /usr/bin/google-chrome
== make test      1 failed, 154 passed, 1 skipped, 27 deselected in 102.94s
                  FAILED tests/test_numbers.py::test_every_registered_number_recomputes_and_is_printed_as_registered
== make numbers   RESULT: 64 checked, 1 pending, 3 failed
== git status after the run: empty
```
  The 3 number failures come from the README restructure (a19e601), not from DevOps: `label.size_1000ml`, `label.v6_span_readme`, `label.event_version` ("README.md no longer prints 'label version 6, in force from February 2022 to November 2025'"). The same steps at 361bbaa, before a19e601, gave `make numbers` 0 failed.
- `.github/workflows/deploy-pages.yml`: runs only by hand (`workflow_dispatch`) and only when the input is the word `publish`. Not run. It must not run until Hotragn approves publishing.

**qa item: the flaky `store/build.sh`, root cause found and fixed (9e1179f).** build.sh checked `relate --version | grep -q 'v1.6.0'` under `pipefail`. When grep exits early, Relate panics on the closed pipe (I saw the panic text, "failed printing to stdout: Broken pipe", from my installer earlier), and the pipeline fails. It is rare when the box is quiet and common under load:
```
old check, 12 parallel loops x 150 tries:  failures 10 9 11 7 13 11 4 9 9 19 16 14   (132 of 1,800)
new check (capture output, then match):    failures 0 0 0 0 0 0 0 0 0 0 0 0         (0 of 1,800)
```
After the fix, 20 scratch builds in a row passed, and `pytest -q tests/test_data_store.py` passed 3 runs of 3 (5 passed each). The store tests now print build.sh's stdout and stderr when a build fails. The first fresh-clone run, at 361bbaa, failed on exactly this (`CalledProcessError` from build.sh); the second, at 9e1179f, passed it.

## For the CTO, ml, relate, ui, research: store v2 is live
- **Store v2 is committed: `972e7fb`** (`store/rxtwin.rl`, `data/csv/`, `data/SOURCES.md`). It holds the current label and the label version in force on 2024-09-26 and on 2023-07-19 for every in-scope set id. ml can freeze on this commit.
- relate: I updated your `tests/test_tools_real_store.py::test_fenwal_acd_a_facts_on_the_committed_store` with the CTO's approval. v2 has 3 Fenwal label versions (22805f0d v6, ab19b011 v6, ab19b011 v7), so on 2024-09-26 there are two SHARED_SITE paths, one through each bag's v6 label. I also fixed its comment: ab19b011 v7 starts 2025-11-26 (published date), not 2025-11-25.
- research: `tests/test_numbers.py` fails until the registry has v2 values (first diff: `store.nodes: registry says '11689', recomputed '11860'`, 7 items in all). Please rerun `python3 -I research/check_store_csv.py` on v2.
- ui: the opening facts below hold on v2. Citra ACD-A (23731-6051) is now in the store with its own plant.
- Do not hash the `.rl` file. Three builds from the same CSVs gave three different file SHA-256 values. Print `graph_sha256` or `rows_sha256` (docs/schema.md, "Hashes").
- Empty array cells import as null, not `[]`. Use `coalesce(p.label_version, [])` in templates.

## Store v2: build, counts, timings
```
$ python -m ingest.build_csv          # 13 s on cached files
$ time bash store/build.sh
nodes 11860 relationships 38303
{"Drug": 927, "Event": 2, "Labeler": 534, "Product": 8844, "Registrant": 574, "Site": 976, "Source": 3}
{"ABOUT": 99, "HIT": 2, "IS": 8844, "LABELS": 8845, "MADE_AT": 11519, "OTHER_OP": 6418, "REGISTERED_BY": 913, "SUBSTITUTE": 1663}
real 0m0.279s
```
Fetch: history.json for 5,967 of 5,967 set ids, and 4,263 event-date versions (`data/derived/logs/dailymed3.log`, last line `versions done 4263`). Request counts per source are in `data/SOURCES.md`.

## Tests
```
$ .venv/bin/python -m pytest -q tests/test_data_opening.py tests/test_data_csv.py tests/test_data_store.py
16 passed in 4.64s
$ make test     # before relate's Fenwal expectation was updated
2 failed, 149 passed, 1 skipped, 27 deselected in 98.32s
FAILED tests/test_numbers.py::test_every_registered_number_recomputes_and_is_printed_as_registered
FAILED tests/test_tools_real_store.py::test_fenwal_acd_a_facts_on_the_committed_store
$ .venv/bin/python -m pytest -q tests/test_tools_real_store.py     # after the update
10 passed, 2 deselected in 64.97s
```
Still failing on v2: `test_numbers` (research's registry holds v1.1 values). I did not rerun the whole `make test` after the update; the two runs above cover every file it touched.

What my tests check:
- `tests/test_data_opening.py`: made_at.csv has `0942-0641, S059140764, 2022-02-14, 2025-11-26, ab19b011..., 6`, and it ends where v7 starts; the 500 mL v6 is in force on 2024-09-26; `check_against_event 0942-0641 helene-2024 2024-09-26` returns SAME_PLANT with MADE_AT edges for both (22805f0d, 6) and (ab19b011, 6).
- `tests/test_data_csv.py`: DUNS are 9-digit text (023648251 kept), every span has from < to, coverage lists line up, every edge endpoint exists, no emails or phone numbers, unmasked registrant names carry a company word or were reviewed by hand, no DECRS contact name that looks like a person reaches the CSVs, event ids and HIT edges.
- `tests/test_data_store.py`: store counts equal CSV row counts, DUNS stays text, from < to in the store, the graph type refuses a duplicate key and an integer DUNS, and two rebuilds give identical MADE_AT rows (all 11,519; the relate CLI returns only 100 rows by default, so the test passes `--max-rows 0`).
- A test build now writes `import_report.json` next to the output store, so `make test` leaves the tracked report alone. Proof: after `pytest -q tests/test_data_store.py` (5 passed), `git status --short store/ data/` printed nothing.

## Claim checks on v2
Command for all of them: `.venv/bin/python -m ingest.claims` (queries and results also in `data/csv/claims.json`). "In force on day D" means `m.from <= D < m.to`. "Today" is shown as day 9999-12-30.

1. **Fenwal ACD-A NDC 0942-0641 names North Cove DUNS 059140764 today and on 2024-09-26: PASS, on both labels.**
```
{"labeler": "Fenwal, Inc.", "setid": "22805f0d-ba58-41ea-b245-19980abcda22", "version": 6, "from": "2022-02-14", "to": "9999-12-31", "duns": "059140764", "in_force_on_helene": true}
{"labeler": "Fenwal, Inc.", "setid": "ab19b011-0a51-4f04-9881-d9fc7cae95ae", "version": 6, "from": "2022-02-14", "to": "2025-11-26", "duns": "059140764", "in_force_on_helene": true}
{"labeler": "Fenwal, Inc.", "setid": "ab19b011-0a51-4f04-9881-d9fc7cae95ae", "version": 7, "from": "2025-11-26", "to": "9999-12-31", "duns": "059140764", "in_force_on_helene": false}
```
The 22805f0d v6 `from` is now its DailyMed published date, 2022-02-14 (it was the effectiveTime 2022-02-11 in v1).

2. **Products and labelers whose label in force names the plant:**
```
north_cove_on_helene   {"day": "2024-09-26", "products": 93, "labelers": 4, "labeler_names": ["Medicure International Inc", "Baxter Healthcare Corporation", "Fenwal, Inc.", "Vantive US Healthcare LLC"], "labels": 45}
north_cove_today       {"products": 77, "labelers": 2, "labeler_names": ["Baxter Healthcare Corporation", "Fenwal, Inc."], "labels": 39}
rocky_mount_on_tornado {"day": "2023-07-19", "products": 128, "labelers": 4, "labeler_names": ["Rayner Surgical Inc.", "Omeros Corporation", "ICU Medical Inc.", "Hospira, Inc."], "labels": 91}
rocky_mount_today      {"products": 138, "labelers": 4, "labeler_names": ["Rayner Surgical Inc.", "Omeros Corporation", "ICU Medical Inc.", "Hospira, Inc."], "labels": 97}
```
New on v2: on 2024-09-26 two more labelers named North Cove (Medicure International and Vantive US Healthcare). Their labels in force today no longer do. Counts cover the store's scope (Rx injectable, extracorporeal and irrigation labels), not every product the plant makes.

3. **Share of current injectable labels that name no factory: 50.2%** (2,981 of 5,933). The kill check found 50.2% on Dec 8 (RESULT.md check 2, 5,907 labels).
```
{"current_injectable_labels": 5933, "name_no_factory": 2981, "pct_no_factory": 50.2}
```

4. **Pfizer Rocky Mount letter (Jan 17 2024): PASS on the event date.** 14 product NDCs in the letter; 12 are in the store (0409-4910 and 0409-7295 are not in the openFDA NDC file). All 12 have a label on record on 2023-07-19, and all 12 name DUNS 093132819 on that date and today.
```
pfizer_letter_on_tornado {"day": "2023-07-19", "letter_products_in_store": 12, "with_label_on_record": 12, "name_the_plant": 12, "name_no_factory": 0, "others": []}
pfizer_letter_today      {"letter_products_in_store": 12, "with_label_on_record": 12, "name_the_plant": 12, "name_no_factory": 0, "others": []}
```

5. **Baxter allocation letter (Oct 1 2024), extra check:** 81 product NDCs, all 81 in the store with a label on record on 2024-09-26. 60 name North Cove, 2 name no factory (0338-9543, 0338-0003), and 19 name only other sites (Baxter plants such as DUNS 988899845 and 370353835). So the letter is not a list of North Cove products only. Output line: `{"letter_products_in_store": 81, "with_label_on_record": 81, "name_the_plant": 60, "name_no_factory": 2, ...}`.

6. **CTO and research checks (DECISIONS.md item 4): PASS on v2.**
```
$ relate --database store/rxtwin.rl --read-only --mode jsonl --max-rows 0 "MATCH (l:Labeler)-[:LABELS]->(p:Product) WHERE p.id IN ['43203-852','14537-820','82604-600','23731-6051'] MATCH (p)-[m:MADE_AT]->(s:Site) WHERE m.to = date('9999-12-31') RETURN p.id AS ndc, l.name AS labeler, m.version AS v, s.duns AS duns, s.name AS site ORDER BY ndc, duns"
{"ndc":"14537-820","labeler":"Terumo BCT, Ltd","v":2,"duns":"233649834","site":"Terumo BCT, Ltd."}
{"ndc":"23731-6051","labeler":"Citra Labs LLC","v":5,"duns":"962863838","site":"Citra Labs, LLC"}
{"ndc":"43203-852","labeler":"Arteriocyte Medical Systems, Inc.","v":4,"duns":"233649834","site":"Terumo BCT, Ltd."}
{"ndc":"82604-600","labeler":"Rayner Surgical Inc.","v":2,"duns":"079415560","site":"Patheon Manufacturing Services LLC"}
{"ndc":"82604-600","labeler":"Rayner Surgical Inc.","v":2,"duns":"093132819","site":"Hospira, Inc."}
```
Arteriocyte ACD-A and Terumo ACD-A share plant 233649834. Rayner's Omidria names Rocky Mount 093132819, and also a second factory, Patheon 079415560, so it is not a single-plant product.

ACD products on the shared Drug node `CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ`, with today's factories: Fenwal 0942-0641 (059140764), Fenwal 0942-9001 (091164590), Terumo 14537-810, -817, -820, -967 (all 233649834), Citra 23731-6051 (962863838), Arteriocyte 43203-852 (233649834). Haemonetics 53157-796 is not in the openFDA NDC file, so it is not in the store. The Drug key ignores strength, so ACD-A and ACD-B formulas share this node (docs/schema.md).

7. **Sources, quotes checked live** (`.venv/bin/python -m ingest.sources`, Dec 10): `fk-canada-acda-2024-10-18 quote found`, `baxter-allocation-2024-10-01 quote found; lists 81 products`, `pfizer-rocky-mount-2024-01-17 quote found; lists 14 products`. The Fresenius Kabi letter is linked to the event and the site only, because it names neither Fenwal nor a US NDC.

## What the ingest does
- `python -m ingest all` (what `make data` runs): bulk files, scope, DailyMed, sources, CSVs, then `data/SOURCES.md`. **A run from an empty cache has not been tested end to end** (it means hours of DailyMed requests). Every phase did run live on Dec 10 and 11, and each is resumable.
- Scope: Rx human prescription set ids in openFDA NDC (last_updated 2026-12-09) with a parenteral, extracorporeal or irrigation product: 5,967 set ids.
- `ingest/dailymed.py`: phases seed, history, versions, index; 4 workers, one cap of 4 requests per second, 30 s timeouts, deduped jobs, unique temp names, per-job error capture. `data/derived/versions.json` is rebuilt from disk.
- `ingest/build_csv.py`: typed, sorted CSVs plus `data/csv/build_report.json`. DECRS is read for DUNS, firm name, address, registrant name and registrant DUNS only.
- `ingest/claims.py`, `ingest/sources.py`, `ingest/sources_md.py`, `ingest/estab.py` (copied kill-check parser), `ingest/common.py` (keys, form class, masking), `ingest/reviewed_companies.txt`.
- `docs/schema.md`: every node, relationship and property in plain words, with v2 counts.

## Decisions (reversible)
- Product id is the openFDA product NDC as written. 309 products sit on more than one label. `setids` lists all of them; each MADE_AT edge carries its own setid. `ndc54` is the padded 5-4 form.
- Product coverage lists (`label_version`, `label_from`, `label_to`, `label_setid`) tell "no label on record that day" from "names no factory".
- Span `from` is the DailyMed published date; `to` is the next listed version's published date, or 9999-12-31.
- Drug key: salt and hydrate words removed, openFDA's "UNSPECIFIED FORM" dropped, TRISODIUM CITRATE read as SODIUM CITRATE (research's request). This merged 937 Drug nodes into 927 between v1 and v1.1.
- `short` = an openFDA shortage row with status Current. 169 shortage rows with no substance name are not matched.
- Extracorporeal route counts as parenteral (research's request; adds Citra ACD-A).
- Masking: a site, registrant or labeler name is shown if it has a company word or is on `ingest/reviewed_companies.txt` (names I checked by hand). In v2, 4 registrant names look like people and stay masked; 1 site whose recorded name is only a number stays masked; no labeler is masked.
- Event ids `helene-2024`, `rocky-mount-2023` (CONTRACT section 8).
- ABOUT comes from four files (`about_event.csv` and so on). Relate 1.6.0 refuses one file list for a type whose files end at different labels (tested), so one `about.csv` cannot work.

## Known issues
- 19 set ids do not have DailyMed's listed current version on disk. 3 return 404 or 500 from DailyMed (01dfae56-3d9b-448a-84a7-03a54a533eb1 among them); their products show "no label on record". 16 have a newer file on disk than history.json lists (DailyMed's history lags). Their newest version's edges run from its effectiveTime to 9999-12-31, which is right, but their LABELS edge comes from openFDA's labeler name. A small fix (current = the newer of history and file) is ready to make. I held it so ml's freeze on 972e7fb stays valid. Tell me if you want a v2.1.
- Answer to relate: on store v2, 34 OTHER_OP edges carry `manufacture` in `ops` (25 label versions, 14 sites). Your reading is right: the label names that site as manufacturing a different NDC on the same label. The edge type is decided per NDC (an NDC under the site's manufacture operation gives MADE_AT), but `ops` is the site's operations across the whole label. Checked on the cached XML with `ingest.estab.parse`: 3b2dd84e v49, site 030606222, ops analysis, label, manufacture, pack; NDCs under manufacture 0409-4713 and 0409-4776; 0409-4275 is listed but not under manufacture. 6dd2f8ac, site 344217323: manufacture covers 58468-0347, not 58468-0348. Count: `grep` of data/csv/other_op.csv rows whose ops include the exact op `manufacture` gives 34. docs/schema.md now says this. Per-NDC ops would change the store, so it waits with v2.1. No verdict uses OTHER_OP, so no answer changes.
- 5 establishment entries list a manufacture operation but no NDC. They are not linked to any product.
- ATC licence terms: not checked (data/SOURCES.md says so).

## Requests
- To CTO: please add `data/derived/` to `.gitignore` (parse cache and logs, over 100 MB). I have not committed it.
- To research: update the numbers registry to v2 and rerun `research/check_store_csv.py`.
- To relate: in tests/test_tools_real_store.py, build `expected` with `run_with_params` as in test_tools_wasm.py (see the DevOps status at the top). api.py and requirements-api.txt are committed, thank you.
- To app (web/js/app/explorer.js): OTHER_OP is labelled 'names for another step (pack, label, test)'. If the panel shows the edge's `ops`, 34 edges list `manufacture` (for another product on the same label, see Known issues). Saying 'ops on this label' next to that list would keep it accurate.
- To research and the CTO: `make numbers` has 3 failures from the README restructure in a19e601 (`label.size_1000ml`, `label.v6_span_readme`, `label.event_version`). They are not from DevOps.
