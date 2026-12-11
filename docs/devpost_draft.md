# RxTwin: Devpost story (draft)

<!-- Draft by research, Thu Dec 10. Not posted anywhere. Every fact is a checked row in docs/claims.md or an entry in docs/numbers.json; `make numbers` checks the numbers in this file. Store numbers are from store v2 and change with store v2. Eval numbers stay TODO until ml publishes. -->

**Different company. Same plant.**

## Inspiration

In late September 2024, Hurricane Helene flooded Baxter's North Cove plant in Marion, North Carolina. In Baxter's words, "Opened in 1972, North Cove is Baxter's largest manufacturing facility". A hospital buyer whose supplier goes down does the obvious thing: buy the same drug from a different company.

Fenwal sells ACD-A (NDC 0942-0641), an anticoagulant solution for apheresis machines. On the Helene date, the printed label on Fenwal's 1000 mL bag read "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA". That names the company, not the plant. The label's structured data named the plant: DUNS 059140764, which FDA's registration list puts at 65 Pitts Station Rd, Marion, North Carolina. On October 18, 2024, Fresenius Kabi Canada told its customers that its ACD-A "is manufactured at the Baxter North Cove facility located in Marion, NC", with an estimated stockout date of October 21.

Fenwal was Baxter's blood business until 2007, and Fresenius Kabi has owned it since 2012. So the link is not a secret. The question is whether a buyer, or the buyer's AI agent, can see it at the moment they pick a backup. We built RxTwin to answer that question.

## What it does

RxTwin checks whether a backup drug comes from the same factory as the one that just went down. It reads FDA labels, the factories they name and FDA's registration list as one Relate graph. A buyer's AI agent calls typed tools, and each answer comes back with a verdict and the path that proves it:

- `SAME_PLANT`: the two labels name the same factory.
- `SAME_REGISTRANT`: different factories, registered to the same firm.
- `NO_SHARED_SOURCE`: both labels name a factory, and they share neither a factory nor a registrant.
- `UNKNOWN`: a label names no factory. RxTwin does not guess.

Asked about Fenwal's ACD-A against Hurricane Helene, RxTwin answers `SAME_PLANT` for 2024-09-26 and shows the path from the product, through the factory edge of the label in force that day, to the plant the event hit. Fenwal is not alone: on that date, the labels in force for 93 products from 4 labelers named North Cove as their factory.

The verdict comes from fixed Cypher, never from the model. Each answer carries a hash of its rows, so anyone can run it again and compare.

The judge page runs the same tools in the browser tab on Relate compiled to WebAssembly, with no key and no server. A buyer can check a backup list, see drugs where every label that names a factory names the same one, and take a plant offline: the page opens a transaction, adds the outage, reruns the checks, shows what broke, and rolls the transaction back.

A second case shows the same pattern without an ownership tie. Arteriocyte's ACD-A (43203-852) and Terumo BCT's own ACD-A (14537-820) are sold by two companies, and both labels name Terumo BCT's plant, DUNS 233649834.

## How we built it

- **Data.** The openFDA NDC file (last updated Dec 9, 2026) sets the scope: prescription injectables, extracorporeal solutions such as ACD-A, and irrigation solutions. The establishment list in each DailyMed label gives the factory for each product, and DailyMed's version history dates it. FDA's registration list gives each DUNS an address and a registered firm.
- **The graph.** One Relate 1.6.0 store in one file, `store/rxtwin.rl`: Labeler, Product, Drug, Site, Registrant, Event and Source nodes. Each `MADE_AT` edge carries the set id, the label version and the dates that version was in force, so a question can be asked as of any date. `relate import --graph-type` keeps DUNS numbers as 9-digit text and refuses duplicate keys.
- **The tools.** Every query lives in one file, `rxtwin/templates.json`, and the Python tools, the MCP server and the browser all run those templates. `nearest_independent_source` is an `ALL SHORTEST` path search with the dated `MADE_AT` predicate inside the pattern, so it walks to the nearest product whose label in force names a factory outside the outage.
- **Agent access.** The typed tools are an MCP server (`python -m rxtwin serve-mcp`). Relate's own MCP server (`relate serve --read-only --mcp stdio`) gives an agent free-form Cypher. Our gate classifies every statement with Relate's `classify` and runs only reads. The tests feed it CREATE, MERGE, FOREACH, LOAD CSV, a writing CALL subquery and DROP, and all are refused.
- **The browser.** The same templates run in a module worker on `@relate/relate-wasm` 1.6.0. On the committed store, the tests run the same tool calls in Python, in Node and in headless Chrome and compare the rows and their hashes.
- **Checking ourselves.** Every outside fact in the README is in `docs/sources.md` with its URL, the exact quote and a SHA-256 of the file. `research/recheck.py` fetches each source again and checks the quotes. `make numbers` recomputes every number we print from the store, the data files or its quoted source, and fails if a page or this text no longer matches.

