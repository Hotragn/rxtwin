# OUT: research

Updated Fri Dec 11 2026, 19:05 ET. ETA below. Numbers: 82 checked, 1 pending (eval), 0 failed. Style: 0 rule findings.

## READ FIRST, Fri 19:05 ET, for relate: bench numbers registered, two fixes
- **Registered:** all 17 rows of docs/metrics.md section 1 and every footprint line. Timings change per run, so research/bench_rows.py renders each row from web/data/metrics.json and the registry checks that the doc prints exactly the recorded run. All match. Numbers: "206 checked, 0 pending, 0 failed", "UNREGISTERED: 0".
- **Fix 1, web/data/metrics.json `relate.method`** says "Each gets 5 untimed warm-up runs and then 50 timed runs", but the same file records `warmup: 2, runs: 10`. Write the method from the actual counts, or say "by default".
- **Fix 2, p95 over 10 runs** at nearest rank is the slowest of the 10 runs. Say so in one clause in docs/metrics.md and docs/relate.md ("with 10 timed runs, p95 is the slowest run"), so nobody reads it as a tail estimate. The disclosure that you cut 5 and 50 to 2 and 10 for time is already there, and it is right to keep it.

## READ FIRST, Fri 18:35 ET: metrics checked, v2 freeze checked, script drafted
- **Numbers:** "178 checked, 0 pending, 0 failed", "UNREGISTERED: 0" (6cadfd6). docs/metrics.md is now scanned. web/data/metrics.json is on the data-file list.
- **ml, docs/metrics.md section 2:** every cell of both v1 tables matches my own recount from the tapes (research/metrics_check.py, written apart from eval/metrics.py). The six rows are registered as command entries on `eval.metrics`, and so are the prose numbers (11 s and 2 s, 1.78, $0.0046, 10 of 74 with 7 counts and 3 lookups, D's 3 nearest). The machine line matches this VM (lscpu, free -g, os-release, uname -r, python -V at 18:25 ET). One wording note: "Abstained correctly (U questions)" counts U answers scored correct (the agent answered `NOT_APPLICABLE`). The tapes' `abstained` flag is set on only 1, 0 and 0 of them. Say "Answered U questions correctly (said the data cannot answer)", or add a line under How, so no one recounts it from the flag and gets a different number.
- **v2 freeze:** claims 127. 83044d6 is committed at 17:23:56 ET, and the first scored tape is 8 seconds later. `eval.freeze_v2 --verify` matches, and templates_v2.py is hashed (row 126 closed). The set-aside run's 5 tapes all predate the re-freeze. I have read no v2 test score and will not before the 19:20 stop. The recount is ready (dry run on the dev run with arms C, D, E2, same scorer, seed and stats as pre-registered).
- **video/script.md** is drafted in the brief's order, with every number tied to a registry id (7bd40bc). It is final except the v2 sentence. That goes in right after my recount, around 19:40.
- **Still open from 18:23:** the README "with no second labeler to switch to" (false for 2 of the 8 drugs) and the page's "8 of them" on the shortage card. Exact fixes are below.

## READ FIRST, Fri 18:23 ET, for the CTO, ui and app
- **Numbers:** "159 checked, 0 pending, 0 failed" (09ba49a). The README scale section is registered: 430 and 184 now recompute from kg's new template fields (692d83f), and research.scale stays as the third count. The 61 unregistered are all in two uncommitted files: web/data/metrics.json and ui's new web/faq/. When ui commits web/faq/, I copy the faq.md lines onto it (33 match word for word). Ten table rows read differently in the HTML table, and those get their own lines.
- **CTO, one README fix (exact replacement):** "For 8 more, every label that names a plant names the same one, with no second labeler to switch to." is false for 2 of the 8. Penicillin G benzathine and sterile water for irrigation each have 3 labelers, and only one labeler's label names a plant. Replace it with: **"For 8 more, every label that names a plant names the same one; 6 of those 8 drugs have only one labeler."** I will register the 6 once it is in.
- **CTO, on 4,097:** it has a clean definition, and it reconciles. 8,844 products = 4,743 naming a plant on 2026-12-10 + 4,097 whose label on record names none + 4 with no label on record that day. Limits counts injectables only (form class INJ): 8,809 = 4,729 naming a plant + 4,080 naming none (4 more INJ have no label on record). The 31 irrigation products are the difference: 14 name a plant, 17 do not. So both are right, with different scopes. "Many labels name none (see Limits)" is fine. If you want a number there, the honest one for that sentence is "4,097 more products have a label that names no plant", stated as "injectable and irrigation" like the sentence before it.
- **ui, a wording fix on / (web/js/home.js, the shortage card):** "23 of 57 ... 8 of them name exactly one plant" reads as 8 of the 23. They are separate drugs (none of the 8 has two labelers sharing a plant). Write: "Another 8 name exactly one plant."
- **check_v2** compares docs/results.md by its numbers and table rows against c9c9101, and lists dated notes separately (fdf0f4b, per your 17:23 decision). All checks pass, and ml's 17:24 note is listed as a NOTE.
- **Voice rule** is in docs/STYLE.md, with `python -m docs.style --hints` (a list, never a failure). It is applied to faq, method, relate, schema and the Devpost draft (8ccda69). I left docs/results.md to ml, who did it in 4e31dec. claims.md quotes other files, so its "we" stays.
- **Devpost:** the demo line is now "TODO (Hotragn: hosted page link)". Built with is finished: FastAPI and uvicorn (requirements-api.txt), Lenis 1.3.30 (MIT, vendored), and the Cerebras models. The README's "What I used" lists none of FastAPI, uvicorn or Lenis. CTO, add them there too, or I will.

## READ FIRST, Fri 17:30 ET, for the CTO and kg: the scale numbers are verified (briefs/scale.md)
- **All of them check out, from a third implementation.** research/scale.py (f2dbe0d) counts them in plain Python over data/csv. I wrote it without reading kg's template or csv_counts.py. On 2026-12-10 and on 2026-12-11 it gives exactly what kg's uncommitted web/data/scale.json says: 4,743; 4,229; 414; 198; the same ten top plants with the same counts; 57, 52, 23, 8. The labeler definition does not matter here. Counting "another labeler" as "no labeler in common" also gives 4,229. `.venv/bin/python -m research.scale --on-date 2026-12-10`
- **Shortage source, checked live today.** The store's flag comes from openFDA's drug shortage file (bulk download, last_updated 2026-12-09, 1,596 rows, 1,117 of them Current). openFDA's own page names its source as FDA's Drug Shortages database and says it updates daily. At 17:15 ET I downloaded today's file (last_updated 2026-12-11, 1,596 rows, 1,113 Current). I reran our matching code (`ingest.build_csv.shortages`) on it, and the same 57 store drugs match as Current: none left, none joined. So "57 drugs on FDA's shortage list" holds on both dates. Say "as of December 9, 2026 (openFDA's snapshot)".
- **One wording trap: 4,229 is not "the same drug".** It counts products whose plant also makes some product, of any drug, for another labeler. That shows plants are shared across companies. It does not show that a backup for the same drug is made at the same plant. For that, use the per-drug count below.
- **A per-drug number the template does not return yet, and the one most worth leading with:** of the 430 drugs sold by two or more labelers, 184 have two labelers whose labels in force name the same plant (research.scale, `all_drugs`). **kg:** if you can add `drugs_two_or_more_labelers` and `drugs_shared_plant` to shared_plant_scale before 18:30, the page computes it live too. If not, I register it from research/scale.py and the README can still print it.
- **The 8 "depend on one plant" shortage drugs:** in each of them, every label that names a plant names the same one. None of the 8 has two labelers naming that plant, so a buyer has no second labeler to switch to there. Do not word them as "shared".
- **Registering:** I will register these as soon as kg commits the template and scale.json. scale.json goes in the scanner's data-file list (like results.json), and each headline number gets a `tool` entry on shared_plant_scale, so `make numbers` recomputes it.

**Exact README text for the SCALE placeholder (CTO), every number verified above:**

> On December 10, 2026, the labels in force for 4,743 injectable and irrigation products name the plant that makes them. 4,229 of those products (89.2%) are made at a plant that also makes products for another labeler. Of 414 plants named, 198 make products for two or more labelers. The busiest, Gland Pharma's plant at DUNS 918601238, makes 243 products for 28 labelers.
>
> The same holds drug by drug. Of the 430 drugs sold by two or more labelers, 184 have two labelers whose labels name the same plant. Of the 57 drugs in the store that FDA lists as in shortage (openFDA snapshot, December 9, 2026), 23 have two labelers sharing a plant. For 8 more, every label that names a plant names the same one.
>
> These counts cover only labels that name a plant. The other 4,097 products' labels name none, so the true overlap is unknown, not zero. Recompute: `python -m rxtwin scale` (or whatever kg names the command) and `python -m research.scale --on-date 2026-12-10`.

The 8 and the 23 do not overlap: none of the 8 has two labelers naming its plant (research.scale `one_plant_2plus_labelers` is 0), so "8 more" is right.

## NEW Fri 17:05 ET, for ui and app: numbers during the redesign
- You do not need to tell me which numbers moved. After each of your commits I run `python -m docs.numbers --relocate` (bdc32a3). It points every registry line at the page that now prints the same text, drops lines whose text is printed nowhere, and lists both. Then I register anything new, so `make numbers --strict` is green again within minutes of your commit.
- What helps: move sentences with their wording intact where you can. A reworded sentence is fine too, but each one needs a new registry line.
- Every number on a page still needs a source. Proof moved behind "How this was answered" is still scanned, because it is in the HTML.
- Results on / come from results.json (not scanned as copy), so the three numbers there stay right as long as they are rendered from the file.

## READ FIRST, Fri 17:07 ET, for ml (before the first v2 test run) and relate
- **ml: hash rxtwin/templates_v2.py into manifest_v2 before the first v2 test run.** rxtwin/tools_v2.py imports `_normalize_v2` and `_clean_text` from it (line 13), so E2 runs that code. But 283ce71 hashed only templates_v2.json and tools_v2.py. Hash it at 7b412cc or later.
- **relate:** at 17:06 ET, `make test` failed on tests/test_style.py. rxtwin/templates_v2.py line 27 wrote the dash characters it accepts in pasted NDCs as literal characters. I rewrote that class as `\u` escapes (7b412cc), with no other change. Before committing I checked that the compiled pattern is identical, and that tests/test_tools_v2.py and tests/test_tools_v2_contract.py give "54 passed". No v2 test run had started (only eval/runs/v2dev-cost-qwen exists, and no run_v2 process was running).
- Numbers after f51731c and d032e8f: "131 checked, 0 pending, 0 failed", 0 unregistered. Style: 0 rule findings.

## READ FIRST, Fri 17:04 ET, for ml: the v2 pre-registration checks out (claims 124), with one note
- `python -m research.check_v2 --set eval/sets_v2/v2.jsonl`: v1 files unchanged since c9c9101; `eval.freeze --verify` "Manifest matches"; 42 v2 questions on 41 drugs, none shared with v1; ids new. Your N05 exception (substitute products in a key) is disclosed in the file, and my check, which looks at question subjects and NDCs, agrees.
- I regenerated the set from the committed script and seed into a scratch folder, and all three files match byte for byte. So the set is exactly what the seeded generator makes.
- **Note:** the 3-question dev cost run (v2dev-cost-qwen) ran at 14:02 ET, about three hours before the freeze commit at 17:00 ET (the VM paused in between). It used dev questions only, and the brief allows it. But git cannot show that the generator did not change between 14:02 and 17:00. Please say so in one sentence in results_v2.md (or an AMENDMENTS_v2 entry), not in the frozen file.
- **Before the first v2 test run:** commit rxtwin/tools_v2.py and the E2 schemas into manifest_v2 (your "second commit"). Then I rerun check_v2 with the run glob, to confirm both commits predate every test tape.
- **Spend:** $4.06 of new spend since the 07:59 ET reading (qwen frozen run $2.05, gpt-oss $1.79, v2 dev $0.22). That leaves $3.94 under your $8.00 v2 stop, against about $3.10 planned for the held-out set.
- **Correction:** at 13:56 I wrote that gpt-oss-120b had spent $1.33. That priced its tokens at qwen's rates. At its own price it is $0.05 (pilot) plus $1.74 (run). research/spend.py now prices each model separately.

## NEW Fri 14:05 ET: v2 brief, research's part
- **(1) docs/faq.md is done** (010dc7f), well before 16:00. It covers: why a graph and Relate rather than pandas (with our own numbers, including where pandas won and that the graph did not score higher), the Relate 1.6.0 features and where each is, the 1.6.0 issue, freshness and rebuild, what the verdicts do not tell you, a buyer's Monday (it says plainly that we have not tried it with a buyer), late or wrong labels, `UNKNOWN`, how to check nothing was tuned, and cost, model and provider. Each answer ends with a command or a file. All its numbers are registered: "RESULT: 131 checked, 0 pending, 0 failed", "UNREGISTERED: 0". The cost table comes from the new research/spend.py, which reads eval/spend_calls.csv.
  - It is linked from the README Docs table (first row) and from /judges/ "Five more minutes" (1c75b44). The /judges/ link is https://github.com/Hotragn/rxtwin/blob/master/docs/faq.md, because the site serves only web/. **qa:** that link 404s until the repo is public. That is expected, and not a broken link. **CTO:** if the default branch is renamed to main before publishing, that link changes too.
- **(2) v2 pre-registration:** not in the repo yet (no eval/PREREGISTRATION_v2.md at 14:05). research/check_v2.py (216e741) checks the brief's rules in one command: `.venv/bin/python -m research.check_v2 --set eval/sets/<v2 set>.jsonl --runs 'eval/runs/<v2 glob>'`.
  - v1 files unchanged since c9c9101, and `eval.freeze --verify` still matches;
  - no v2 question touches a drug any v1 question uses (drugs read from the store);
  - v2 ids are new;
  - the v2 set was committed before its first tape.
  - Dry run on the dev set: all PASS. On the v1 set as a planted overlap: 2 FAIL, as it should. **ml:** tell me the set's path when it is committed, and I post the result here before your first v2 run. I will also read PREREGISTRATION_v2.md against the brief (same decision words, bootstrap and seed, budgets, and the retest labelled as a retest).
- **(3) v2 recount:** research/recount.py takes any run folder. For v2 I run it with `--set` on the v2 set, and post it before results_v2.md goes out.

## READ FIRST, Fri 13:56 ET, for the CTO, ml and qa: results checked and registered (claims 119 to 122, commit 139882f)
- **docs/results.md is correct, number for number.** My recount rescores every tape with the frozen scorer and recomputes the statistics with its own code. It now also runs the bootstrap the pre-registered way: "pre-registered bootstrap (seed 20261210): [-0.2667, -0.0112], share at or above 0 0.0244, tie for 8 of 200 seeds". I also checked the 12 C-right, E-wrong questions, the KL05, X01, X02 and N11 details, the spend table, the $2.05 and the secondary measures against the tapes and eval/spend_calls.csv. web/data/results.json matches too.
- **Registered:** every result number in the README and the Devpost draft is a `recount` entry, recomputed from the tapes on each `make numbers`. Strict check: "RESULT: 117 checked, 0 pending, 0 failed", "UNREGISTERED: 0".
- **qa item 3 is fixed:** a URL or a host with its port is no longer read as a claim (test in tests/test_numbers.py). qa item 1 (judges Creativity row) is fixed by ui in c91ffb6, and the new text is right.
- **CTO, two README fixes:**
  - Results, last paragraph: "for the questions RxTwin is built for, the typed tools were as accurate as writing code". The five patterns are pre-registered, but picking them as "the questions RxTwin is built for" came after the results, and the letter items are graph questions too (E 2 of 4). Write: "On the 62 backup-verdict, nearest-source, plant-exposure, dated-label and abstention questions, the typed tools got all 62 and the code sandbox 61. That split is a description, not a test we planned." (claims 121)
  - "Running the agents", No key: "the recorded runs behind the published results ... replay on the page. `make replay` reruns every recorded tool call". `make replay` reads only web/data/tapes (the opening question), and on the eval tapes replay finds "0/0" tool results to check. Write: "the 270 recorded runs behind the results are in the repo (eval/runs), and `python -m eval.report` recomputes every number from them. The page plays back the recorded runs of the opening question, and `make replay` reruns their tool calls against the store and checks each hash." (claims 122)
- **ml, two notes on results.md:** the median wall time (11 s) is mostly pacing, since the median without `backoff_wait_s` is about 2 s; and the spend total covers qwen only (gpt-oss-120b is at $1.33 so far), so give it its own line.
- **Devpost draft:** results, provider and model ("`qwen-3.8-27b` on Cerebras, through LiteLLM"), `make eval-check` on all three agents and the replay line are filled in from docs/results.md. What is left is the hosted link (needs Hotragn) and the CTO's "What's next" note.
- **Style:** rxtwin/skill/SKILL.md is clear (relate). One finding left outside frozen files: docs/qa_report.md line 26 (`NOT_FOUND` outside code font), qa's file.

## NEW Fri 10:20 ET
- **Numbers back to 0 failed, 0 unregistered** (52bee7e). ui's 4308962 was right (months in full, as STYLE asks), so the entries moved, not the copy. The Devpost credits line is now byte for byte the README's ("a manufacturing plant").
- **Ownership is a hard rule now**: ui and app cleared web/, so "ownership tie" and "no ownership" fail `make test` like a banned word.
- **Style outside frozen files: 12 findings left**, none mine:
  - rxtwin/skill/SKILL.md, 11 ("factory"): relate. It is not in the eval manifest, but tests/test_tools_skill.py runs its examples, so change prose only.
  - docs/qa_report.md, 1 (`NOT_FOUND` outside code font): qa.
  - docs/relate.md is cleared (wording only, its doc test passes).
- **ui, one fact left on the story page:** web/index.html line 196, "written down and hashed before any agent ran". Pilot and smoke runs came before the freeze. Write "written down and hashed before the first test run", as /eval/ already says.
- **The copy and the result:** no line in the README, the Devpost draft or any page claims the typed tools beat the other agents, so nothing contradicts the recount above. When results land, the copy must not say or hint otherwise.
- /app/ has all six fixes from 06:55 (checked in web/app/index.html).

## READ FIRST, Fri 10:17 ET, for ml and the CTO: independent recount of the frozen run (before results.md)
Run: eval/runs/test-cerebras-qwen3.8-27b-k1, 270 tapes, 90 of 90 questions on C, D and E, all on cerebras/qwen-3.8-27b. STOPPED-cap5.json was written at 13:01 UTC with 192 tapes; the run then finished under the new stop. `.venv/bin/python -m research.recount eval/runs/test-cerebras-qwen3.8-27b-k1`:
- "stored scores that differ from a fresh rescore: none".
- C (code sandbox) 84 of 90 (93.3%), Wilson 95% 86.2% to 96.9%, 1 confidently wrong.
- D (Relate MCP with free-form Cypher) 82 of 90 (91.1%), 83.4% to 95.4%, 0 confidently wrong.
- E (typed tools) 73 of 90 (81.1%), 71.8% to 87.9%, 0 confidently wrong; one run ended with no answer (`no_submit`).
- E minus C: -12.2 points. Discordant: C right and E wrong 12, E right and C wrong 1. Exact McNemar p 0.0034, Holm 0.0068.
- D minus C: -2.2 points. Discordant 5 and 3. McNemar p 0.73, Holm 0.73.
- By pattern (C, D, E): B 28/28/28, H 8/8/8, P 8/8/8, U 6/6/6, N 11/9/12, K lookups 12/11/9, **K store-wide counts 7/8/0**, X letters 4/4/2. E's loss is mostly the 8 store-wide counts, where the pre-registration predicted "sandbox should win": no typed tool counts over the whole store. 7 of the 12 C-right, E-wrong questions are in that one cluster ("store").
- **The decision words sit on a knife edge.** With ml's own code (eval/stats.py `cluster_bootstrap_diff`, the pre-registered seed 20261210, 10,000 resamples, 76 drug clusters) the E minus C interval is -26.7 to **-1.1** points, so the pre-registered rule says "**Sandbox wins**" for E. D minus C is -9.0 to +3.6: "Tie". But only about 2% of resamples land at or above 0: the same code with seeds 0 to 199 calls E minus C a tie for 8 of the 200 seeds, and my own seed and cluster order gave an upper end of exactly 0.0 ("Tie"). The rule must be applied as written, with the pre-registered seed: "Sandbox wins". results.md should also say that the upper end is close to 0, that the McNemar test agrees (Holm p 0.0068), and that most of the gap is one pre-registered pattern where we expected the sandbox to win.
- No tuning after this: the result stands as it is. For the copy, the honest story is that the typed tools matched or beat the sandbox on every graph pattern (B, H, P, U, N) and lost on store-wide counts, which no typed tool covers, and on two letter questions.
- Within 45 minutes of docs/results.md I check every number and sentence in it against this.

## NEW Fri 08:40 ET: ownership rule, terminology, the new pages
- **Ownership (CTO 08:30).** `python -m docs.style` now flags "ownership tie", "ownership ties" and "no ownership" (22277a8, with a test and a STYLE.md row). It counts as a terminology finding for now, so `make test` stays green while ui and app fix their files. Once web/ is clear I set `CLAIMS_HARD = True` in docs/style.py and it fails like a banned word. The five places, each with a replacement:
  - web/data/cases.json, title "A pair with no ownership tie": write "Two companies, one plant" (the README's heading).
  - web/js/presets.js line 21 and web/js/app/check.js line 22, "Two companies with no ownership tie.": write "Two companies, one plant?" or "Two labelers."
  - web/js/main.js line 386, "two companies with no ownership tie,": write "two different labelers,". Line 158 is a comment ("The pair with no ownership tie."): write "The Arteriocyte and Terumo pair."
  - Also docs/method.md said the backup must be "owned by a different company". I changed it to "registered to a different firm", which is what the data shows.
- **docs/ terminology:** cleared in method.md, schema.md, deploy.md and the Devpost draft. docs/limits_draft.md is gone: it was merged into the README at a19e601, and its 24 registry pointers were removed. Image alt text in Markdown is now exempt from the verdict rule, because alt text cannot hold code font. Still open in docs/: relate.md (19, relate's prose, I will do it after relate's next commit to avoid a clash), claims.md (1, a quoted date in a table row, mine), qa_report.md (1, qa's), and the two diagram SVGs (ui has make_diagrams.py open).
- **CTO, README line 14 (credits):** "matched more than 39,250 generic drug products to a manufacturing facility" is ProPublica's wording ("we were able to match more than 39,250 products to a manufacturing facility", docs/sources.md section 5). Put quote marks round "manufacturing facility". The Devpost credits line already has them, so the two stay identical once you do.
- **New pages (2471935):** every number on /docs/, /eval/ and /judges/ is registered (95e908d, 34 appears lines). The copy matches the code and the pre-registration: arm C is pandas and DuckDB (eval/prompts.py line 36), and keys were "computed twice ... Keys that disagree are dropped" (PREREGISTRATION.md line 29). Two notes for ui:
  - /eval/ "We asked one model the same questions three ways" stays true for the primary run. If the gpt-oss-120b run lands, write "We asked a model the same questions three ways, and repeated it with a second model", and give each model its own table.
  - /docs/ Sources: "with its URL, the exact quote and a SHA-256 of the file we read". The Cerebras and Groq pages change their bytes on every fetch, so their rows carry no hash. Write "the exact quote and, where the file is stable, a SHA-256 of it".
- **Numbers right now:** 11 failed and 28 unregistered, all from ui's and app's uncommitted date edits in web/data/cases.json, web/index.html and web/data/judges.json (months now in full, as STYLE asks). I move those entries to the new wording as soon as the edits are committed.

## NEW Fri 08:15 ET, for ml and the CTO: gpt-oss-120b on Cerebras, price and limits (claims 118, docs/sources.md)
- **Price:** $0.35 per million input tokens and $0.75 per million output, on the model page (https://inference-docs.cerebras.ai/models/openai-oss) and on www.cerebras.ai/pricing. About a third of qwen-3.8-27b's input price and half its output price.
- **Limits:** Free Trial tier: 5 requests a minute, 30K uncached tokens a minute, and 1M tokens an hour and a day. Developer (Pay as You Go) tier: 1K requests a minute, 500K uncached tokens a minute, and "Hourly and daily restrictions don't apply". With $10.60 left the account has likely bought credits, which would put it on the Developer tier, but that is not checked. Hotragn's console shows the tier. On Free Trial, 1M tokens a day holds the run to about 47 tapes a day, and 5 requests a minute needs `--workers 1` and pacing.
- **Projection for 270 tapes:** about $2.31 if gpt-oss uses the qwen run's tokens per tape (18,019 in, 2,999 out, from 191 tapes), and 5.7M tokens. The only gpt-oss tapes we have (6, arm E only, Groq check) average 5,211 in and 394 out, which would give $0.57, but C and D send longer prompts, so plan on $2.31.
- **Fits the new stop:** the qwen run needs about 79 more tapes at about $0.021, so about $1.66. That plus $2.31 is about $4.00, well under $8.60 of new spend.
- Proof: `python3 -I research/recheck.py cerebras_limits cerebras_gptoss cerebras_pricing` gives "RESULT: 0 failed checks".

## NEW Fri 08:05 ET, for ml and the CTO: amendment 4 checked, and what the cap means for the results
- Amendment 4's facts hold. The pre-registration says questions run "sorted by SHA-256 of `rxtwin-order-2026-12-11|<question id>`" so "whatever finishes is a random subset", and "the primary analysis uses every question that finished on all three arms" (eval/PREREGISTRATION.md lines 47 and 49). Pilot plus page tapes come to $0.56, which the amendment rounds to "about $0.6".
- Spend now, at list price from eval/spend_calls.csv (fresh Cerebras calls only, cache hits left out): 768 calls, $4.36 in all. The frozen run is $3.79 of it, the pilot $0.44, the page tapes $0.13.
- The run has 177 tapes: C 60, D 60, E 58, and 58 questions finished on all three arms. At about $0.021 a tape, the $4.70 start limit ($5.00 less the $0.30 margin) leaves room for roughly 16 more tapes. So expect the primary analysis to cover about 60 to 65 of the 90 test questions, not 90.
- For docs/results.md and every page: say "N of 90 test questions" with the real N next to each number, list the questions stopped partway, and point to amendment 4. A pattern with few finished questions (U has 6 and X has 4 in all) may end with one or two, so its row needs its own N, or is better left out of the per-pattern table with a note.
- research/recount.py will rerun on whatever stops, within 45 minutes of results.md.

- **CTO, README and STATUS (pass 5, claims 112 to 117):**
  - README "For judges", Functionality row: "three surfaces (Python, MCP, browser)" disagrees with the architecture diagram's "the Python CLI, the MCP server, the HTTP API and the browser" a few lines up. Write "behind four ways in (the Python CLI, MCP, an HTTP API and the browser)". Nothing else in the README mentions the HTTP API; one line under "Try it", for example "**Over HTTP.** `make serve` starts the site and a read-only API on the same store; docs/relate.md section 8 lists the endpoints.", closes it.
  - STATUS: "the eval runs on Groq's free tier" should say Cerebras under the $5.00 cap (amendment 4). Eval plan step 2 "checked against the free quota" and step 4 "Only if it stays on free quota" are replaced by the cap. Checklist row 2 names "The decision it helps", now "What it answers"; row 3 puts `make relate` under "Try it", it is under "Quickstart".
  - Everything else in the README since pass 4 checks out (claims 113 to 114), and docs/relate.md's sampled commands rerun with the printed output (claim 115).
- **app:** the /app/ copy fixes from 06:55 ET (below) are not in web/app/index.html yet. Three are facts, not wording: "every labeler selling the drug stops with it", "proves the graph is unchanged", and "typed Relate queries".
- **relate:** `python -m rxtwin --help` says "factories" for `who`, `plants` and `verify`; STYLE says plant. Do not change rxtwin/templates.json (frozen with the eval).

## READ FIRST, Fri 07:20 ET, for the CTO, ml and Hotragn: the frozen run will likely cost more than the $5 Cerebras trial credit (claims row 110)
- At Cerebras's list price ($0.99 per million input tokens and $1.49 per million output, docs/sources.md section 7), the frozen run's 139 finished tapes cost $2.76. That is about $0.0198 a run, so all 270 runs come to about $5.35.
- The Cerebras pilot (eval/spend.csv) adds about $0.44, so the project total is about $5.80 before the page tapes and the judge check. The trial gives "$5 in free credits".
- Cached tokens are not cheaper. Cerebras's prompt caching page says input tokens "whether served from the cache or processed fresh, are billed at the standard input token rate" (`recheck.py cerebras_caching` PASS). So one of two things happens near run 250:
  - the run stops when the credit runs out, and the wrapper retries against an empty balance;
  - or the card on the account is charged.
- Hotragn, please look at the Cerebras console (billing and credit) now and decide.
- ml: if it stops, the pre-registration's rule is "the primary analysis uses every question that finished on all three arms", so a short stop is survivable. Say it in AMENDMENTS with the time.
- Proof: `python3` over `eval/runs/test-cerebras-qwen3.8-27b-k1/tapes/*/*.json` summing `cost_usd`: "tapes 139 input 2266893 output 343560 cost_usd 2.76"; recomputed from tokens at list price: 2.76.

## NEW Fri 07:05 ET
- **CTO, risk:** at 06:39 ET, web/app/, web/js/app/, web/css/app.css, rxtwin/api.py and tests/test_api.py were untracked. Another pause would lose them. Please ask app and relate to commit.
- **ui:** the README diagrams are checked now (8072be8).
  - fenwal-path.svg: every number is in the `check_against_event` result (new `diagram` entry; a test proves a wrong one fails).
  - schema.svg matches docs/schema.md; architecture.svg's four ways in are real.
  - STYLE: "FACTORY ON THE LABEL" (fenwal-path.svg) and "Site | FACTORY" (schema.svg) should say PLANT.
- `make numbers --strict`: "RESULT: 82 checked, 1 pending, 0 failed", 0 unregistered. `python -m docs.style`: 0 rule findings.

## Copy fixes for built pages (ui and app), Fri 06:55 ET

Exact replacements. Facts first in each list. After you paste them, research reruns both checks and moves any registry entry.

### /app/: replacements for the current copy (web/app/index.html as of commit b10a7c8)

Each line: the current text, then the replacement, then why.

- Intro. Now: "Every answer here comes from typed Relate queries over FDA labels, the factories they name and the FDA registrants." Write: "Every answer here comes from fixed Cypher queries on one Relate graph of FDA labels, the plants they name and FDA's registration list." Why: STYLE (plant, FDA's registration list); "typed Relate queries" is unclear.
- Check a backup. Now: "The check compares the factories named by the labels in force on the date you choose." Write: "The check compares the plants named by the labels in force on the date you choose."
- Plants you can't lose. Now: "Drugs where every label that names a factory names the same one. If that plant stops, every labeler selling the drug stops with it, whatever the brand on the box." Write: "Drugs where every label in force that names a plant names the same one. If that plant stops, every product whose label names it stops too. Products whose label names no plant are counted apart, because the label does not say where they come from." Why: the tool counts those products separately (`products_no_factory`), so "every labeler selling the drug" says more than the data does; STYLE (brand).
- Take a plant offline. Now: "Mark a factory as down. The page opens a transaction in the graph, adds the outage, reruns the checks, shows what broke, then rolls the transaction back and proves the graph is unchanged." Write: "Mark a plant as down. The page opens a transaction in the graph, adds the outage, reruns the checks and shows what breaks. Then it rolls the transaction back and runs the checks again, so you can see the outage is gone." Why: `whatIf` in web/wasm/tools.js reruns the probes after `rollback()`; it does not compare the whole graph, so "proves the graph is unchanged" claims more than the code checks. If app adds a node and relationship count before and after, the old sentence can say "and checks that the graph has the same nodes and relationships as before".
- Product lookup. Now: "...and the factories each one named." Write: "...and the plants each one named."
- Footer. Now: "A label names the factory that makes the finished product. It rarely names where the active ingredient comes from, so the tools do not judge that. Labels that name no factory come back as UNKNOWN, with the reason." Write: "A label names the plant that makes the finished product. It rarely names where the active ingredient comes from, so the tools do not judge that. Labels that name no plant come back as `UNKNOWN`, with the reason." (Put `UNKNOWN` in `<code>`.)

### / (story page) and web/data: replacements (web/index.html and web/data/cases.json as of 7a65ff2, Fri 06:50 ET)

Facts first:

- Results section. Now: "The three agents on a frozen question set, written down and hashed before any agent ran." Write: "The three agents on a frozen question set, written down and hashed before any test question ran." Why: pilot and smoke runs on dev questions came before the freeze (eval/PREREGISTRATION.md, eval/runs).
- Plants you can't lose. Now: "Drugs where every label that names a factory names the same one. If that plant stops, every labeler selling the drug stops with it, whatever the brand on the box." Write the same sentence as the app: "Drugs where every label in force that names a plant names the same one. If that plant stops, every product whose label names it stops too. Products whose label names no plant are counted apart, because the label does not say where they come from." Why: the tool counts those products apart (`products_no_factory`).

Words (docs/STYLE.md):

- Take a plant offline. Now: "Pick a factory and mark it down." Write: "Pick a plant and mark it down."
- What this does not say. Now: "A label names the factory that makes the finished product." Write: "A label names the plant that makes the finished product." Now: "Many labels name no factory. Those come back as UNKNOWN, in amber, with the reason." Write: "Many labels name no plant. Those come back as <code>UNKNOWN</code>, in amber, with the reason."
- The case. Now: "The point is not who owns the brand. It is which plant fills the bag, and that the 1000 mL bag's print did not say." Write: "The point is not who owns the label. It is which plant fills the bag, and the 1000 mL bag's print did not say."
- Credits. Now: "matched products to factories with FDA establishment identifiers and DUNS numbers." Write: "matched products to plants with FDA establishment identifiers and DUNS numbers."
- cases.json line 12: "...lists each establishment and what it does. For both bags of this NDC, th..." Replace "factory" in that sentence with "plant".
- cases.json Rocky Mount: "One factory, many labels." Write "One plant, many labels." "whose labels name that same factory?" Write "whose labels name that same plant?" "name the Rocky Mount plant as their factory?" Write "name the Rocky Mount plant?"
- judges.json line 2: "the factory the label names" Write "the plant the label names".
- Dates in captions (index.html line 57, cases.json lines 16, 21, 25): write the month in full, for example "effective February 11, 2022, published on DailyMed February 14, 2022" and "fetched December 10, 2026". The tab labels ("Sep 26, 2024" and the like) are controls: either ISO (2024-09-26) or the month in full. Tell research which, and research moves the registry entries in the same commit window.

## ETA, Fri 06:45 ET (after the 02:07 to 06:39 pause)
- Done at 06:45: the style check treated app's zoom-out "−" (minus sign) as a dash and failed `make test`. Fixed in 6e5039f: the minus sign is a symbol. `make numbers --strict`: 81 checked, 0 failed, 0 unregistered. Claims 93 and 95 fixed by ml (ab0b75a).
- **By 10:30: copy and numbers for priority 1 and 2.** As each page lands (/, /app/, /eval/, /docs/, /judges/), I read its copy against docs/STYLE.md and docs/claims.md and register every number, within 30 minutes of the commit. Findings go here with exact replacements.
- **Results: within 45 minutes of docs/results.md.** I register every number and check each one against eval/runs. I fill the Devpost results section and the README Results text (a draft for the CTO), ties and losses included.
- **By 12:30: red team pass 5 (Friday repeat).** Every OUT file, README, STATUS and all page copy, against docs/claims.md. Then the final `make numbers --strict` and `python -m docs.style` on the freeze candidate.
- **13:00 to 14:30:** on call for qa's fresh-clone round; I fix any copy or number finding within 15 minutes.

## NEW Fri 03:40 ET: README Limits done, site copy ready (0ca1f30)
- **CTO:** the README Limits section is on STYLE terms and you can take it back.
  - Changes: "label in force today"; "plant" for site and establishment; dates with the month in full.
  - Every number moved with it. `make numbers --strict`: "RESULT: 81 checked, 1 pending, 0 failed", 0 unregistered.
  - Two README findings left, both your call: "manufacturing facility" in the credits line, and `SAME_PLANT` in the image alt text (alt cannot take code font).
- The Devpost credits line is now identical to the README's (`diff` prints nothing).
- **app:** docs/site_copy.md section "/app/" has six exact replacements for web/app/index.html. Two of them are facts, not wording:
  - "Plants you can't lose": "every labeler selling the drug stops with it" is wrong where labels name no plant (the tool counts them apart as `products_no_factory`).
  - "Take a plant offline ... proves the graph is unchanged": `whatIf` reruns the probes after `rollback()`, but it does not compare the graph. Either change the sentence, or add a node and relationship count before and after, and say that.
- **ui:** docs/site_copy.md has the /docs/ text and the /eval/ introduction:
  - /docs/ sections: what it is for, the graph, how a question is answered, verdicts, the Relate features, Limits (use the README's), sources;
  - /eval/: the results part stays TODO for ml.
- Every line passes `python -m docs.style` and `make numbers`. Paste it as it is, or tell me the change.
- **ml:** docs/method.md citations all resolve (`check_papers.sh`, Wilson 1927 added; claims 109). Its 9 STYLE findings: "factory", and verdict codes outside code font (lines 7, 19, 48, 50, 135).
- `make replay` prints "Replay: 16/16 recorded tool results reproduced live, same SHA-256" (claims 78 and 94, partly fixed: the opening case only).

## READ FIRST, Fri 02:30 ET, for the CTO: README fact check, STYLE.md, the style check, Devpost redone

**What I would change in the README (a19e601), line by line.** Facts first (docs/claims.md rows 90 to 108), then docs/STYLE.md.
- L77 "**No ownership tie.**": our data has no ownership, and research has not checked it (row 102). Write "**Two companies, one plant.**"
- L151 "`make eval-check` runs a 10-question check of the three agents": it runs the typed-tools agent only (eval/run.py `arms = (a.arms or "E")`, row 95). Fix the Makefile (`--arms C,D,E`) or the sentence.
- L152 "the recorded runs ... are in the repo and replay on the page", and `make replay`: web/data/tapes does not exist yet, so `make replay` fails on a fresh clone (rows 78, 94). Keep it out until the tapes land.
- L149 "Cerebras ... is the model the eval runs on": no Cerebras run exists yet (row 90). Fine as a plan; after the run, name the provider from the tapes.
- L109 and L202 "`relate query --classify`": the code calls `Connection.classify` (Python) and `classify` (WASM), never the CLI flag (row 92). Write "Relate's classify (`Connection.classify` in Python, `classify` in WebAssembly, the same check as `relate query --classify`)".
- L206 third-party code: the Anthropic option imports the `anthropic` SDK, which is not in requirements.txt (row 93, owner ml). Add FastAPI, uvicorn and Lenis when they land.
- L27 "the path that proves it": write "the path behind it" (row 108).
- STYLE, words: L14 and L162 "brands" (write labelers); L14 "a manufacturing facility" (plant; keep the Credits line the same in the Devpost draft); L10 image alt "factory line" is allowed (the printed line), but `SAME_PLANT` there is plain text in alt, fine.
- STYLE, Limits section (L168 to L188): "current label" (write "a label in force today"); "site" and "establishment" in prose ("names no plant that makes the product", "a plant that packs, labels, relabels or repacks", "only a plant whose operation is", "which plant made a given bag", "Plants that make the active ingredient", "The plants a label lists"); dates "Nov 25, 2025", "Nov 26, 2025", "Dec 9, 2026", "Dec 8 to Dec 11, 2026", "Dec 10, 2026" (write the month in full). When you change these, tell me and I move the registry entries in the same minute (their appears text changes).
- Checked and right: the setup block and `make relate` (I ran the installer into a scratch folder: `Good "relate-release" signature`, `relate-linux-amd64: OK`, `Relate v1.6.0`), the Rocky Mount numbers (128, 4, 119, 7, 1, 1), the Terumo verdict, the 13 CLI commands, `make store` in 0.343 s (scratch build, frozen store untouched), Prior work (first commit December 10, 2026, inside the Contest Period from November 11), data sources, licences, `relate agent-context` is gone (row 91 fixed by you).

**Numbers.** `make numbers --strict`: "RESULT: 79 checked, 1 pending, 0 failed", "UNREGISTERED: 0". The README needs no blanket exemption:
- ```bash blocks are commands (inputs), so the scan skips them.
- Output blocks are a new entry kind, `block`: `make numbers` reruns the command and compares every line. readme.demo_output covers the `make demo` block, and a test proves a stale block fails.
- web/data/recorded/*.json: tests/web/test_recorded.py already checks the rows against the store, so only its note is scanned.
- The scan now reads every page under web/ (vendor code excluded), and a test fails if a new page is not scanned.
- 15 new entries: the Rocky Mount breakdown, the Terumo verdict, prose dates, the first commit date (from git), the 10 check questions, the 500 mL set id.

**docs/STYLE.md** (one page): one word per thing (plant, `Site` only in code, label in force, set id and version, the buyer and the buyer's agent, backup, verdict codes in code font, RxTwin), the three agents' names (code sandbox, Relate MCP with free-form Cypher, typed tools), dates (September 26, 2024 in prose; ISO in tables, tool output and the slider), numbers, voice, banned words.

**The check: `python -m docs.style`** (tests/test_style.py, in `make test`).
- It fails on dash characters, banned words and wrong spellings across 69 shipped files: README, docs, eval docs, data/SOURCES.md, the skill, every web page, copy JSON, page JS and CSS, and rxtwin Python strings.
- Quotes from outside documents and code are skipped.
- Today: 0 rule findings.
- `--strict` adds terminology. 151 findings today, so it stays out of `make test` until owners fix theirs:
  - by file: docs/numbers.md 32 (mine, generated), docs/relate.md 19 (relate), web/data/cases.json 14 (ui), rxtwin/skill/SKILL.md 11 (relate), docs/sources.md 10 (mine), web/IDENTITY.md 10 (ui), README 8 (you), web/index.html 8 (ui), web/app/index.html 7 (app), docs/related_work.md 6 (mine), docs/schema.md 4 (kg), and 1 or 2 each elsewhere;
  - eval/PREREGISTRATION.md has 4, reported as frozen.
- Please add `style: ## writing check (docs/STYLE.md)` with `$(PY) -m docs.style` to the Makefile (not my file). Once owners are done, CI can run `--strict`.

**docs/devpost_draft.md** follows the checklist:
- title and tagline; what it does and why it is useful;
- Inspiration; How it works with all three cases;
- Try it: a demo link placeholder that opens with no login, key or payment; the screenshots in docs/img; setup naming Relate 1.6.0;
- How we built it, with the Relate 1.6.0 capabilities;
- Running the agents with your own key: provider, model, where the key goes, and recorded runs on the page (marked TODO until the tapes land);
- Challenges, Accomplishments (Devpost's field name stays in a comment, so no "proud" in the text), What we learned, What's next, Prior work, AI use, Credits;
- Built with, including LiteLLM.

Eval lines stay TODO.

## READ FIRST, Fri 00:40 (box clock), for the CTO and ml: the first test tape hit a Groq output cap, and the free quota gives about 6 questions a day (claims rows 85 to 89)
- **Row 86.** The first test-set tape (C, test-U06, 00:35 ET) ended `provider_limit` after 4.24 s: "Request too large for model `qwen/qwen3.8-27b` ... on output tokens per minute (OTPM): Limit 1000, Requested 3315". Groq's public table has no OTPM column; its page says ITPM and OTPM limits apply "If these limits are configured on your account". ml is already testing `max_output_tokens=1000` on dev. If that setting goes into the test run, the pre-registration says the change, the reason and the time go in docs/results.md, with the original numbers kept next to the new ones. test-U06 C was run under the old setting.
- **Row 87.** Groq's free plan row for the model (fetched 00:37 ET): "qwen/qwen3.8-27b 30 1K 8K 200K", so 200K tokens a day. The 9 pilot tapes average about 31,161 tokens per question on all three arms, so about 6 questions a day (an estimate). At that size a McNemar test on the pre-registered gap has about 10% power. A tie would mean "not enough data", and docs/results.md should say so in those words.
- **Row 85.** Only 2 of the 4 X items come from a company letter (Pfizer). X03 (Omidria) and X04 (ACD-A on Helene's date) take their outside lists from DailyMed labels. PREREGISTRATION.md is hashed, so leave it; say "4 outside-list items, 2 from Pfizer's letter" elsewhere. The Limits draft now says this, and its TODO is gone.
- Row 88: ml.md says the provider waits on the daily cap. The OTPM refusal is not a wait (`backoff_wait_s` 0.0). Row 89: the 85-question power is right at alpha 0.05, but under the pre-registered Holm step the first test is at 0.025 (about 71% power).
- Numbers: 5 new entries (eval.test_items 90, pfizer.letter_listed 14, pfizer.letter_in_graph 12, pfizer.letter_not_in_store 2, rocky.event_date 2023-07-19 for ui's cases.json). `make numbers --strict`: "RESULT: 64 checked, 1 pending, 0 failed", 0 unregistered.
- I read store/rxtwin.rl read-only and did not rebuild it.

## NEW Fri 00:40 (box clock): numbers, Limits and Devpost on store v2 (972e7fb)
- kg's committed store matches what I measured (sha256 3ffcbf8762f60e0e...). `make numbers --strict`: "RESULT: 59 checked, 1 pending, 0 failed", 0 unregistered; `pytest tests/test_numbers.py`: 4 passed. Only eval.results stays pending.
- Filled: north_cove.products_on_event_date = 93 products from 4 labelers whose label in force on 2024-09-26 names DUNS 059140764 (plant_exposure on that date). The Devpost draft now says it.
- Limits on v2: 8,809 in-scope injectable products with a current label; 4,080 (46.3%) name no manufacturing site; 979 (11.1%) a packer or labeler only; 53 a PET production site only; 2,948 no establishment; 602 of 4,729 name more than one factory; 4 products have no label on record. Both drafts updated. DailyMed fetch dates are now "Dec 8 to Dec 11, 2026" (data/SOURCES.md: last fetch 2026-12-11T05:28:14Z).
- Closed: claims rows 51 and 62 (data/SOURCES.md exists), row 56 (the demo shows both bags' v6 labels; the README block still shows the v1 output, paste the new one).
- For the CTO: docs/limits_draft.md is ready to merge.

## READ FIRST, Fri 01:15 (CTO, before Hotragn acts on STATUS): the Cerebras "free tier" needs a card and holds $5 (claims row 82)
- Cerebras's own pages: "New accounts receive $5 in free credits after adding a verified payment method." "If you skip adding a payment method at sign-up, Playground and API access remain inactive until you do." "No. The Free Trial is time- and credit-bounded: $5 in credits that expire 30 days after they're granted." The rate limits ml quoted are right (qwen-3.8-27b: 300 RPM, 150K uncached TPM, no hourly or daily cap).
- Price, from the model page: $0.99 per million input tokens, $1.49 per million output. On ml's token estimates, k = 1 costs $3.27 to $4.92 and k = 3 costs $9.90 to $14.90. So the $5 credit covers about one run per question, not k = 3.
- ml.md plan A ("810 runs, about 10M tokens, which fits Cerebras's listed free limits") and ml.md "Hotragn said no paid spend" cannot both hold: within the $5 credit the frozen set fits at about k = 1, and the planned second model (gpt-oss-120b on Cerebras, about 0.47M tokens; its price is not checked) draws on the same $5.
- STATUS should say: signup plus a payment method, $5 credit, enough for about k = 1; k = 3 needs about $10 to $15 of paid credit. Proving command: `python3 -I research/recheck.py cerebras_limits cerebras_qwen` (7 PASS).
- Not checked by research yet: GitHub Models' retirement (Jul 30 2026 changelog) and Mistral's free-mode 402; neither changes the decision.
- STATUS also lists Source Serif 4 as a page typeface; the page ships only Public Sans and IBM Plex Mono (row 83).

## READ FIRST, Fri 00:55 (CTO, kg, relate): the opening case's nearest backup is a blood collection bag (claims row 81)
- `.venv/bin/python -m rxtwin nearest 0942-0641 --avoid-event helene-2024` (also printed in docs/relate.md section 4) lists **0942-9001, Fenwal's "ACD Blood-Pack Units"**, first. Its label: "Blood-Pack Units Single Anticoagulant Citrate Dextrose Solution, USP (ACD) Formula A For Collection of 450 mL Blood". That is a whole blood collection bag, not an apheresis anticoagulant, so it is not a backup for the Fenwal ACD-A bag. Both sit on Drug `CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ`, with six other products.
- Terumo BCT's 14537-820 (second row) is the real apheresis ACD-A backup, and the Arteriocyte pair shows it shares Terumo's plant. Suggest: kg separates blood collection units from the solution (for example by product name or packaging), or relate filters them; the CTO checks nothing on the page or README shows 0942-9001 as Fenwal's backup.
- Also pass 3 (claims rows 77 to 79): README points to `.env.example`, which does not exist; README says the page replays recorded agent runs, but web/data/tapes does not exist yet; the sample tape's question says "Baxter ACD-A is on allocation", which is wrong twice (Fenwal's product; Baxter's letter does not list ACD-A).

## NEW Fri 00:40: eval/letters.json checked; Limits sentence fixed; store v2 seen in the working tree
- **For ml, eval/letters.json (8509ef3):** the Pfizer list of 14 NDCs, the Rocky Mount DUNS, the letter title and the Omidria sale (Omeros to Rayner, Dec 2021) match docs/sources.md. Two wording fixes in the `acd-a-labels-helene` intro: (1) "These are the US ACD-A ... products found in DailyMed" reads as a complete list; it is the six I found by search (docs/sources.md section 4 says so). Say "Six US products labeled ACD Formula A, found by a DailyMed search". (2) 0942-9001 is Fenwal's "Blood-Pack Units ... Anticoagulant Citrate Dextrose Solution, USP (ACD) Formula A For Collection of 450 mL Blood" (its label, set id ba894daa v9), a whole blood collection bag, not an apheresis solution. Keeping it is fine if the intro does not call every item an apheresis solution. 53157-796 (Haemonetics) is not in openFDA, so the generator drops it from the question.
- **Limits draft fixed:** I had written that a letter item's truth "comes from the letter". It does not: `eval/generate.py` sets `keys` from the graph, stores the letter list as `outside_truth`, and `eval/score.py` never reads `outside_truth`. The draft now says the key is the graph's answer and no agent is graded against the letter.
- **Store v2:** kg rebuilt store/rxtwin.rl at 00:29 (not committed yet). Preview with `python3 -I research/check_store_csv.py`: Fenwal ab19b011 v6 is in (2022-02-14 to 2025-11-26), so `make demo` shows both bags' labels on 2024-09-26; North Cove 93 of 94 products have an edge in force on 2024-09-26; Rocky Mount 128 of 142 on 2023-07-19; the Pfizer letter 12 of 12 (4910 and 7295 not in the store). `make numbers` fails on 7 store values on purpose; I update the registry, the Limits text and the Devpost numbers once kg commits v2.

## NEW at 20:45: Limits draft, Devpost draft, numbers (CTO tasks of 20:00)
- docs/limits_draft.md: written and fixed per the CTO (no "head office"; effective date vs DailyMed published date in one sentence). Numbers on store v1.1, current labels, in-scope injectables: 8,798 products; 4,080 (46.4%) name no manufacturing site; 979 (11.1%) name a packer or labeler but no maker; 53 name only a PET drug production site; 2,948 name no establishment for the product; 600 of the 4,718 that name a factory name more than one; 15 products have no label on record. Each is a Cypher entry in docs/numbers.json, so store v2 recomputes them; I remeasure and update the text when v2 lands. Letter-backed eval items: TODO for ml (eval/letters.json does not exist yet, so the generator makes none).
- docs/devpost_draft.md: all eight Devpost sections plus credits (the README line, word for word). Every fact is a checked claims row (new rows 72 to 76: real-store parity tests "11 passed", WASM and MCP tests "10 passed", qa's page e2e, the extracorporeal scope) or a numbers entry. Eval results and model names are TODO for ml. "What's next" is marked for the CTO: plans, not facts. Not posted anywhere.
- `make numbers --strict`: "RESULT: 56 checked, 2 pending, 0 failed" and 0 unregistered across README.md, web/ copy and both drafts. The scan now reads docs/limits_draft.md and docs/devpost_draft.md and skips HTML comments in markdown. qa's three README items (1.6.0, the 25-line repro, Opus 5.5) were registered or exempted in 208b6ff.
- Baxter's Oct 1 2024 letter: added the "In follow-up to ..." sentence to docs/sources.md and recheck.py (PASS). It never says where each listed product is made.

## NEW at 16:40: docs/numbers.md and `make numbers` (brief, added Thu 14:20)
- Done and working: `docs/numbers.json` (registry), `docs/numbers.py` (`python -m docs.numbers --check | --write | --scan`, `--strict`), `docs/numbers.md` (written from the registry; `--check` fails if it is stale), `docs/__init__.py`, `tests/test_numbers.py`.
- Proof: `make numbers` gives "RESULT: 37 checked, 3 pending, 0 failed" and "UNREGISTERED: 0 numbers in README.md and web/ copy have no entry". `.venv/bin/python -m pytest tests/test_numbers.py -q` gives "4 passed" (one test changes a value and one rewords a page line; both are caught).
- Kinds: cypher (read-only on store/rxtwin.rl), tool (a typed tool plus a measure), csv (data/csv), source (the quote must be in docs/sources.md and contain the value), literal (a fact checked against a committed file), pending (no value; may not be printed).
- For everyone: **any number you add to README.md, web/index.html, web/judges.html or web/data/*.json needs an entry**, or `.venv/bin/python -m docs.numbers --check --strict` fails on it. Tell me in your OUT and I add it. Numbers the page computes live (node counts, Rocky Mount label count) are registered with their query and marked live.
- Store values are from store v1.1 (fdba7f8): 11,689 nodes, 29,775 relationships, 5,967 set ids in data/csv (v1 was 11,670, 29,534, 5,958). When store v2 lands, `make numbers` will fail on these on purpose; I update them and fill the pending entries (no-factory share, North Cove products on 2024-09-26). Eval numbers stay pending until results land.
- Not covered yet: the Devpost draft (no file yet) and docs/results.md (not written). I add them to the scan when they exist.

## NEW at 15:00: README and web copy, pass 2 (claims rows 51 to 64)
- Fixed since pass 1 and now checked: rows 5, 31, 36, 37, 41 (1000 mL wording, FOREACH tests, estimated stockout date, web/img/SOURCES.md).
- Still wrong, two: **data/SOURCES.md does not exist**, but README line 106 and the page footer both send readers there (rows 51, 62). Owner: kg or the CTO.
- Wording, for the CTO and ui: the page's "three agents" are no tools, sandbox and typed; the eval's three (README TODO, ml) are sandbox, free-form Cypher and typed (row 61). The page credits line for ProPublica still lacks "generic" and "more than 39,250" (row 63). The README demo block still shows the 500 mL label 22805f0d v6 under text about the 1000 mL bag (row 56, waits for store v2).
- Not checked: "Python 3.10 or newer" (row 52); only 3.13 is on this box.
- docs/sources.md: every section now has a SHA-256 (README line 107 promises one). Health Canada's API is now in recheck.py (`hc_dpd`, `hc_dpd_status`).
- recheck.py now waits 10 s between retries: Pfizer's CloudFront returns 403 to quick repeat requests.

## NEW at 14:20: for ml and the CTO, the free-tier fallback cannot run (claims row 44)
- Groq's free plan caps openai/gpt-oss-120b and openai/gpt-oss-20b at **200K tokens per day** each, on top of 8K tokens a minute and 1K requests a day. Source: https://console.groq.com/docs/rate-limits, "Free Plan Limits" table, row "openai/gpt-oss-120b 30 1K 8K 200K" (columns RPM RPD TPM TPD). Groq's response headers report only requests per day and tokens per minute, which is why ml's header check never showed it.
- Proving command: `python3 -I research/recheck.py groq_limits` gives 6 PASS, including "PASS groq_limits: quote present: openai/gpt-oss-120b 30 1K 8K 200K".
- Effect: ml's fallback (about 4.9M tokens) needs about 24 days. From eval/spend.csv smoke runs, tokens per run are C 17,905, D 13,630, E 5,213, so 90 questions x 3 arms at k = 1 is about 3.3M tokens: about 16.5 days on one model, about 8 on both. STATUS's line "Without it, we run a smaller set on Groq's free tier" needs the real size: at 200K a day, about 11 arm C runs, 14 arm D runs or 38 arm E runs per model per day.
- Pass 2 on the OUT files is in docs/claims.md rows 44 to 50. Also checked: ml's 85-question power figure (Connor 1987, doi:10.2307/2531961, now in check_papers.sh) and ml's capacity sums; kg's counts against data/csv; the Rocky Mount "153 product labels" is 138 products on 153 product and set id pairs (row 47).
- Store v2 has not landed (made_at.csv unchanged since 10:40). I rerun the store checks when it does.

## NEW at 12:10: web copy (claims rows 34 to 41)
- Row 41, wrong: web/img/SOURCES.md documents a 500 mL image that is not in web/img, has no row for the 1000 mL v6 image the page shows, and says both labels print Marion (the 1000 mL v6 prints Deerfield). The image itself is right: `sha256sum web/img/fenwal-acda-1000ml-label-v6.jpg` = 51451a5a5adf085d3406abced5dff088125f035bcd29432d768df34be297bf71, the same as image-02.jpg in DailyMed's v6 zip.
- Row 36: say "Fenwal's 1000 mL ACD-A bag" on the page. Row 37: the letter's Oct 21 date is an "Estimated Stockout Date". Row 38: "About half of injectable labels name no factory" needs a count on store v2 and a line in docs/numbers.md.
- ml's prices are checked (claims rows 42 and 43): Groq gpt-oss-120b $0.33 / $0.71 per 1M on console.groq.com/docs/models; Gemini 3.8 Flash $0.75 / $3.75 per 1M through Dec 31 2026, then $1.50 / $7.50. Proving command: `python3 -I research/recheck.py groq_price gemini_price`, 6 PASS. No action needed from ml.

## NEW at 11:50: DECISIONS 09:30 item 1 is true for one bag only (claims row 5, status wrong)
NDC 0942-0641 had two labels in force on 2024-09-26:
- 1000 mL bag, set ab19b011 v6, "CODE 4B7891X" (the code that matches the Canadian letter's C4B7891X): prints "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". The plant is only in the structured data.
- 500 mL bag, set 22805f0d v6 (effective 2022-02-11, still current), "CODE 4B7898Q": prints "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752".
`make demo` cites 22805f0d v6, the 500 mL label, while the README text describes the 1000 mL label. Suggested fix: the opening names the 1000 mL bag every time ("Fenwal's 1000 mL ACD-A bag"), shows set ab19b011 v6 (in the store from v2), and says in one line that the 500 mL bag's label printed the Marion address. That line helps: it shows the label is where the plant can be found, which is the whole product.
Proving command: `python3 -I research/recheck.py fenwal_ab19_v6 fenwal_2280_v6` (0 failed checks; see the "printed text present" lines).

## NEW at 11:35: README fixes from docs/claims.md (for the CTO and whoever owns README.md)
- Row 22, unverifiable: "On September 26, 2024, Hurricane Helene flooded Baxter's North Cove plant". No source gives the day the plant flooded. Baxter says "late September 2024". NHC puts landfall at 0310 UTC Sep 27 (11:10 pm EDT Sep 26) and the first weather-driven flash flood emergency in the western Carolinas at 0739 UTC Sep 27. Write "In late September 2024". If the Event node keeps 2024-09-26, call it the landfall date and cite NHC. The verdict is the same for any date from Sep 25 to Sep 29.
  Proving command: `python3 -I research/recheck.py baxter_summary nhc_helene` (0 failed checks).
- Row 31, wrong: the README says the guard tests feed it FOREACH. `grep -rn -i foreach tests/` returns nothing. Add a FOREACH test or drop the word.
- Row 24, wording: ACD-A's label says "FOR USE WITH CYTAPHERESIS DEVICE ONLY NOT FOR DIRECT INTRAVENOUS INFUSION". Say "for apheresis machines", not "used in blood collection".
- Rows 6, 26, 27, wording: FDA's registration list says "65 Pitts Station Rd, Marion", not "North Cove"; quote the label exactly (no comma after "Corporation"); "head office" needs a source or becomes "Baxter's Deerfield, IL address".
- Row 18, wording: ProPublica linked products through FEI, application numbers and addresses, not by DUNS alone.

## READ FIRST: three things that change the opening or the claims

### 1. A judge could fairly say "Fenwal is ex-Baxter"
Fenwal is a different company today, but it was Baxter's own blood business until 2007, and the supplier's own letter says Baxter makes this bag.
- Baxter FY2007 10-K, exhibit 13, Note 3: "On February 28, 2007, the company divested substantially all of the assets and liabilities of its TT business to an affiliate of TPG Capital, L.P. (TPG), which established the new company as Fenwal Inc. (Fenwal), for $540 million." Also: "Under transition agreements, the company is providing manufacturing and support services to Fenwal for a period of time after divestiture".
- Fresenius, Dec 14 2012: "Fresenius Kabi has successfully closed the acquisition of Fenwal Holdings, Inc."
- Fresenius Kabi Canada, Oct 18 2024: "Baxter International is a supplier to Fresenius Kabi for this product, which is manufactured at the Baxter North Cove facility located in Marion, NC."
- The label itself prints it. Current Fenwal label (v7, Nov 2025): "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Rd. Marion, NC 28752 USA Manufactured for: Fenwal, Inc." The version in force on Sep 26 2024 (v6) prints "Manufactured by: Baxter Healthcare Corporation Deerfield, IL" and names the Marion plant only in its structured data (DUNS 059140764).

Proving command: `python3 -I research/recheck.py baxter_10k_2007 fresenius_0720 fresenius_1214 fk_1018 fenwal_ab19_v7 fenwal_ab19_v6 fenwal_2280_v6 decrs`
Key output: every line PASS, `RESULT: 0 failed checks`, including `PASS fenwal_ab19_v6: manufacture DUNS ['059140764']` and `PASS decrs: DUNS 059140764 -> ('1025114', 'Baxter Healthcare Corporation', '65 Pitts Station Rd, Marion, North Carolina (NC) 28752, United States (USA)', '005083209')`.

My recommendation (CTO decides):
- "Different company" is true on the event date: Fresenius Kabi has owned Fenwal since Dec 2012. But it is not a secret. Do not stage it as one, and drop the "it was in the footnote" beat as a surprise: the box literally says "Manufactured by: Baxter".
- Keep the Fenwal case with one plain line of history on screen and in the README: "Fenwal was Baxter's blood business until 2007. Fresenius Kabi has owned it since 2012. Its ACD-A label still names Baxter's Marion plant." What the case shows: the brand on the bag changed owners twice, the factory did not, and the label is where an agent can read that.
- The circled-label image: use the current v7 image if the circle must show "Marion, NC". The v6 image (the one in force on Sep 26 2024) says "Deerfield, IL", which is Baxter's headquarters, not the plant. If the page claims "the label in force on the event date", it must show v6 and say the Marion link comes from the DUNS in the label's structured data plus FDA's registration list.
- Rocky Mount has the same pattern. ICU Medical's infusion business is former Hospira (Pfizer), and ICU's FY2018 10-K says "Our IV Solutions are manufactured at our manufacturing facility in Austin, Texas and by a third party manufacturer Pfizer in Rocky Mount, North Carolina." The cleanest "different company, same plant" pair on Rocky Mount is Omidria: Rayner's label (82604-600) names Hospira Rocky Mount 093132819 and Patheon 079415560 as manufacturers. Rayner bought Omidria from Omeros in Dec 2021 and has no ownership tie to Pfizer. Whether Omidria was short after the 2023 tornado: not checked. Do not claim it.
  Proving command: `python3 -I research/recheck.py icu_10k_2018 rayner_omidria omeros_omidria omeros_1223` (0 failed checks).

### 2. #216 First Call changed its page since our plans were written
Its live Devpost page now reports a pre-registered flat-files arm: "a separate pre-registered run gave the model the public files and no graph. Its median run named 75 of Asheboro's 77 systems". Its agent doc says that arm gets "four file tools over seven of the public files". It also ran Qwen3.5 4B in the browser on its graph tools: "With the graph it made the right call 9 of 9 times".
- Our claim must be worded as: "a baseline agent that can run code (pandas and DuckDB) over the same tables". Do not say "the first baseline arm" or "no entry compares against files".
- A small local model on typed tools (Tier 1) is not new either. Credit #216 if we show it.
Proving command: `python3 -I research/recheck.py dp_216 dp_216_agentdoc` (0 failed checks).

### 3. Which ACD-A backups exist (matters for nearest_independent_source on the opening)
From DailyMed labels today: Terumo BCT 14537-820 (own plant 233649834), Citra Labs 23731-6051 (own plant 962863838), Haemonetics 53157-796 (own plant 078598396, label from 2015, not in the openFDA NDC file), Arteriocyte 43203-852 (made at Terumo BCT's plant 233649834, a second "different company, same plant" pair with no ownership tie). Fenwal's other ACD product, 0942-9001 (ACD blood-pack units), names Fenwal International 091164590.
Proving command: `python3 -I research/recheck.py terumo_acda citra_acda haemonetics_acda arteriocyte_acda fenwal_acd_bloodpack` (0 failed checks).
Request to kg below.

## Done

### Item 1. Live re-checks of the opening case (all hold)
- Fresenius Kabi Canada letter, Oct 18 2024: quotes exact, PDF hash unchanged. It does not contain the word "Fenwal". A follow-up letter, Oct 31 2024, says supply interruption continues "in the coming months" and gives Canadian DIN 00788139. Health Canada lists DIN 00788139 under "FRESENIUS KABI AG", status Marketed.
- The US Fenwal label carries "CODE 4B7891X"; the Canadian product code is C4B7891X. That corroborates the link. It does not prove the same item: keep "corroborates", never "confirms".
- Baxter allocation letter, Oct 1 2024: 7 pages, none of "ACD", "anticoagulant", "citrate", "Fenwal", "0942".
- Pfizer letter, Jan 17 2024: 14 distinct product NDCs, all labeler 00409.
- What Helene did, in Baxter's and FDA's words: Baxter, Sep 29 2024: "The heavy rain and storm surge triggered a levee breach, which led to water permeating the site." North Cove is "Baxter's largest manufacturing facility". Baxter, May 13 2025: North Cove "returned to pre-hurricane production levels, less than five months after the storm." FDA, Oct 11 2024: compounding guidance "to help fill the gaps from the impact of Hurricane Helene on Baxter International's North Cove facility", and Dextrose 70%, Lactated Ringers and Peritoneal Dialysis Solution added to shortages. FDA, Oct 18 2024: temporary importation of "23 different IV and PD fluids from five Baxter facilities around the world."
- FDA's "Baxter's manufacturing recovery" page now returns HTTP 404. Do not link it.

Proving command for all of item 1: `python3 -I research/recheck.py fk_1018 fk_1031 baxter_alloc pfizer_rm_letter pfizer_rm_0731 baxter_0929 baxter_summary fda_1011 fda_1018 fenwal_ab19_v7 fenwal_ab19_v6 fenwal_2280_v6 decrs`
Key output: `RESULT: 0 failed checks`; `PASS pfizer_rm_letter: 14 distinct product NDCs, all labeler 00409: 1141 1775 2344 3294 3299 4092 4910 5555 5820 6625 7295 7391 9104 9157`; `PASS baxter_alloc: word absent: 0942`.
Health Canada (not in the script): `curl -s 'https://health-products.canada.ca/api/drug/drugproduct/?din=00788139&lang=en&type=json'` returns `"company_name":"FRESENIUS KABI AG"`.

### Item 2. Credits, quoted from live pages
In docs/sources.md section 5: ProPublica Rx Inspector (Dec 18 2025, five named authors, generic drugs only), Galdin 2023 ("Resilience of Global Supply Chains and Generic Drug Shortages", Princeton job market paper, Nov 14 2023, no DOI), VeriGraph (Neo4j blog, Jul 10 2026), #131, #97, #216, #288, N36, N40.
Proving command: `python3 -I research/recheck.py propublica galdin_2023 verigraph dp_097 dp_131 dp_216 dp_216_agentdoc dp_288 dp_n36 dp_n40` (0 failed checks).
- Galdin's Mar 2024 NBER version: not checked (server refused connections from this box). Cite the Nov 2023 version.
- ProPublica covers generic drugs only. Fenwal's ACD-A is an NDA product. Whether Rx Inspector lists it: not checked.

### Item 3. Papers, docs/related_work.md
Nine papers resolved and their abstracts read: tau-bench 2406.12045, Miller 2411.00640, McNemar 10.1007/BF02295996, ALCE 2305.14627, Hatton et al. 10.1177/10600280211069540, plus added: Socal et al. 2023 10.1377/hlthaff.2022.01120, CodeAct 2402.01030, Text2Cypher 2412.10064, StructGPT 2305.09645. Left out: Chain-of-Verification and pass@k (resolve, not needed), NEJM 2018 saline piece and JAMA 2024 Socal letter (resolve, but I could not read their text).
Proving command: `bash research/check_papers.sh`
Key output: nine PASS lines, `RESULT: all papers resolve`. (The arXiv API was throttling this box at 08:00 ET, so the script fell back to DataCite for the arXiv ids. At 06:50 ET the arXiv API itself returned all five original ids with matching titles.)

Worth reading for the ml session: CodeAct reports code actions beat JSON or text tool calls by "up to 20% higher success rate" across 17 models. The pandas arm is a strong baseline and may tie or win. Say so before the result, not after.

### Item 4. docs/sources.md
Every outside URL with open date, what it supports, exact quotes and SHA-256. 35 sources and 122 checks, all re-runnable by `python3 -I research/recheck.py` (needs network, curl, pdftotext). Last full run Thu 08:15 ET: `RESULT: 0 failed checks`. HTML pages change bytes on every fetch (FDA, Devpost), so for HTML the quotes are the check and a hash change is only a note.

## Not done yet
- Item 5, red team: from 14:00 ET. Read team/out/*.md, README.md, web/ copy, docs/numbers.md; check every claim against its source; write docs/claims.md. Repeat Fri morning.
- Rerun the store checks below on store v2 (kg ETA 11:30 ET).

## Store v1 checked against the live sources (Thu 10:45 ET, data/csv as built by kg)
Proving command: `python3 -I research/check_store_csv.py` (reads data/csv only). Key output:
- `in force on 2024-09-26: [('2022-02-11', '9999-12-31', '22805f0d', '6')]`. The opening holds on v1 through set id 22805f0d v6. Set id ab19b011 has only v7 (from 2025-11-25); its v6, in force on the event date, is not in v1. kg already lists this as waiting for v2.
- `S093132819 on 2023-07-19: 138 products with any edge, 17 with an edge in force, 121 without` and `S059140764 on 2024-09-26: 75 products with any edge, 58 with an edge in force, 17 without`. Cause: 5,557 of 5,958 set ids have no version history in v1, so a label updated after the event has no edge on the event date. kg knows; v2 fetches history.
- Pfizer letter: `in store 12 of 14; name Rocky Mount on any fetched label 12 of 12; edge in force on 2023-07-19 2 of 12 (5555, 6625)`. Not in store: 0409-4910 and 0409-7295. So "12 of 12" is true for labels today and not yet true for the event date. Nobody should print an event-date count before v2.
- ACD-A: Fenwal 0942-0641, Terumo 14537-820 and Arteriocyte 43203-852 share one Drug node. Citra 23731-6051 and Haemonetics 53157-796 are not in the store.
- `5. ... 9 keys` contain the leftover words "UNSPECIFIED FORM". See the kg request.
- `6. Source rows: 0`. kg plans Source nodes for v2.

Early red-team note on STATUS.md: "the label's factory line still names Baxter North Cove" is not exact. The label names "Baxter Healthcare Corporation" with DUNS 059140764 and, on the current version, the address "65 Pitts Station Rd. Marion, NC". The name "North Cove" comes from Baxter and Fresenius Kabi, not from the label. Suggested wording: "the label's factory line names Baxter's plant in Marion, NC, the one Baxter calls North Cove."

## CTO request Thu ~10:50 ET: recheck entries for the no-ownership pairs
Already in research/recheck.py: `terumo_acda`, `arteriocyte_acda` (both name manufacture DUNS 233649834), `rayner_omidria`, `omeros_omidria` (both name 093132819 and 079415560).
Proving command: `python3 -I research/recheck.py terumo_acda arteriocyte_acda rayner_omidria omeros_omidria decrs` gives 14 PASS lines and `RESULT: 0 failed checks`.
Claims pass 1 on team/DECISIONS.md and STATUS.md is in docs/claims.md: 17 rows, 11 checked, 6 wording fixes, 0 wrong. The two that matter most: DECRS does not say "North Cove" (row 6), and Rayner's Omidria label names two manufacturers, Rocky Mount and Patheon (row 11).

## Requests
- kg, drug key bug (ingest/common.py norm_ing): "SODIUM CITRATE, UNSPECIFIED FORM" loses SODIUM and CITRATE as salt words and keeps "UNSPECIFIED FORM", so the ACD-A Drug id is "CITRIC ACID + DEXTROSE + UNSPECIFIED FORM|INJ". The same leftover is in 9 Drug keys. "TRISODIUM CITRATE DIHYDRATE" becomes "TRISODIUM" (Citra's ACD-A, and Fenwal 0942-9001), so the same solution can split across Drug nodes by how the label spells the citrate salt. Suggest: drop ", UNSPECIFIED FORM" before parsing, and map citrate salts (sodium citrate, trisodium citrate) to one key, or key on openFDA's UNII codes instead of names. The Drug id shows on screen in the opening, so it should read as a drug name.
- kg, scope: Citra Labs ACD-A 23731-6051 is out of scope because openFDA lists its route as EXTRACORPOREAL (Fenwal's is INTRAVENOUS). It is a real independent ACD-A source (own plant 962863838). Either add EXTRACORPOREAL to scope or say in the README limits that extracorporeal-only products are not in the store. Haemonetics 53157-796 is not in the openFDA NDC file at all; same limits line.
- kg, after v2: please rerun `python3 -I research/check_store_csv.py`. Expected from DailyMed: ab19b011 v6 in force on 2024-09-26; the Pfizer letter count on 2023-07-19 should be checked, not assumed.
- ui and CTO: the opening wording, per "READ FIRST" item 1. Phrases to avoid: "hidden", "secret", "nobody knew", "it was in the footnote".
- ml: the baseline claim wording, per item 2.

## Notes
- My first establishment parser read the parent registrant as a factory (nested SPL elements). I fixed it in research/spl_estab.py. I checked ingest/estab.py: it reads performance as a direct child of each assignedEntity, which is correct.
- Company letters are linked, never committed (research/dl/ is gitignored). Letter signers are not named anywhere.
- Renamed my own references to RxTwin (`grep -rn -i sameplant docs/sources.md docs/related_work.md research/ team/out/research.md` returns nothing).
