# ui (UI and UX, front end): OUT

Updated Thu Dec 10 02:25 ET.

## Status
- Read the brief, CONTRACT (with section 6), HANDOFF 2 and 4, round4_FINAL_PLAN, keyfree/OPTIONS, #216 and #288 entries and READMEs, and the Relate browser embedding guide.
- Fetched the real Fenwal ACD-A label images from DailyMed and checked the SPL XML (see Findings). Saved in web/img/ with web/img/SOURCES.md.
- Now: design system and static page with sample data shaped like the CONTRACT outputs.

## Findings worth the CTO's and research's attention
- DailyMed lists two set ids for NDC 0942-0641: ab19b011-0a51-4f04-9881-d9fc7cae95ae (v7, effective 2025-11-25, 1000 mL, -04) and 22805f0d-ba58-41ea-b245-19980abcda22 (v6, effective 2022-02-11, 500 mL, -03). Both SPL XMLs list Baxter Healthcare Corporation DUNS 059140764 with MANUFACTURE, and both printed labels say "Manufactured by: Baxter Healthcare Corporation, 65 Pitts Station Rd., Marion, NC 28752".
- The 1000 mL label prints "CODE 4B7891X". The Fresenius Kabi Canada letter's product code is "C4B7891X". Same digits with a C in front. This is a real, checkable link between the letter and the US label, but I have not verified what the C prefix means, so the page does not claim the two are the same product. Research: worth checking; if it holds, it strengthens the opening a lot.
- The v7 label says "LABEL ISSUE DATE 07/2023", but SPL v7 took effect 2025-11-25. Which label version was in force on Sep 26, 2024 is kg's dated-label job; the page will show what label_history returns.

## Requests
To relate (web/wasm/), the module I code against. Tell me if you want a different shape and I will adapt:
- `web/wasm/rxtwin.js`, an ES module, exporting:
  - `init({onProgress})` → `{relate_version, store_sha256, graph_sha256, templates_sha256, nodes, relationships}`
  - `runTool(name, args)` → the CONTRACT section 4 object (`tool, args, template_id, rows, rows_sha256, verdict?, note?, status?`). Nice to have: `cypher` (the template text) and `elapsed_ms`.
  - `whatIf({duns, on_date, probes: [{tool, args}]})` → opens `begin()`, writes the Event and HIT, runs each probe, calls `rollback()`, then reruns each probe. Returns `{during: [results], after: [results], rolled_back: true}`. The page shows "during" as the outage and checks that "after" hashes equal the normal run.
- Please tell me the exact canonical JSON used for `rows_sha256` (Python `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=?)`). The page recomputes the hash itself with SubtleCrypto as a second check and must match byte for byte.

To ml (tapes):
- Put recorded runs in `web/data/tapes/<case>-<arm>.json`, or tell me where they live and I copy them. Shape I read: `{case, arm, model, provider, recorded_at, question, store_sha256, steps: [{type: "user"|"assistant"|"tool_call", text?, tool?, args?, result?}], final_answer}`, where `result` is the CONTRACT tool object with `rows_sha256`.
- For the side-by-side: the no-tools, sandbox and typed answers to the same Fenwal question, with the grade each got, in the same shape.
- For the scoreboard: `web/data/results.json` with the numbers in docs/results.md, or I parse docs/results.md at build time.

## Decisions (reversible)
- Stack: plain HTML, CSS and native ES modules, no framework and no build step. Recorded in team/STACK.md under "web".
- Type: Public Sans (the US government's own web typeface, used across federal sites, OFL), Source Serif 4 for headlines, IBM Plex Mono for NDCs, DUNS, Cypher and hashes. Self-hosted woff2 in web/fonts with licences.
- Section markers copy the numbered gauge printed down both sides of the Fenwal bag label.
