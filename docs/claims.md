# Claims check

Every claim, number and quote the entry makes about the outside world or about other people's work, checked against its source. Status is one of: checked, wrong, unverifiable, or wording (true, but the words say more or less than the source). Wrong and unverifiable claims come out of the entry. Wording rows give the fix.

Proving commands: `python3 -I research/recheck.py [keys]` (live sources), `bash research/check_papers.sh` (papers), `python3 -I research/check_store_csv.py` (store CSVs against the sources). Source details and quotes: docs/sources.md.

## Pass 1, Thu Dec 10 2026, 11:00 ET: team/DECISIONS.md and STATUS.md

| # | Claim | Where | Source | Status | Fix or note |
|---|---|---|---|---|---|
| 1 | Fenwal set id ab19b011 v6, effective 2022-02-11, replaced by v7 in Nov 2025, so in force on 2024-09-26 | DECISIONS 09:30 item 1 | DailyMed history.json and v6 zip; `recheck.py fenwal_ab19_v6 fenwal_ab19_v7` | checked | v7 effective 2025-11-25, published Nov 26 2025 |
| 2 | v6 prints CODE 4B7891X | DECISIONS item 1 | v6 SPL text; `recheck.py fenwal_ab19_v6` | checked | |
| 3 | v6 prints "Manufactured by: Baxter Healthcare Corporation, Deerfield, IL" | DECISIONS item 1 | v6 SPL text | checked | Exact text has no comma: "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". On screen, show the label image or the exact text, not a retyped line. |
| 4 | Deerfield, IL is Baxter's head office | DECISIONS item 1 | Baxter press release, "Published Location: DEERFIELD, Ill." (`recheck.py baxter_0929`) | wording | The dateline shows Baxter issues news from Deerfield. I have not opened a Baxter page that says "headquarters". Say "Baxter's Deerfield, IL address" unless a source for "head office" is added. |
| 5 | The plant appears only in the label's structured data: DUNS 059140764 | DECISIONS item 1 | v6 SPL; `recheck.py fenwal_ab19_v6` (manufacture DUNS ['059140764']) | checked | |
| 6 | FDA's registration list places DUNS 059140764 at 65 Pitts Station Rd, Marion, NC, North Cove | DECISIONS item 1 | DECRS row; `recheck.py decrs` | wording | DECRS says "65 Pitts Station Rd, Marion, North Carolina (NC) 28752". It does not say "North Cove". The name comes from Baxter ("its North Cove facility in Marion, N.C.") and Fresenius Kabi ("the Baxter North Cove facility located in Marion, NC"). Say: "FDA's registration list places it at 65 Pitts Station Rd, Marion, NC. Baxter calls that plant North Cove." |
| 7 | A buyer holding that bag knew Baxter made it, but not which plant | DECISIONS item 1 | v6 printed text | wording | The label shows Baxter made it and does not print the plant. What any buyer "knew" is not in a source. Say "could read that Baxter made it, but not which plant". |
| 8 | v7 (Nov 2025, after the storm) prints the Marion address | DECISIONS item 2 | v7 SPL text, including "LABEL ISSUE DATE 07/2023"; `recheck.py fenwal_ab19_v7` | checked | v7's label issue date is printed as "07/2023", so the Marion line may predate the storm on physical bags. The SPL version with it was published Nov 2025. Say "the label version published in Nov 2025", not "changed after the storm". |
| 9 | Fenwal was Baxter's blood business until 2007; Fresenius Kabi has owned it since 2012 | DECISIONS item 3 | Baxter FY2007 10-K Note 3; Fresenius Dec 14 2012; `recheck.py baxter_10k_2007 fresenius_1214` | checked | Divested Feb 28 2007 (to TPG); Fresenius Kabi closed Dec 14 2012. |
| 10 | Arteriocyte ACD-A 43203-852 is made at Terumo BCT's plant, DUNS 233649834, the same plant as Terumo's own ACD-A 14537-820 | DECISIONS item 4 | DailyMed labels; `recheck.py arteriocyte_acda terumo_acda` | checked | Both labels are 2025 versions (effective 2025-01-23 and 2025-01-21). Say "today's labels". In store v1 both share one Drug node (`check_store_csv.py` item 4). |
| 11 | Rayner's Omidria label names Hospira's Rocky Mount plant | DECISIONS item 4 | DailyMed f25d7a42 v2; `recheck.py rayner_omidria` | wording | It names two manufacturers: Hospira 093132819 (Rocky Mount) and Patheon Manufacturing Services LLC 079415560. Say "names Hospira's Rocky Mount plant as one of its two manufacturers". Whether Omidria was short after the 2023 tornado: not checked, do not imply it. |
| 12 | C4B7891X and CODE 4B7891X corroborate, never confirm | DECISIONS item 5 | FK letters; v6 and v7 SPL | checked | |
| 13 | #216 reports a pre-registered flat-files arm and a small in-browser model on its graph tools | DECISIONS item 6 | #216 Devpost and docs/agent.md; `recheck.py dp_216 dp_216_agentdoc` | checked | Its flat arm has "four file tools over seven of the public files"; its in-browser model is Qwen3.5 (4B for the scored run). |
| 14 | FDA's "Baxter's manufacturing recovery" page is now 404 | DECISIONS item 7 | curl, Dec 10 2026 | checked | |
| 15 | "the label's factory line still names Baxter North Cove" | STATUS, decision section | v6 and v7 SPL | wording | Same as row 6: the label names Baxter Healthcare Corporation and, on v7, Marion, NC. |
| 16 | `make demo` picks label version 6, the one in force on 2024-09-26 | STATUS, Done | store v1; `check_store_csv.py` item 1 | checked | In v1 this is set id 22805f0d v6. ab19b011 v6 arrives with store v2. |
| 17 | Rocky Mount: 12 of 12 letter NDCs in the store name the plant | round 4 plan, may reach README | `check_store_csv.py` item 3 | wording | True on fetched labels (today's). On 2023-07-19 only 2 of 12 have an edge in store v1. Recount on v2 before printing any event-date number. |

Pass 2 (all OUT files, README, web copy, docs/numbers.md) starts Thu 14:00 ET.
