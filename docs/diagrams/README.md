# README diagrams

`make_diagrams.py` draws the three SVGs the README uses:

| File | What it shows |
|---|---|
| `docs/img/architecture.svg` | Sources, ingest, `data/csv/`, `relate import --graph-type`, `store/rxtwin.rl`, then `rxtwin/templates.json` serving the Python CLI, the MCP server, the HTTP API and the browser |
| `docs/img/schema.svg` | The graph model in `docs/schema.md`: every node label, relationship type and property |
| `docs/img/fenwal-path.svg` | The opening answer as a path: Product 0942-0641, the MADE_AT edge from the 1000 mL bag's label (ab19b011 v6), Site DUNS 059140764, and the HIT from event helene-2024 |

Regenerate them with:

```
python3 docs/diagrams/make_diagrams.py
```

The script uses only the standard library. Each SVG is under 20 KB, has a title and a description for screen readers, and sits on its own label-stock panel, so it reads on GitHub's light and dark themes. The text is real SVG text set in Public Sans and IBM Plex Mono. GitHub shows an SVG as an image, which can't load web fonts, so each font stack ends in system fonts. I checked all three with the web fonts removed, on white and on #0d1117.

## Where the facts on fenwal-path.svg come from

The `FENWAL` values in the script were read from the store (store v2, sha256 starting 3ffcbf8762f60e0e):

```
relate query --database store/rxtwin.rl --read-only 'MATCH (l:Labeler)-[:LABELS]->(p:Product {id:"0942-0641"})-[m:MADE_AT]->(s:Site)-[:REGISTERED_BY]->(r:Registrant) OPTIONAL MATCH (e:Event {id:"helene-2024"})-[h:HIT]->(s) RETURN p.name, l.name, m.setid, m.version, m.from, m.to, s.duns, r.name, e.name, h.from ORDER BY m.setid, m.version'
```

It returns three rows, all for Site 059140764 (Baxter Healthcare Corporation), with HIT from 2024-09-26:

- 22805f0d v6, from 2022-02-14 (the 500 mL bag)
- ab19b011 v6, 2022-02-14 to 2025-11-26 (the 1000 mL bag, drawn in the diagram)
- ab19b011 v7, from 2025-11-26

The verdict and the hash come from the CLI:

```
python -m rxtwin --json check 0942-0641 --against-event helene-2024
```

It returns SAME_PLANT with 2 rows and rows_sha256 6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204. That's the same hash `make demo` prints and the browser shows. The dates are DailyMed published dates. The SPL effective dates are three days earlier for v6 (2022-02-11) and one day earlier for v7 (2025-11-25). See `web/img/SOURCES.md`.

If the store is rebuilt with different data, rerun the query and the check, update `FENWAL`, and regenerate.
