# Amendments to the v2 pre-registration

Each entry is dated and written before the runs it affects. eval/PREREGISTRATION_v2.md is not edited.

## 1. Fri December 11, about 17:20 ET: a start on an unfrozen tool file, stopped and set aside

- **What happened:** step 2 of the v2 freeze (283ce71, about 17:07 ET) hashed rxtwin/templates_v2.json as relate committed it in d032e8f. At 17:10 relate committed 5527265, which changed one line of the `drug_labelers` Cypher (an exact drug id now returns only that drug). The held-out run started at 17:11 without a fresh `python -m eval.freeze_v2 --verify`, so E2 ran on a tool file that did not match the manifest.
- **What we did:** the CTO's 17:17 note asked to wait for relate's word that both tool files are final and to verify the manifest before starting. The run was stopped at about 17:14 ET after 5 tapes (C v2-N01, C v2-P01, D v2-N01, E2 v2-N01, E2 v2-N05, all scored correct by the harness). They are kept in `eval/runs/v2-aborted-unfrozen-templates` with the run log, and are never scored or reported as results.
- **The fix:** when relate says templates_v2.json and tools_v2.py are final, step 2 is run again (`python -m eval.freeze_v2 --tools`), committed, verified, and the held-out run starts from its first question as `v2-cerebras-qwen3.8-27b-k1`. Arms C and D did not change, so their identical requests are answered from the response cache, as in any resumed run. The questions, keys, prompts, scorer and analysis do not change.
- **From then on**, any change to rxtwin/templates_v2.json or rxtwin/tools_v2.py needs a dated entry here before the next v2 run.

### 1a. Fri December 11, 17:24 ET: step 2 run again on relate's final tool files

relate wrote "FINAL v2 tools: 5527265" at 17:23 ET (relate's notes). Step 2 was run again on that state: rxtwin/templates_v2.json (SHA-256 1303c2934fc35a82...), rxtwin/tools_v2.py (19ae802e886548f5...) and, newly listed, rxtwin/templates_v2.py (1c6268aca29593f3..., the loader tools_v2.py uses), with E2's prompt and schemas. eval/freeze_v2.py now lists that third file. The held-out run starts from its first question after this commit.

## 2. Fri December 11, 18:28 ET: the time stop moves from 17:30 to 19:20 ET

- **Why:** the VM paused from 17:28 to 18:21 ET, and every session stopped with it. Separately, at about 18:20 Claude Code stopped the run because the machine was low on memory, after 22 of 126 runs (C 7, D 8, E2 7). Those tapes are kept, and the run resumes where it stopped.
- **The change:** the held-out run may go on until 19:20 ET (eval/PREREGISTRATION_v2.md said 17:30). The budget stop stays: v2 runs stop when new spend since the 07:59 ET reading reaches $8.00 at list price. Whatever has finished on all three agents at the stop is analysed, as pre-registered, with the count next to every number. The retest runs only if the held-out set finishes before 19:20.
- **Workers:** 2 instead of 3, to use less memory. This changes only how many runs are in flight at once, not any run.
- **What has been seen of v2 results:** nothing has been analysed. While checking where the stopped run had got to, ml printed the last two lines of the run log, which show two runs' scores: D on v2-N03 and C on v2-N02, both scored correct. No other v2 answer or score has been read. Until 19:20 only tape counts are checked, never the log's score lines or the tapes' contents.

## 3. Fri December 11, 19:20 ET: the retest ran before the note to skip it arrived

- The held-out set finished all 126 runs at 19:07 ET, before the 19:20 stop, so under entry 2 the retest started (E2 on the 28 v1 questions in the store-wide count, lookup and letter patterns). It finished at 19:13 for $0.46 at list price, under the $8.00 stop.
- The CTO's 19:15 note asked to skip it to keep budget. It had already finished. It is reported in docs/results_v2.md under "Retest on questions I had already seen (not a result)", as pre-registered, and never as a result.
