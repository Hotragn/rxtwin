# RxTwin writing sheet

Every session follows this for the README, docs, page and app copy, the Devpost text and the judges page. One word per thing, plain sentences, no praise. Let the product and the results speak. `python -m docs.style` checks what a script can see (dashes, banned words, the spellings below); the rest is on the writer.

## One word per thing

| Thing | Write | Do not write | Notes |
|---|---|---|---|
| The physical place a product is made | **plant** | factory, facility, manufacturing site | `MADE_AT`: "the plant the label names as making it". A label can also list plants that only pack, label or test. |
| The `Site` node, its fields, tool output | `Site`, `site_duns` | | Code font only. In prose it is a plant. |
| What the label file lists | "the plants the label lists" | establishment list | "establishment" only when quoting the label or FDA. |
| FDA's registration file (DECRS) | FDA's registration list | DECRS, the registry | DECRS only in docs/sources.md, data/SOURCES.md and code. |
| The firm that registered a plant | registrant | owner, parent company | We do not know ownership. Say only what the registration list says. |
| Two firms whose links we did not check | two labelers, two companies | "no ownership tie", "no ownership", "unrelated" | We never checked who owns whom. `python -m docs.style` flags "ownership tie" and "no ownership". |
| The company on the label | labeler | brand, manufacturer, vendor | |
| One NDC product code | product | SKU, item | "product 0942-0641", NDC as openFDA writes it. |
| Ingredients plus form class (`Drug`) | drug | medicine, medication | |
| A label document and its edits | label, **set id**, **version** | setid, set ID, SPL id, v6 | "version 6 of set id ab19b011". `v6` only in tool output and code. |
| The version valid on a date | **the label in force** on that date | current label, latest label, active label | Today: "the label in force today". |
| The person we help | **the buyer** | user, customer, purchaser, procurement | The hospital pharmacy buyer. |
| Their AI agent | **the buyer's agent** | the AI, the bot, the assistant | |
| What they consider buying instead | backup | alternative, replacement | "substitute" means only the `SUBSTITUTE` edge (an ATC level 4 class). |
| A plant loss in the store (`Event`) | event; in prose "the hurricane", "the tornado" | incident, disaster | Hurricane Helene, the Rocky Mount tornado. |
| The answer | verdict, in code font: `SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`, `NOT_FOUND`; `FOUND`, `NONE_FOUND` | Same Plant, same-plant | Always code font in Markdown and HTML (`<code>`). |
| The evidence | path; row hash (`rows_sha256`) | proof, receipt, chain | "the path behind the verdict". |
| The Relate file | the store (`store/rxtwin.rl`) | the database, the DB | "the graph" for what is in it. "store v2" for this build. |
| The three agents in the eval | **code sandbox**, **Relate MCP with free-form Cypher** (short: Relate MCP), **typed tools** | arm C/D/E alone, baseline, our agent | Letters only in eval tables, after the names. Same model, same questions. |
| Our product | **RxTwin** | Rx Twin, RXTwin, rxtwin (except code) | |
| The database | Relate, Relate 1.6.0 | RelateDB, Relate DB | Relate in the browser: "Relate in WebAssembly"; `@relate/relate-wasm` for the package. |
| Model Context Protocol | MCP | | Spell it out once per page. |

Places and companies: Baxter's North Cove plant in Marion, North Carolina. Pfizer's Hospira plant in Rocky Mount, North Carolina. Fenwal, Fresenius Kabi, Terumo BCT, Arteriocyte, Citra Labs. openFDA, DailyMed, NLM RxClass, Neo4j.

## Dates, numbers, codes

- **Dates in prose:** month spelled out, no ordinal: September 26, 2024. Month and year: January 2024.
- **Dates in tables, tool output, the date slider and code:** ISO, 2024-09-26.
- Do not write "Sep 26" or "9/26/24" in prose. Times (ET) belong in team files, not shipped copy.
- **Counts from the data:** digits with a thousands comma: 8,809; 4,080 of 8,809. Every one is registered in docs/numbers.json (`make numbers`).
- **Shares:** one decimal and a percent sign: 46.3%.
- **Small counts that are not data:** one to nine in words ("two bags", "three agents").
- **Codes as printed:** NDC 0942-0641, DUNS 059140764 (nine digits, leading zero kept), product code 4B7891X, 1000 mL. No comma in a code or a printed size.
- **Hashes:** in full in code blocks; in prose the first 12 hex digits: `6e3385fc6afc`.
- **Versions of software:** Relate 1.6.0, Python 3.10.

## Voice

- Short sentences. Say who did what: "RxTwin answers `UNKNOWN`", not "an `UNKNOWN` is returned".
- **I and we.** Hotragn builds RxTwin alone, so his own acts say "I": "I built RxTwin", "I chose Relate", "I ran the eval", "the rule I wrote before the run". "We" is only for an explanation the reader follows along with: "when we ask as of September 26, 2024, we see two labels". Quotes keep their own words, and Devpost's fixed section names ("How we built it") stay as Devpost writes them. When the actor is the product, name it: "RxTwin answers", "the tools return". `python -m docs.style --hints` lists each "we" with an author verb ("we built", "we ran") to look at. It is a hint, never a failure, because the checker cannot tell the two kinds of "we" apart.
- State results the same way whether they help us or not: ties, losses and failures in the same plain voice as wins.
- No praise of our own work and no promises. Describe what it does and show it.
- Headings in sentence case. No exclamation marks. No rhetorical questions in headings.
- No dashes: no em dash, no en dash, no other Unicode dash, and no `--` used as a dash in prose. Use a full stop, a comma, a colon or parentheses. A hyphen is fine inside a word (read-only, 9-digit) and in codes.
- Quotes from outside documents stay word for word, in quotation marks, with the source in docs/sources.md. The check skips quoted text.

## Banned words

Hype and self-praise: powerful, seamless, robust, cutting-edge, revolutionary, revolutionize, blazing, effortless, game-changing, game changer, unlock, leverage, "we're proud", "proud to", state-of-the-art, best-in-class, world-class, next-generation, groundbreaking, unparalleled, unmatched, supercharge, elevate, empower, innovative, lightning-fast, magical, stunning, incredible, amazing.

AI filler: delve, crucial, showcase, tapestry, synergy, holistic, streamline, "a testament to".

Also avoid, checked by hand: "simply", "just" (as in "just run"), "easily", "comprehensive", "novel", "harness" as a verb (the eval harness is fine), "landscape", "journey", "ensure" where "check" or "make sure" is plainer.

A proper name that contains a banned word (the gallery entry #288 UNLOCK) is allowed; the check has an allow list.
