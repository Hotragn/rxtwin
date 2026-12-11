# Site copy (research)

<!-- Owner: research. For ui (story, /docs/, /eval/, /judges/) and app (/app/). Every line follows docs/STYLE.md and is checked: `python -m docs.style` and `python -m docs.numbers --check --strict` both read this file. Paste the text as it is; if a page needs a change, change it here first or tell research, so the checks stay true. -->

## /app/: replacements for the current copy (web/app/index.html as of commit b10a7c8)

Each line: the current text, then the replacement, then why.

- Intro. Now: "Every answer here comes from typed Relate queries over FDA labels, the factories they name and the FDA registrants." Write: "Every answer here comes from fixed Cypher queries on one Relate graph of FDA labels, the plants they name and FDA's registration list." Why: STYLE (plant, FDA's registration list); "typed Relate queries" is unclear.
- Check a backup. Now: "The check compares the factories named by the labels in force on the date you choose." Write: "The check compares the plants named by the labels in force on the date you choose."
- Plants you can't lose. Now: "Drugs where every label that names a factory names the same one. If that plant stops, every labeler selling the drug stops with it, whatever the brand on the box." Write: "Drugs where every label in force that names a plant names the same one. If that plant stops, every product whose label names it stops too. Products whose label names no plant are counted apart, because the label does not say where they come from." Why: the tool counts those products separately (`products_no_factory`), so "every labeler selling the drug" says more than the data does; STYLE (brand).
- Take a plant offline. Now: "Mark a factory as down. The page opens a transaction in the graph, adds the outage, reruns the checks, shows what broke, then rolls the transaction back and proves the graph is unchanged." Write: "Mark a plant as down. The page opens a transaction in the graph, adds the outage, reruns the checks and shows what breaks. Then it rolls the transaction back and runs the checks again, so you can see the outage is gone." Why: `whatIf` in web/wasm/tools.js reruns the probes after `rollback()`; it does not compare the whole graph, so "proves the graph is unchanged" claims more than the code checks. If app adds a node and relationship count before and after, the old sentence can say "and checks that the graph has the same nodes and relationships as before".
- Product lookup. Now: "...and the factories each one named." Write: "...and the plants each one named."
- Footer. Now: "A label names the factory that makes the finished product. It rarely names where the active ingredient comes from, so the tools do not judge that. Labels that name no factory come back as UNKNOWN, with the reason." Write: "A label names the plant that makes the finished product. It rarely names where the active ingredient comes from, so the tools do not judge that. Labels that name no plant come back as `UNKNOWN`, with the reason." (Put `UNKNOWN` in `<code>`.)

## /docs/: how it works

### What RxTwin is for

When a drug plant goes down, the buyer looks for the same drug from a different company. RxTwin checks whether that backup is made in the same plant. It reads FDA labels, the plants they name and FDA's registration list as one Relate graph, and answers with a verdict and the path behind it.

### The graph

The graph is one Relate 1.6.0 file, `store/rxtwin.rl`, built from public data: the openFDA NDC directory, every in-scope label on DailyMed with its version history, FDA's registration list and NLM RxClass. It holds 11,860 nodes and 38,303 relationships.

- A **product** is one NDC. Its **labeler** is the company on the label. Its **drug** is its active ingredients plus a form class.
- A **plant** is a place a label names, by DUNS number. FDA's registration list gives each DUNS an address and a **registrant**, the firm that registered it.
- A `MADE_AT` edge says that one version of one label names that plant as making that product. It carries the set id, the version, and the dates that version was in force. This is what lets every question be asked as of a date.
- An **event** is a plant loss: Hurricane Helene at Baxter's North Cove plant, and the tornado at Pfizer's Hospira plant in Rocky Mount.
- `SUBSTITUTE` joins two single-ingredient injectable drugs in the same ATC level 4 class. It is a therapeutic class, not a switch.

The full schema, with every property and the counts, is in docs/schema.md.

### How a question is answered

- The buyer, or the buyer's agent, asks one of nine tools, for example `check_backup` with two products and a date.
- The tool is a fixed Cypher template from `rxtwin/templates.json`. The same template runs in Python, behind the MCP server, and in this browser tab.
- The template finds the label in force on that date for each product, follows each `MADE_AT` edge to its plant and each plant to its registrant, and computes the verdict.
- The answer carries the verdict, the path behind it, the template id and a SHA-256 hash of the rows. Run the same call anywhere and the hash matches.

The model never decides a verdict. An agent can also write its own read-only Cypher through Relate's MCP server, behind a gate that asks Relate's classify what the statement would do and refuses anything but a read.

### Verdicts

- `SAME_PLANT`: both labels name the same plant. If one goes down, so does the other.
- `SAME_REGISTRANT`: different plants, registered to the same firm.
- `NO_SHARED_SOURCE`: both labels name a plant, and they share neither a plant nor a registrant.
- `UNKNOWN`: a label names no plant. RxTwin does not guess.
- `NOT_FOUND`: the product or the event is not in the store.

### The Relate features it uses

- **One file.** The committed store is the exact graph we used. Open it with `relate --database store/rxtwin.rl --read-only`, or serve it with `relate serve --read-only --mcp stdio`.
- **Typed import.** `relate import --graph-type` keeps DUNS numbers as 9-digit text and stops the build on a mistyped value or a duplicate key.
- **Dated edges and shortest paths.** `nearest_independent_source` is an `ALL SHORTEST` search with the date filter on `MADE_AT` inside the pattern, so it is applied during the search.
- **Classify.** Relate says whether a statement reads or writes before it runs. The free-form Cypher gate and the console in the workspace use it.
- **Relate in WebAssembly.** This site runs the same templates in your tab, and takes a plant offline inside a transaction that it rolls back.
- **One behaviour we found.** In Relate 1.6.0, a node predicate that holds a subquery with its own `WHERE` is applied after `ALL SHORTEST` picks its paths, not during the search. The templates avoid it with a plain list check. The repro is in `docs/upstream/`.

docs/relate.md shows each feature with its command, its output and its timings.

### Limits

Use the "Limits" section of README.md as it stands. It is the checked text (docs/claims.md, docs/numbers.json).

### Sources

Every outside page we quote is in docs/sources.md, with its URL, the exact quote and a SHA-256 of the file we read. `research/recheck.py` fetches each one again and checks the quotes. Every data source, with its fetch times and licence notes, is in data/SOURCES.md.

## /eval/: three agents, one question set

### Before the results

We asked one model the same questions three ways, and graded the answers with a script.

- **Code sandbox:** Python with pandas and DuckDB over the same data as plain tables.
- **Relate MCP with free-form Cypher:** Relate's own MCP server, with Relate's Cypher guide, writing its own read-only queries.
- **Typed tools:** the nine RxTwin tools, each a fixed Cypher template.

The 90 test questions, their answer keys, the prompts, the tools and the scoring were fixed and hashed before the first test run (eval/PREREGISTRATION.md). Each key was computed twice, once in Python and once in Cypher, and kept only when both agreed. Every change after the freeze is listed with its time and reason in eval/AMENDMENTS.md.

The keys come from our own graph. So the eval measures whether an agent reads the graph correctly, not whether the graph is right about the world. The README's Limits section says more.

<!-- TODO ml: 3.2 Results, from docs/results.md: the model and provider, how many of the 90 questions finished on all three agents, accuracy with intervals per agent, confidently wrong, and the pattern where the code sandbox was expected to win. Ties and losses in the same voice as wins. Research registers every number before it goes on the page. -->
