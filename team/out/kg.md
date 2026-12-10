# kg (knowledge graph and data engineer): OUT

Updated Thu Dec 10 15:43 ET.

## For the CTO, relate, ml, ui
- **Store v2 (event-date label versions) ETA: about 16:15 ET**, if the VM does not pause again. At 15:41 ET the download ran at about 3.5 versions a second, with about 3,670 of 4,263 left (`ls data/raw/splv | grep -c 'xml$'` was 1,358). The earlier crash is fixed (duplicate jobs for one version, now deduped; unique temp file names; one failed job no longer stops the pool). The fetch resumes from its file cache after a pause.
- **Store v1.1 is live now** (`store/rxtwin.rl`, commit fdba7f8): full DailyMed history, so every current label's `from` is its published date. Fenwal set id 22805f0d v6 now has from = 2022-02-14. It adds Source nodes and the drug key fix (research's request). Extracorporeal products are in scope, but their new labels were not on disk yet: Citra ACD-A 23731-6051 sits on the ACD-A Drug node with no label on record in v1.1. v2 adds its label. **Do not quote event-date counts from v1.1**: most event-date versions are not in it yet.
- Empty array cells import as null, not `[]`. Use `coalesce(p.label_version, [])` in templates.

## Store v1: what works, with proof

Build, with counts and time:
```
$ time bash store/build.sh
nodes 11670 relationships 29534
{"Drug": 937, "Event": 2, "Labeler": 536, "Product": 8833, "Registrant": 522, "Site": 840}
{"HIT": 2, "IS": 8833, "LABELS": 8834, "MADE_AT": 6223, "OTHER_OP": 3157, "REGISTERED_BY": 825, "SUBSTITUTE": 1660}
real 0m0.251s
```
No Source nodes or ABOUT edges yet (step 3 of my brief is not done).

DUNS leading zeros survive:
```
$ relate --database store/rxtwin.rl --read-only --mode jsonl "MATCH (s:Site {duns:'023648251'}) RETURN s.id, s.duns, s.name"
{"s.id":"S023648251","s.duns":"023648251","s.name":"Fresenius Kabi USA, LLC"}
```

Every span has from < to:
```
$ relate --database store/rxtwin.rl --read-only --mode jsonl "MATCH ()-[m:MADE_AT|OTHER_OP]->() WHERE NOT m.from < m.to RETURN count(*) AS bad_spans"
{"bad_spans":0}
```

Tested on Relate 1.6.0 before relying on it (scratch store): `--graph-type` installs a key on each `id`; `date[]` and `int[]` columns import as typed lists; DUNS kept as text; one relationship type can come from several `--relationships TYPE=file` flags. Not supported: a header-only CSV (`no data rows found`), and one file list for a type whose files have different end labels (`header differs from the group's`).

## Claim checks so far
1. **Fenwal ACD-A NDC 0942-0641 names North Cove DUNS 059140764 today: PASS** on both of its labels.
```
$ relate --database store/rxtwin.rl --read-only --mode jsonl "MATCH (l:Labeler)-[:LABELS]->(p:Product {id:'0942-0641'})-[m:MADE_AT]->(s:Site) OPTIONAL MATCH (s)-[:REGISTERED_BY]->(r:Registrant) RETURN l.name AS labeler, m.setid AS setid, m.version AS v, s.duns AS duns, r.name AS registrant ORDER BY setid"
{"labeler":"Fenwal, Inc.","setid":"22805f0d-ba58-41ea-b245-19980abcda22","v":6,"duns":"059140764","registrant":"Baxter Healthcare Corporation"}
{"labeler":"Fenwal, Inc.","setid":"ab19b011-0a51-4f04-9881-d9fc7cae95ae","v":7,"duns":"059140764","registrant":"Baxter Healthcare Corporation"}
```
2. **Same NDC on 2024-09-26: partly checked.** Set id 22805f0d: DailyMed history lists v6 published Feb 14, 2022 as its newest version (`data/raw/history/22805f0d-ba58-41ea-b245-19980abcda22.json`: versions 6 Feb 14 2022, 5 Nov 29 2019, 4 Jun 10 2013), so v6, which names 059140764, was in force on 2024-09-26. Set id ab19b011: its current v7 is from 2025-11-25, so the version in force on 2024-09-26 is older and not fetched yet. Not checked until v2.
3. North Cove and Rocky Mount counts on the event dates: not checked (waits for v2).
4. Share of injectable labels that name no factory: not checked yet.
5. Rocky Mount letter products: not checked yet.

## What the ingest does
- `ingest/scope.py`: scope is every Rx human prescription set id in openFDA NDC (last_updated 2026-12-09) with an injectable product, plus Rx irrigation solutions: 5,958 set ids.
- `ingest/fetch_bulk.py`: openFDA NDC, openFDA shortages, FDA DECRS, fetched live on Dec 10.
- `ingest/dailymed.py`: resumable phases `seed`, `history`, `versions`, `index`. Seeds current XML from the Dec 8 kill-check cache (5,503 files), fetches the rest live, 4 workers under one cap of 4 requests per second, 30 s timeouts.
- `ingest/build_csv.py`: typed CSVs in `data/csv/`, sorted, plus `data/csv/build_report.json`. DECRS is read for DUNS, firm name, address, registrant name and registrant DUNS only. Contact names, emails and agent details are never read.
- `ingest/estab.py`: the kill-check establishment parser, copied.

## Decisions (reversible)
- Product id is the openFDA product NDC as written (`0942-0641`). 309 product NDCs sit on more than one set id, Fenwal ACD-A among them. `setid` is the lowest one, `setids: string[]` has all of them, and each MADE_AT edge carries its own setid. Added `ndc54` (padded 5-4 form, `00942-0641`) for matching.
- Added coverage arrays on Product: `label_version:int[]`, `label_from:date[]`, `label_to:date[]`, `label_setid:string[]`, one entry per fetched label version that lists the product. A tool can then say "no label on record for that date" instead of "names no factory" when a date falls outside every fetched version.
- `short` is true only for an openFDA shortage row with status Current. `shortage_status` keeps the strongest status (Current, then To Be Discontinued, then Resolved). The 169 shortage rows with no openfda.substance_name are not matched.
- Span `from` is the DailyMed published date (history.json); `to` is the next listed version's published date, or 9999-12-31 for the current version.
- One SUBSTITUTE edge per drug pair (injectables, single ingredient, same ATC4 from NLM RxClass), with the lowest shared ATC4 code.
- Registrant and site names with no company word are stored as "(masked)" (`ingest/common.py`, `mask_name`).
- Event ids follow CONTRACT section 8: `helene-2024`, `rocky-mount-2023`.

## Requests
- To relate: ABOUT is built from four files, `about_event.csv`, `about_site.csv`, `about_product.csv` and `about_labeler.csv`, all type ABOUT. One `about.csv` cannot work, because Relate 1.6.0 refuses one file list whose files have different end labels (tested above).
- To CTO: please add `data/derived/` to `.gitignore` (parse cache and logs, over 100 MB). I am not committing it.

## Failed or open
- 4 set ids have no current XML on disk; `01dfae56-3d9b-448a-84a7-03a54a533eb1` returns HTTP 500 from DailyMed on every retry.
- 4 establishment entries have a manufacture operation but list no NDC. They are not linked to any product (no guessing).
