# Draft upstream issue (not filed)

Status: draft. Filing it is a public post and waits for Hotragn's approval.

## Title

Relate 1.6.0: a subquery predicate inside a shortest-path pattern is applied after the selector, not during the search

## Environment

- Relate 1.6.0 (CLI `relate --version` prints `Relate v1.6.0`), relate-db 1.6.0 (pip), Python 3.13.5, Linux x86_64.
- The same result in @relate/relate-wasm 1.6.0 under Node.

## What the docs say

The Cypher patterns reference, section "Path selectors and modes", has a table of where a condition on the path is applied. Its last row:

> Inside the pattern, as in `((a)-[r]-+(b) WHERE size(r) >= 3)`, or as a property map on the relationship: During the search, under every selector

## Steps to reproduce

```python
import relate

c = relate.connect(":memory:")
c.execute("""
CREATE (a:P {id: 'a'}), (near:P {id: 'near'}), (far:P {id: 'far'}), (bad:S {id: 'bad'}), (t:S {id: 't'}),
       (h:H {id: 'h'})
CREATE (a)-[:R]->(near)-[:R]->(t), (a)-[:R]->(h)-[:R]->(far)-[:R]->(t), (near)-[:R]->(bad)
""")
query = """
WITH ['bad'] AS avoid, ['near'] AS blocked
MATCH p = ALL SHORTEST (:P {id: 'a'})-[:R]->+(q:P WHERE %s)-[:R]->(:S {id: 't'})
RETURN [n IN nodes(p) | n.id] AS path
"""
for pred in ["NOT q.id IN blocked",
             "NOT (q)-[:R]->(:S {id: 'bad'})",
             "NOT EXISTS { MATCH (q)-[:R]->(x:S) WHERE x.id IN avoid }",
             "COUNT { (q)-[:R]->(x:S) WHERE x.id IN avoid } = 0"]:
    print(pred, [r["path"] for r in c.execute(query % pred).fetchall()])
```

The same script is in this repo as `docs/upstream/relate_shortest_subquery_predicate.py`.

Two routes go from `a` to `t`: through `near` (2 hops) and through `h` and `far` (3 hops). `near` also points at `bad`, so each of the four predicates rejects `near` and accepts `far`.

## What happens

```
plain list test      [['a', 'h', 'far', 't']]
pattern predicate    [['a', 'h', 'far', 't']]
EXISTS with WHERE    []
COUNT with WHERE     []
```

The plain predicate and the bare pattern predicate are applied during the search, so the 3-hop path through `far` comes back. When the predicate holds a subquery with its own `WHERE` (`EXISTS { ... WHERE ... }`, `COUNT { ... WHERE ... }`, and a pattern comprehension with `WHERE` too), the 2-hop path through `near` is selected first and then dropped by the predicate, and no path is returned.

Without the inner `WHERE` the subquery form works: `NOT EXISTS { (q)-[:R]->(:S {id: 'bad'}) }` returns the 3-hop path.

## What we expected

`[['a', 'h', 'far', 't']]` for all four, as the docs table says for a condition inside the pattern.

## How we found it and the workaround

Our tool for finding the nearest independent backup source runs `ALL SHORTEST` with a node predicate that excludes products made at a list of plants. Our independent plain-Python cross-check disagreed on one product in the real data (43598-392), where the nearest product at a plant was itself excluded. We now compute the excluded ids first, in a `CALL` subquery, and test them with the plain form `NOT q.id IN blocked`. After the change, 26,499 calls (every product in our store, under three conditions) agree with the cross-check.
