# RxTwin design system

How the site's pages are built. The look itself (wordmark, palette, type, custom elements, and why) is in `web/IDENTITY.md`. This file covers the parts a page is made of and the rules for using them. If a page needs something that isn't here, add it to `web/css/site.css` and to this file. Don't write a one-off.

## Files

| File | Holds |
|---|---|
| `css/tokens.css` | Every value: colours, fonts, type scale, spacing, motion. Nothing else. |
| `css/site.css` | Components and page layout, shared by every page. |
| `css/app.css` | Layout for `/app/` only (the tool rail, the panels, the explorer). Components live in site.css. |
| `js/ui.js` | DOM helpers and shared components: `h()`, verdict stamps, hash badges, row tables, result bodies. |
| `js/answer.js` | "How this was answered", the panel under every result. |
| `js/presets.js` | The three preset checks and the result card used on `/`. |
| `js/path-diagram.js`, `js/marks.js` | The path diagram and the pen marks. |

No build step and no framework. Pages are plain HTML with ES modules, so `python -m http.server` in `web/` serves the whole site.

## Tokens

- **Colour.** Use the role names (`--ink`, `--ink-2`, `--ink-3`, `--paper`, `--card`, `--rule`, `--red`, `--green-ink`, `--amber`), never hex values in components. Pen red (`--red`) marks the one thing that matters on a screen: the plant line, the `SAME_PLANT` verdict, the chosen preset. Two red things on one screen is one too many unless they are the same fact. `tests/web/test_contrast.py` checks every text pair against WCAG AA.
- **Type.** Two families: Public Sans for reading, IBM Plex Mono for anything a machine wrote (NDCs, DUNS numbers, set ids, hashes, tool names, Cypher). The scale runs `--t-xs` to `--t-3xl`; don't set a font size outside it. Body text stops at `--measure` (64 characters).
- **Space.** `--s-1` to `--s-8` on a 4 px grid. Sections are separated by `--s-7` or more. Inside a card, use `--s-3` to `--s-4`.
- **Motion.** `--ease-pen` and `--dur-draw` for pen marks, `--dur-stamp` for the verdict stamp, `--dur-reveal` for a path drawn edge by edge, `--dur-ui` for hover and focus.

## Components

- **Verdict stamp** (`verdictChip` in ui.js). The answer to a check. Large in a result's header, small in tables. It always carries the code (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`) plus one plain sentence next to it saying what it means for a buyer.
- **Hash badge** (`hashBadge`). Says where an answer came from and whether the page's own hash of the rows agrees: "Ran live in your browser in 15 ms", or "Re-ran live in your browser: hash matches" when there is a recording to compare with. A recorded answer says it is recorded until the live one replaces it.
- **Path diagram** (`pathFigure`). The path the graph returned, as boxes and dated edges. Shown for every check that returns one.
- **Result card** (`resultCard` in presets.js, the bench card in bench.js). Title, hash badge, verdict, path or rows, then "How this was answered". Every card carries qa's hooks (`data-qa="result"`, `verdict`, `rows-sha256`, `tool-call`; see `tests/e2e/HOOKS.md`). Hooks never change how anything looks.
- **How this was answered** (`howAnswered` in answer.js). A closed `<details>` under every result: tool, template id, arguments, rows, rows_sha256, where it ran, then copy blocks for the Cypher template, the terminal command, the `relate query` command (when the engine reports the bound parameters) and the MCP call. A judge can paste any of them and get the same hash.
- **Preset button** (`.preset`). A large button that runs one real check: a bold title, one sentence on what it asks, the tool name in mono. `aria-pressed` marks the one whose answer is showing.
- **Section gauge** (`.gauge`). The label's printed gauge marks, used as section numbers, in order of appearance.
- **Story card** (`.story-card`) and **fact list** (`.fact-list`). Short numbered steps of the case, each with a live result inside.

## Rules

- **Every answer shown is live or says it isn't.** A recorded answer is labelled as recorded. Sample mode (`?engine=sample`) puts a banner on every screen. No hash badge claims a match it didn't check.
- **No number is typed into a page.** Counts, dates and hashes come from a tool result in the tab, or from `docs/numbers.json` where research registered them.
- **Motion has a job.** It draws the pen mark, stamps the verdict, reveals the path edge by edge, or scrubs a date. Nothing moves for decoration. Under `prefers-reduced-motion: reduce`, every animation shows its end state at once. Smooth scrolling (Lenis) is off then too, and anchors and keyboard scrolling always work.
- **Keyboard and screen reader first.** Every control is a real `<button>`, `<a>`, `<input>` or `<details>`. Focus rings are 3 px and never removed. The path diagram has a sentence version for screen readers.
- **Fast first screen.** The label image and Public Sans are preloaded. The recorded answer shows before the engine loads. The 6.8 MB graph loads in a worker, with progress shown in the engine strip.
- **No CDN, no trackers, no remote fonts.** Everything the page needs is in `web/`.
- **Copy.** Follow `docs/STYLE.md`: plain sentences, the plant named by DUNS, dates in full, no em or en dashes. Research checks every line in `docs/site_copy.md`.
- **Responsive.** Every page works at 390 px with no sideways scroll. Grids fall to one column, and the path diagram turns vertical.

## Component libraries (Friday redesign)

Hotragn asked us to use an established library where it helps. On the site pages it doesn't yet: the controls on `/` are one search field, buttons, links and the native `<details>` disclosure, and `<dialog>` covers the one drawer on /case/. Open Props would duplicate `css/tokens.css`, and a web component library would add a runtime for controls the browser already provides, each with its own keyboard and screen reader behaviour. If /app/ vendors one (for example Web Awesome for its segmented control), it goes in `web/vendor/<name>/` with the version pinned, its licence beside it and a line in THIRD_PARTY_NOTICES.md, the way Lenis is vendored.

## The story page, `/` (Friday redesign)

Four screens, separated by space (`--section`, 64 px on phones to 128 px on desktop), not by rules:
1. The problem at scale: the display line, one sentence, the idea drawn once, and four numbers from `web/data/scale.json`, computed again in the tab with `shared_plant_scale`.
2. Two disruptions with equal weight: North Cove and Rocky Mount, each a raised card with the labels naming the plant that day and one buyer's check (verdict, one sentence, one path).
3. One search box for any drug, NDC or plant DUNS, with the three presets as chips.
4. How it works in three steps, the results from `results.json`, and three links for judges.

Proof stays on demand: every hash, template id and command sits behind "How this was answered". The long worked example (the label close-up, the agent run, the buyer tools, Rocky Mount in detail) is on `/case/`, unchanged, driven by `js/main.js`.