## Challenges we ran into

- **Two bags, one NDC.** NDC 0942-0641 covers a 1000 mL bag and a 500 mL bag, each with its own label. On the Helene date, the 1000 mL label printed the Deerfield address and the 500 mL label printed the Marion address. Both name DUNS 059140764 in their structured data. We now say which bag every time.
- **A shortest-path predicate in Relate 1.6.0.** Inside a shortest-path pattern, a node predicate that holds a subquery with its own `WHERE` is applied after `ALL SHORTEST` has picked its paths, not during the search as the docs' path selector table says. The search returned nothing instead of the next nearest product. Our templates now work out the blocked products first and test them with a plain list check, which Relate applies during the search. A test pins both behaviours, and `docs/upstream/` has a 25-line repro and a draft issue.
- **Which date is a label's date.** Version 7 of the 1000 mL label has an effective date of Nov 25, 2025 in the label file, DailyMed published it on Nov 26, 2025, and its own print reads "LABEL ISSUE DATE 07/2023". The store dates each version from DailyMed's published date, and the page shows both dates.

## Accomplishments that we're proud of

- The answer to the opening question is a path a judge can rerun three ways: `make demo` in Python, the MCP server from an agent, and the page in a browser tab. All three return the same row hash.
- Every quote we rely on was fetched, hashed and checked word for word, and the checks run again with one command.
- We measured the gaps and wrote them down: on store v2, 4,080 of 8,809 in-scope injectable products (46.3%) have a current label that names no manufacturing site.

## What we learned

- The label already tells you the plant, but in its structured data, not always in its print.
- Many labels do not tell you at all. Of the 8,809 injectable products with a current label, 979 name a site that packs or labels the product but none that makes it.
- One shared factory is enough for `SAME_PLANT`. 602 of the 4,729 products that name a factory name more than one, and a label does not say how supply splits between them.

## Three agents, one question set

<!-- TODO ml: results of the frozen eval (code sandbox, free-form Cypher, typed tools): model, number of questions, accuracy, pass^3, confidently wrong. Publish whatever it shows. -->

## What's next

<!-- CTO: these are plans, not facts. Keep only the ones the team stands behind. -->

- Count the sites that make the active ingredient (the label's "API manufacture" operation), which the verdicts leave out today.
- Treat "positron emission tomography drug production" as a factory for PET drugs. The current rule leaves 53 of them `UNKNOWN`.
- Rebuild the store from each new openFDA and DailyMed release, so a buyer's check uses that week's labels.

## Credits

ProPublica's Rx Inspector matched more than 39,250 generic drug products to a manufacturing facility, using FDA's registration list, which carries an FDA establishment identifier and a DUNS number for each site. Galdin (2023, "Resilience of Global Supply Chains and Generic Drug Shortages", Princeton job market paper, no DOI) mapped injectables to plants and shortages. Gallery entry #131 Same Batch walks the same upstream-source path pattern on FDA data. #97 No Substitute asks whether a substitute exists; RxTwin asks which plant it shares. That the same plant sits behind different brands is not our discovery. What RxTwin adds is the check, run by an agent at the moment a buyer picks a backup, with the evidence attached.

## Built with

Relate 1.6.0 (CLI, `relate-db` for Python, `@relate/relate-wasm` in the browser), Cypher, Model Context Protocol, Python, pandas and DuckDB (the code-sandbox agent in the eval), plain HTML, CSS and JavaScript modules, openFDA, DailyMed, FDA's drug establishment registration list, NLM RxClass. The code, tests and write-up were built with Claude Code. <!-- TODO ml: models used in the eval. -->
