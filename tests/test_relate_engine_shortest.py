"""Pins a Relate 1.6.0 behaviour that the templates work around (docs/relate.md, docs/upstream/).

Inside ALL SHORTEST, a node predicate that holds a subquery with its own WHERE is applied after the shortest
paths are chosen, not during the search. A plain predicate is applied during the search. So the subquery form
can lose a longer path whose shortest rival it then filters out. The templates use the plain form
(`NOT q.id IN blocked`). If a later Relate fixes the subquery form, the second test fails and says so.
"""
import relate

GRAPH = """
CREATE (a:P {id: 'a'}), (near:P {id: 'near'}), (far:P {id: 'far'}), (bad:S {id: 'bad'}), (t:S {id: 't'}),
       (h:H {id: 'h'})
CREATE (a)-[:R]->(near)-[:R]->(t), (a)-[:R]->(h)-[:R]->(far)-[:R]->(t), (near)-[:R]->(bad)
"""
QUERY = """
WITH ['bad'] AS avoid, ['near'] AS blocked
MATCH p = ALL SHORTEST (:P {id: 'a'})-[:R]->+(q:P WHERE %s)-[:R]->(:S {id: 't'})
RETURN [n IN nodes(p) | n.id] AS path ORDER BY path
"""


def run(pred):
    c = relate.connect(":memory:")
    try:
        c.execute(GRAPH)
        return [r["path"] for r in c.execute(QUERY % pred).fetchall()]
    finally:
        c.close()


def test_plain_predicate_filters_during_the_search():
    assert run("NOT q.id IN blocked") == [["a", "h", "far", "t"]]
    assert run("NOT (q)-[:R]->(:S {id: 'bad'})") == [["a", "h", "far", "t"]]


def test_subquery_with_where_filters_after_selection_in_1_6_0():
    # Expected by the pattern's meaning: [["a", "h", "far", "t"]]. Relate 1.6.0 returns no path.
    assert run("NOT EXISTS { MATCH (q)-[:R]->(x:S) WHERE x.id IN avoid }") == []
