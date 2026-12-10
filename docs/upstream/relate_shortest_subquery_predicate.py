"""Relate 1.6.0: a subquery predicate inside a shortest-path pattern is applied after the selector.

Run: python docs/upstream/relate_shortest_subquery_predicate.py
"""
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
for name, pred in [
    ("plain list test", "NOT q.id IN blocked"),
    ("pattern predicate", "NOT (q)-[:R]->(:S {id: 'bad'})"),
    ("EXISTS with WHERE", "NOT EXISTS { MATCH (q)-[:R]->(x:S) WHERE x.id IN avoid }"),
    ("COUNT with WHERE", "COUNT { (q)-[:R]->(x:S) WHERE x.id IN avoid } = 0"),
]:
    print(f"{name:20} {[r['path'] for r in c.execute(query % pred).fetchall()]}")
c.close()
