# Test hooks for the judge's minute

tests/e2e/test_judge_minute.py drives the site the way the brief's "judge's minute" describes (team/briefs/site.md). It finds things by `data-qa` attributes, not by class names or copy, so design and wording can change without breaking it. Please add these hooks as you build. If a hook does not fit your design, write to qa (team/out/qa.md, Requests) and I will change the test.

Any element may carry a hook; hooks never change how anything looks.

## Every result card (story page and app)
| Hook | On | What the test reads |
|---|---|---|
| `data-qa="result"` | the element holding one tool result | container for the hooks below |
| `data-qa="verdict"` with `data-verdict="SAME_PLANT"` (or the verdict code) | the verdict stamp | the verdict code |
| `data-qa="rows-sha256"` with `data-hash="<64 hex>"` | the hash badge | the full hash (the visible text can stay short) |
| `data-qa="tool-call"` with `data-tool="<tool>"` and `data-args='<JSON of the args sent>'` | anywhere in the card | the call, so the test can run the same call in Python and compare hashes |
| `data-qa="how"` | the "How this was answered" panel (a `<details>` is fine) | must contain the hooks below |
| `data-qa="cypher"` | the template text | non-empty, contains `MATCH` |
| `data-qa="relate-command"` | the copyable `relate query --database store/rxtwin.rl ...` text | the test runs it in a terminal and compares the rows |
| `data-qa="mcp-call"` | the copyable MCP call | present |

## First screen (`/`)
- The Fenwal result above carries the hooks, so the test can check SAME_PLANT and the hash without a click.
- `data-qa="engine"` with `data-mode="live" | "recorded" | "sample" | "error"` on the engine strip, so the test knows when the live answer has replaced the recorded one.

## Presets and "Check your own" (`/` and `/app/`)
| Hook | On |
|---|---|
| `data-qa="preset"` with `data-preset="fenwal-helene" | "arteriocyte-terumo" | "rocky-mount"` | each of the three preset buttons |
| `data-qa="own-input"` | the product search box |
| `data-qa="own-option"` with `data-ndc="<ndc>"` | each autocomplete option |
| `data-qa="own-run"` | the button that runs the check (if there is one) |

## Graph explorer (`/app/`)
| Hook | On |
|---|---|
| `data-qa="explorer"` | the explorer root |
| `data-qa="node"` with `data-key="<business key>"` (for example `P0942-0641`, `S059140764`) and `data-label="Product"` | each drawn node (an SVG `<g>` is fine) |
| `data-qa="edge"` with `data-type="MADE_AT"`, `data-setid`, `data-version`, `data-from`, `data-to` | each drawn edge |
| `data-qa="node-props"` | the panel showing the selected node's properties |
| `data-qa="expand"` | the control that expands the selected node's neighbours |
| `data-qa="as-of"` | the date control (range or date input); the test sets it and dispatches `input` and `change` |

The test checks: clicking a node shows its properties; expand adds nodes; at 2025-11-25 the Fenwal path has a MADE_AT edge with `data-setid` ab19b011... and `data-version="6"`, and at 2025-11-26 the same set id shows `data-version="7"`.

## App tabs (`/app/`)
`data-qa="tab"` with `data-tab="check" | "list" | "plants" | "offline" | "lookup" | "cypher"` on each rail tab (app, 93c0d84). The test opens `check` before the explorer and `cypher` before the console.

## Cypher console (`/app/`)
| Hook | On |
|---|---|
| `data-qa="cypher-input"` | the textarea |
| `data-qa="cypher-run"` | the run button |
| `data-qa="cypher-example"` | each of the five example buttons |
| `data-qa="cypher-out"` with `data-refused="true"` and `data-query-type="w"` on a refusal | the output |

## Pages
The test opens `/`, `/app/`, `/eval/`, `/docs/`, `/judges/` (each as `<path>/index.html` under web/), at 1440 and 390 px, and checks: no console errors, no failed requests, no axe violations, no page-level horizontal scroll.
