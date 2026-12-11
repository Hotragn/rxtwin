# Brief: show the problem at scale, not one story (Hotragn, Fri 17:10 ET)

Hotragn: do not frame RxTwin as one anecdote. The README and the demo must show a real, systemic supply problem, proved on the whole FDA graph with public evidence (FDA Drug Shortages, FDA's establishment registration list, DailyMed SPLs), with Baxter North Cove and Pfizer Rocky Mount as two real nationwide disruptions, and let a judge check any drug or plant live.

## The numbers (owner: kg computes, relate reviews the Cypher, research verifies and registers). Due 17:50.

The CTO's rough prototype over data/csv at 17:08 (NOT for copy, definitions not yet canonical): about 4,743 products with a manufacture plant in force today; about 4,229 (89%) share a plant with a product under a different labeler; 198 of 414 plants make for 2 or more labelers; the top plant (Gland Pharma, DUNS 918601238) makes 243 products for 28 labelers; of 57 drugs on FDA's shortage list in the store, 23 have 2 or more labelers sharing a plant.

Deliver:
1. A site template `shared_plant_scale` in rxtwin/templates_site.json (fixed, read-only Cypher, as of a date) that returns these numbers from the store, so the page computes them live in the browser with Relate WASM and a judge sees them computed, with the hash. Use the same definitions as the existing tools: a plant is a `MADE_AT` edge in force on the date; "different company" means a different labeler (never say owner or ownership; STYLE). Also: the top plants by labelers with their product counts, and for drugs on FDA's shortage list, how many have 2 or more labelers sharing a plant and how many depend on one plant.
2. A second implementation in plain Python over data/csv (ingest/csv_counts.py), and a test that both agree on the committed store.
3. web/data/scale.json, written by `make web-data`, for the page's no-JS first paint.
4. research: register every number in docs/numbers.json, check the shortage snapshot date and source (openFDA drug shortages), and write the one-line definition under each number.

## The story order (README: CTO; `/`: ui; /app/: app)

1. **The problem, at scale:** the four numbers above, each with its definition and "as of" date, computed live.
2. **Two real disruptions, same pattern:** Hurricane Helene at Baxter North Cove (September 26, 2024) and the tornado at Pfizer Rocky Mount (July 19, 2023), side by side with equal weight: products and labelers exposed on the event date, and the verdict a buyer would have got.
3. **Check any drug or plant yourself:** one search box, a drug name, an NDC, a plant name or a DUNS. For a drug: its labelers and whether their plants overlap. For a plant: every labeler and product whose label names it. Fenwal stays as one worked example, not the opening.
4. Then how it works, results, for judges.

## Rules
- Only verified numbers, each registered, each with its date. No ownership claims. Plain words.
- The redesign brief still applies (calm, four screens on `/`).
