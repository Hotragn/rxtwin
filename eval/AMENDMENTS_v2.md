# Amendments to the v2 pre-registration

Each entry is dated and written before the runs it affects. eval/PREREGISTRATION_v2.md is not edited.

## 1. Fri December 11, about 17:20 ET: a start on an unfrozen tool file, stopped and set aside

- **What happened:** step 2 of the v2 freeze (283ce71, about 17:07 ET) hashed rxtwin/templates_v2.json as relate committed it in d032e8f. At 17:10 relate committed 5527265, which changed one line of the `drug_labelers` Cypher (an exact drug id now returns only that drug). The held-out run started at 17:11 without a fresh `python -m eval.freeze_v2 --verify`, so E2 ran on a tool file that did not match the manifest.
- **What we did:** the CTO's 17:17 note asked to wait for relate's word that both tool files are final and to verify the manifest before starting. The run was stopped at about 17:14 ET after 5 tapes (C v2-N01, C v2-P01, D v2-N01, E2 v2-N01, E2 v2-N05, all scored correct by the harness). They are kept in `eval/runs/v2-aborted-unfrozen-templates` with the run log, and are never scored or reported as results.
- **The fix:** when relate says templates_v2.json and tools_v2.py are final, step 2 is run again (`python -m eval.freeze_v2 --tools`), committed, verified, and the held-out run starts from its first question as `v2-cerebras-qwen3.8-27b-k1`. Arms C and D did not change, so their identical requests are answered from the response cache, as in any resumed run. The questions, keys, prompts, scorer and analysis do not change.
- **From then on**, any change to rxtwin/templates_v2.json or rxtwin/tools_v2.py needs a dated entry here before the next v2 run.

### 1a. Fri December 11, 17:24 ET: step 2 run again on relate's final tool files

relate wrote "FINAL v2 tools: 5527265" at 17:23 ET (team/out/relate.md). Step 2 was run again on that state: rxtwin/templates_v2.json (SHA-256 1303c2934fc35a82...), rxtwin/tools_v2.py (19ae802e886548f5...) and, newly listed, rxtwin/templates_v2.py (1c6268aca29593f3..., the loader tools_v2.py uses), with E2's prompt and schemas. eval/freeze_v2.py now lists that third file. The held-out run starts from its first question after this commit.
