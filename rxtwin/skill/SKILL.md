---
name: rxtwin-store
description: Answer backup-source questions about US injectable drugs from the RxTwin Relate store (store/rxtwin.rl): which plant a product's label names on a date, whether two products share a plant, what a plant outage takes down, and the nearest independent source. Use it with the rxtwin MCP tools or with read-only Cypher against the store.
---

# RxTwin store

The store is one Relate 1.6.0 file, `store/rxtwin.rl`, built from FDA labels (openFDA NDC directory and DailyMed SPL), FDA establishment registrations, and two plant events. Open it read-only.

## Use the typed tools first

The rxtwin MCP server (`python -m rxtwin serve-mcp --store store/rxtwin.rl`) has one tool per question. The verdicts (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`, `NOT_FOUND`) are computed by Cypher in the tool. Never compute a verdict yourself from rows; call the tool and quote its verdict, its path and its `rows_sha256`.

| Question | Tool |
| --- | --- |
| Is this backup made at the same plant as what I buy now? | `check_backup` or `check_backup_list` |
| Does this product depend on the plant an event hit? | `check_against_event` |
| Which plant does the label name, on a date? | `who_makes` |
| What else does this plant make? | `plant_exposure` |
| Where else can I get this drug, from a plant that is not mine and not down? | `nearest_independent_source` |
| What does an outage take down, and what is each product's nearest source? | `outage_impact` |
| Which drugs depend on a single plant? | `plants_you_cant_lose` |
| How did the label change over time? | `label_history` |
| Find a product by name or NDC | `find_product` |
| Check a whole list (a supplier letter, a shortage list) against a date, an event or a plant, in one call | `check_list` |
| How many products, plants, labelers; which plants, labelers or drugs carry the most | `store_summary` |
| Who sells this drug, with how many products each | `drug_labelers` |
| Find a product with its labeler's DUNS, drug id, form and plant count | `lookup_product` |

The last four are the v2 tools (rxtwin/templates_v2.json). `store_summary` takes one `measure`: `totals`, `products_in_force`, `products_naming_a_plant`, `products_naming_no_plant`, `top_plants`, `top_labelers`, `top_drugs` or `plants_by_country`. Every NDC argument accepts the forms a buyer pastes: 10 or 11 digits, with or without hyphens, package NDCs, an "NDC" prefix, a trailing comma.

Use `read_cypher` (or `relate --database store/rxtwin.rl --read-only`) only for questions no tool covers. It refuses anything that is not a pure read.

## Graph

```
(:Labeler)-[:LABELS]->(:Product)-[:IS]->(:Drug)-[:SUBSTITUTE]-(:Drug)
(:Product)-[:MADE_AT {from, to, setid, version, ops}]->(:Site)-[:REGISTERED_BY]->(:Registrant)
(:Product)-[:OTHER_OP {from, to, setid, version, ops}]->(:Site)
(:Event {id, name, date})-[:HIT {from}]->(:Site)
(:Source {title, publisher, date, url, quote, checked})-[:ABOUT]->(:Product|:Site|:Event)
```

- Product `id` is the NDC product code as the label prints it, such as `0942-0641`. `ndc54` holds the 5-4 form.
- Site `id` is `S` plus the 9-digit DUNS (`S059140764`); `duns` holds the digits as a string, leading zeros kept. Registrant `id` is `R` plus the DUNS.
- A `MADE_AT` edge is one label version naming a site with a manufacture operation. It is in force on day `d` when `m.from <= d AND m.to > d`. The current version has `to = date('9999-12-31')`. `OTHER_OP` edges are sites the label names for other operations, mostly analysis, API manufacture, relabeling and repacking. No tool treats them as the plant that makes the product.
- Drug `id` is the active ingredients plus form, such as `CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ` for ACD-A. `SUBSTITUTE` links drugs that share an ATC level 4 code (`basis: 'ATC4'`, the code in `atc4`); it is a lead for a pharmacist, not a clinical equivalence.
- Event ids: `helene-2024` (Baxter North Cove, 2024-09-26) and `rocky-mount-2023` (Pfizer Rocky Mount, 2023-07-19).
- Registrant names that look like private people are masked (`masked: true`).

## Read-only Cypher that works on this store

Which plant the label in force names, on a date:

```cypher
MATCH (p:Product {id: '0942-0641'})-[m:MADE_AT]->(s:Site)
WHERE m.from <= date('2024-09-26') AND m.to > date('2024-09-26')
OPTIONAL MATCH (s)-[:REGISTERED_BY]->(g:Registrant)
RETURN p.id AS ndc, s.duns AS duns, s.name AS site, g.name AS registrant, m.setid AS setid, m.version AS version
```

Products whose label in force on the event date names the plant the event hit:

```cypher
MATCH (e:Event {id: 'helene-2024'})-[:HIT]->(s:Site)<-[m:MADE_AT]-(p:Product)
WHERE m.from <= e.date AND m.to > e.date
MATCH (l:Labeler)-[:LABELS]->(p)
RETURN l.name AS labeler, p.id AS ndc, p.name AS product ORDER BY labeler, ndc LIMIT 25
```

Labelers that put their own name on products made at one plant (different company, same plant):

```cypher
MATCH (s:Site {duns: '059140764'})<-[m:MADE_AT]-(p:Product)<-[:LABELS]-(l:Labeler)
WHERE m.to = date('9999-12-31')
RETURN l.name AS labeler, count(DISTINCT p) AS products ORDER BY products DESC
```

Drugs whose labels in force today name exactly one plant:

```cypher
MATCH (d:Drug)<-[:IS]-(p:Product)-[m:MADE_AT]->(s:Site)
WHERE m.to = date('9999-12-31')
WITH d, collect(DISTINCT s.duns) AS plants
WHERE size(plants) = 1
RETURN d.id AS drug, plants[0] AS only_plant ORDER BY drug LIMIT 25
```

The nearest other product of the same drug or a substitute, made at a plant outside a blocked list. Compute the blocked products first and test them with `NOT q.id IN blocked`: in Relate 1.6.0 a node predicate that holds a subquery with its own `WHERE` is applied after `ALL SHORTEST` selects, which can drop a valid longer path (docs/upstream/relate-shortest-subquery-predicate.md).

```cypher
WITH date('2024-09-26') AS d
MATCH (start:Product {id: '0942-0641'})
OPTIONAL MATCH (:Site {id: 'S059140764'})<-[mb:MADE_AT]-(b:Product) WHERE mb.from <= d AND mb.to > d
WITH d, start, collect(DISTINCT b.id) AS blocked
MATCH path = ALL SHORTEST (start)-[:IS]->(:Drug)-[:SUBSTITUTE]-{0,1}(:Drug)<-[:IS]-(q:Product WHERE NOT q.id IN blocked)-[m:MADE_AT WHERE m.from <= d AND m.to > d]->(s:Site)
RETURN q.id AS candidate, s.duns AS duns, s.name AS site, length(path) AS hops ORDER BY hops, candidate LIMIT 10
```

Public sources the store cites for a plant:

```cypher
MATCH (src:Source)-[:ABOUT]->(:Site {duns: '059140764'})
RETURN src.publisher AS publisher, src.date AS date, src.title AS title, src.url AS url ORDER BY date
```

## Rules

- Always put the date in the query. A label edge with no date filter mixes label versions from different years.
- A product with no `MADE_AT` edge in force has a label that names no plant for that date. Say `UNKNOWN`; never guess.
- Quote NDCs, DUNS numbers and set ids exactly as the rows give them.
