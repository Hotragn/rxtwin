# RxTwin demo video: narration

Draft by research, Fri Dec 11, 19:10 ET, shaped on the five moments in team/briefs/video.md (one per judging criterion). Final after the v2 recount (about 19:40): only the bracketed v2 sentence is missing. Read at a calm pace. The registry ids at the end of each part are not read aloud. Every number is checked against docs/numbers.json. Voice: "I" for what Hotragn did; no adjectives about the product.

## Opening, the problem (/ , the scale numbers computing live with their hash)

When a drug runs short, a hospital buyer picks a backup from a different company. A different company can still mean the same plant. I built RxTwin to check that, on one Relate graph of FDA labels and FDA's registration list. This page counts it live: 4,229 of 4,743 products are made at a plant that also makes products for another labeler. Of 57 drugs in shortage, 23 have two labelers sharing a plant.

ids: scale.products_sharing_a_plant, scale.products_naming_a_plant, scale.shortage_drugs, scale.shortage_drugs_shared_plant

## 1. Relate and connected context (/app/, the Fenwal answer, then Copy relate command in a terminal)

Hurricane Helene flooded Baxter's North Cove plant on September 26, 2024. Fenwal's ACD-A carries another company's name, but its label named that plant. I run the same query with the relate command line. Same rows, same row hash as Relate WebAssembly in the tab.

ids: helene.date_prose, fenwal.verdict

## 2. Creativity (Explore this, Next label change, then Take a plant offline)

Each edge carries the dates its label was in force. At the next label change the path redraws: version 6 to version 7 of the 1000 mL label. Then I take the plant offline inside a transaction, see what breaks, and roll it back.

ids: label.event_version, label.current_version, label.size_1000ml

## 3. Usefulness (Whole list, Pfizer's Rocky Mount letter, the tornado date)

A tornado hit Pfizer's Rocky Mount plant on July 19, 2023. I paste Pfizer's letter, 14 products, and check them in one step against that day. 12 name Rocky Mount. The other 2 are not in my data.

ids: rocky.tornado, pfizer.letter_listed, pfizer.letter_in_graph, pfizer.letter_not_in_store

## 4. Functionality (an agent answer over MCP, the recorded run, with its path)

An agent asks the same tools over MCP. In this recorded run it made 9 calls and chose Terumo BCT's ACD-A, which shares no plant with North Cove. Each call replays against the store.

ids: tape.typed.calls, tape.typed.answer_ndc

## 5. Documentation and reproducibility (make numbers passing; the pre-registration commit beside the results)

make numbers recomputes every number shown here. I froze the questions and the scoring rule in commit 3b0af13 before any run. One model answered 90 questions three ways: a code sandbox got 84 right, Relate MCP 82, my typed tools 73. MCP tied the sandbox, and the sandbox beat my tools. [v2, about 25 words: on 42 new questions, ...]

ids: eval.freeze_commit, eval.C.of, eval.D.of, eval.E.of, the v2 entries

## Close (/ , the repo link)

The store, every run and every source are in the repo.

## Notes
- About 290 spoken words with the v2 sentence. If the cut runs long, drop "Each edge carries the dates its label was in force." and "Each call replays against the store."
- "Version 6 to version 7" is what the shot shows. The date of the change (November 26, 2025) is registered (label.v7_published_prose) if the shot holds on it.
- "Shares no plant with North Cove": the verdict is `NO_SHARED_SOURCE` (no shared plant and no shared registrant). The shorter wording is true.
- Moment 2 names no count of broken products, because the shot picks the plant. If qa's shot fixes the plant, register its count and say it.
- Do not round or restate numbers ("nearly 90%"). Read them as registered.
