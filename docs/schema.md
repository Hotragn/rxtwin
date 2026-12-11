# Store schema

`store/rxtwin.rl` is one Relate 1.6.0 file, built by `bash store/build.sh` from the CSVs in `data/csv/`. The CSVs come from public FDA and NLM data through `python -m ingest all` (sources and fetch dates in `data/SOURCES.md`). The import uses `--graph-type`, so every node label has a key on `id`, every property has a type, and the store refuses a duplicate id or a mistyped value afterwards.

Scope: every Rx human prescription label (SPL set id) in the openFDA NDC directory with a product whose route or dosage form is parenteral, extracorporeal or irrigation. Oral and topical products are not in the store.

The plant that makes a product always means a `MADE_AT` edge: the label lists that establishment with a manufacture operation for that product. Nothing else counts as making it.

## Nodes

**Labeler** `{id, name, duns}`. The company that owns the label (the SPL author). `id` is `L` plus its DUNS, or `LN:` plus the name in capitals when the label gives no DUNS.

**Product** `{id, name, generic, setid, setids, route, dosage_form, marketing_category, ndc54, label_version, label_from, label_to, label_setid}`. One product NDC as openFDA writes it, for example `0942-0641`.
- `ndc54` is the same NDC padded to 5 and 4 digits (`00942-0641`), for matching NDCs written other ways.
- `setids` lists every label the product appears on. A few hundred product NDCs sit on more than one label (Fenwal ACD-A is on two). `setid` is the lowest of them. Read the set id from each `MADE_AT` edge, not from here.
- `label_version`, `label_from`, `label_to`, `label_setid` are parallel lists, one entry per label version fetched that lists this product. They answer "was there a label on record for this product on day D?" Without them, a day that no fetched version covers would look like "the label names no factory". Empty lists import as null, so read them with `coalesce(p.label_from, [])`.

**Drug** `{id, name, form_class, short, shortage_status, shortage_snapshot, atc4}`. An ingredient key plus a form class, for example `CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ`.
- The key is the sorted set of active ingredient names with salt and hydrate words removed (`ingest/common.py`, `norm_ing`). Strength is not part of the key, so ACD-A and ACD-B, which differ only in strength, are one Drug.
- `form_class` is `INJ` (parenteral or extracorporeal) or `IRRIGATION`.
- `short` is true when openFDA's drug shortage file has a row with the same key and form class and status Current. `shortage_status` is the strongest status found (Current, then To Be Discontinued, then Resolved), and `shortage_snapshot` is that file's date. Shortage rows with no openFDA substance name are not matched.
- `atc4` lists the ATC level 4 classes NLM RxClass gives for a single-ingredient injectable key.

**Site** `{id, duns, name, country}`. An establishment named on a label. `id` is `S` plus the DUNS. `duns` is always nine digits with leading zeros. `country` comes from the FDA registration file (DECRS) when the DUNS is registered there.

**Registrant** `{id, duns, name, masked}`. The company that registered the site with FDA (DECRS). A name with no company word in it may belong to a private person, so it is stored as `(masked)` with `masked = true`.

**Event** `{id, name, date}`. A plant loss: `helene-2024` (Hurricane Helene at Baxter North Cove, 2024-09-26) and `rocky-mount-2023` (the tornado at Pfizer's Hospira plant in Rocky Mount, 2023-07-19).

**Source** `{id, title, publisher, date, url, quote, checked}`. An outside record RxTwin cites. `quote` is checked word for word against the live document on the `checked` date by `python -m ingest.sources`. The file itself is not stored.

## Relationships

**`(Labeler)-[:LABELS]->(Product)`**. The labeler of the label in force today.

**`(Product)-[:IS]->(Drug)`**. One per product.

**`(Product)-[:MADE_AT {from, to, setid, version, ops}]->(Site)`**. Label version `version` of label `setid` lists this site with a manufacture operation for this product. The version was in force from `from` (its DailyMed published date) until `to` (the next version's published date, or 9999-12-31 for the current version). `ops` lists every operation the label gives the site, for any product on that label, not only this one. One edge per product, site and version. A version is in force on day D when `m.from <= D < m.to`.

**`(Product)-[:OTHER_OP {from, to, setid, version, ops}]->(Site)`**. The same, for a site the label does not list with a manufacture operation for this product (it may pack, label, test or make an ingredient for it). Kept for display. No verdict uses it. Because `ops` covers the whole label, 34 OTHER_OP edges on store v2 still include `manufacture`: the site makes another product on the same label. For example, label 3b2dd84e version 49 lists site 030606222 with a manufacture operation for 0409-4713 and 0409-4776, and only with other operations for 0409-4275.

**`(Site)-[:REGISTERED_BY]->(Registrant)`**. From DECRS. Each site has at most one registrant.

**`(Drug)-[:SUBSTITUTE {basis, atc4}]->(Drug)`**. Two single-ingredient injectable drugs in the same ATC level 4 class. One edge per pair, stored once (walk it in both directions), with the lowest shared class. ATC4 is a therapeutic class, not a substitution list. Walk it one hop at most.

**`(Event)-[:HIT {from}]->(Site)`**. The site an event took out, from the event date.

**`(Source)-[:ABOUT]->(Event|Site|Product)`**. What a source is about. A letter that lists product NDCs is linked to each listed product that is in the store. The Fresenius Kabi Canada letter names no US NDC and does not mention Fenwal, so it is linked only to the event and the site.

## What the graph cannot say
- About half of the injectable labels in force today name no plant (see the counts below). For those, the answer is `UNKNOWN`.
- Only label versions I fetched carry edges: the current version, and the version in force on each event date. Other dates may fall between fetched versions. Use the Product coverage lists to tell "no label on record" from "names no plant".
- A label names where a product was made. It does not say how much, or whether a line was running on a given day.
- DECRS is today's registration file. A site's registrant on an event date may have been different.

## Hashes: use row hashes, not the file hash
Two builds from the same CSVs give the same nodes, relationships and properties, but not the same `.rl` bytes: three builds gave three different file SHA-256 values on Dec 10 (Relate 1.6.0 writes the file that way). So never print or compare the SHA-256 of `store/rxtwin.rl`. Compare content instead: the export's `graph_sha256` or a tool's `rows_sha256`. `tests/test_data_store.py::test_rebuild_is_deterministic` builds the store twice and checks that every MADE_AT row is the same.

## Counts (store v2, built Fri Dec 11 2026)
From `store/import_report.json`, written by `bash store/build.sh`.

| Node label | Count |
|---|---|
| Drug | 927 |
| Event | 2 |
| Labeler | 534 |
| Product | 8,844 |
| Registrant | 574 |
| Site | 976 |
| Source | 3 |
| Total | 11,860 |

| Relationship type | Count |
|---|---|
| ABOUT | 99 |
| HIT | 2 |
| IS | 8,844 |
| LABELS | 8,845 |
| MADE_AT | 11,519 |
| OTHER_OP | 6,418 |
| REGISTERED_BY | 913 |
| SUBSTITUTE | 1,663 |
| Total | 38,303 |

Inputs (`data/csv/build_report.json`): openFDA NDC last_updated 2026-12-09, 9,518 NDC rows in scope (305 with no label, left out), 309 products on more than one label, 913 of 976 sites found in DECRS, shortage snapshot 2026-12-09.

Injectable labels in force today that name no plant: 2,981 of 5,933 (50.2%), from `python -m ingest.claims` (claim `injectable_labels_naming_no_factory`, results in `data/csv/claims.json`).
