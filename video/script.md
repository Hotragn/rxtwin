# RxTwin demo video: narration (draft)

Draft by research, Fri Dec 11, 18:30 ET. Final after the v2 numbers land. About 260 words, read at a calm pace (about 2 minutes). Every number is an entry in docs/numbers.json (ids in brackets, not read aloud). Shots are qa's, matched line by line. Voice rule (docs/STYLE.md): "I" for what Hotragn did, "we" only when the viewer follows along.

## 1. The problem, at scale (/ , the scale numbers)

When a drug runs short, a hospital buyer picks a backup from a different company. But a different company does not mean a different plant.

I read FDA's labels and FDA's registration list into one Relate graph. On December 10, 2026, 4,743 injectable and irrigation products have a label that names the plant that makes them. For 4,229 of them, that plant also makes products for another labeler. One plant makes 243 products for 28 labelers. Of 57 drugs in shortage, 23 have two labelers sharing a plant.

[scale.on_date, scale.products_naming_a_plant, scale.products_sharing_a_plant, scale.top_plant_products, scale.top_plant_labelers, scale.shortage_drugs, scale.shortage_drugs_shared_plant]

## 2. Two real disruptions (/ , the two event cards)

Two real plant losses show the same pattern. On September 26, 2024, Hurricane Helene flooded Baxter's North Cove plant. That day, the labels for 93 products from 4 labelers named it. On July 19, 2023, a tornado hit Pfizer's Rocky Mount plant: 128 products from 4 labelers. A buyer who switched from Omeros' Omidria to Rayner's would have switched to the same plant.

[helene.date_prose, north_cove.products_on_event_date, north_cove.labelers_on_event_date, rocky.tornado, rocky.products_on_event, rocky.labelers_on_event, rocky.omidria_verdict]

## 3. A live check (/ , the search box, then /app/)

Here we type a drug ourselves. The check runs in this browser tab, on Relate compiled to WebAssembly, with no server and no key.

## 4. The path and the hash (/case/ or /app/, Explore this)

Every answer comes with its path: the product, the label in force that day, the plant it names, and who registered it. And a hash of the rows, so anyone can rerun it and compare.

## 5. The eval, told straight (/eval/)

I tested whether this helps an AI agent. One model answered 90 frozen questions three ways. A code sandbox got 84 right, Relate's MCP server with free-form Cypher 82, and my typed tools 73. The MCP agent tied the sandbox. The sandbox beat my typed tools, mostly on store-wide counts. [v2 sentence goes here once the v2 numbers are recounted and registered.]

[eval.C.of, eval.D.of, eval.E.of; the v2 entries]

## 6. Try it

The repo has the store, every run and every source. Open the page, or run make demo.

## Notes for the final version
- Spoken words now: about 270 without the v2 sentence. When v2 goes in, cut section 4 to its first sentence to stay near 280.
- Section 3 names no drug, because the judge picks one on screen. If qa's shot types a specific drug, name that drug and register its result.
- "One plant makes 243 products for 28 labelers" is Gland Pharma, DUNS 918601238. Say the name only if the shot shows it.
- Do not say "nearly 90%" or round any number; read them as registered.
