"""The free-form Cypher gate refuses anything Relate does not classify as a read."""
import hashlib
import time
from pathlib import Path

import pytest

from rxtwin.build import build_store
from rxtwin.guard import Guard

CSV = Path(__file__).parent / "fixtures" / "csv"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("guard") / "fixture.rl"
    build_store(CSV, path)
    return path


@pytest.fixture(scope="module")
def guard(store):
    g = Guard(store, timeout_s=0.3)
    yield g
    g.close()


@pytest.mark.parametrize("statement,qtype", [
    ("CREATE (:Product {id: 'x'})", "w"),
    ("MATCH (n) DETACH DELETE n", "w"),
    ("MATCH (p:Product) SET p.name = 'x' RETURN p", "rw"),
    ("MERGE (n:Zed) RETURN n", "rw"),
    ("CREATE INDEX FOR (p:Product) ON (p.name)", "s"),
    ("DROP CONSTRAINT any_name", "s"),
    ("CALL db.createLabel('Zed')", "w"),
    ("MATCH (p:Product) CALL (p) { CREATE (:Copy) } RETURN count(*) AS n", "rw"),
    ("PROFILE CREATE (:Zed)", "w"),
    ("LOAD CSV FROM 'file:///etc/passwd' AS row RETURN row", "rw"),
    ("MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1", "rw"),
    ("MATCH (n) FOREACH (x IN [1] | CREATE (:Zed))", "w"),
])
def test_writes_schema_and_write_procedures_are_refused(guard, statement, qtype):
    res = guard.read_cypher(statement)
    assert res["refused"] is True
    assert res["query_type"] == qtype
    assert "rows" not in res


def test_refused_statements_leave_the_store_unchanged(store, guard):
    before = hashlib.sha256(store.read_bytes()).hexdigest()
    guard.read_cypher("MATCH (n) DETACH DELETE n")
    guard.read_cypher("CREATE (:Zed)")
    guard.read_cypher("MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1")
    assert guard.read_cypher("MATCH (n) WHERE n.hack IS NOT NULL RETURN count(n) AS n")["rows"] == [{"n": 0}]
    assert guard.read_cypher("MATCH (n) RETURN count(n) AS n")["rows"] == [{"n": 42}]
    assert hashlib.sha256(store.read_bytes()).hexdigest() == before


def test_reads_run_and_are_hashed(guard):
    res = guard.read_cypher("MATCH (p:Product)-[:MADE_AT]->(s:Site {duns: $d}) RETURN p.id AS ndc ORDER BY ndc", {"d": "023648251"})
    assert res["query_type"] == "r"
    assert res["rows"] == [{"ndc": "00003-001"}]
    assert len(res["rows_sha256"]) == 64


def test_read_only_call_subquery_is_allowed(guard):
    res = guard.read_cypher("MATCH (p:Product) CALL (p) { MATCH (p)-[:MADE_AT]->(s) RETURN count(s) AS k } RETURN sum(k) AS n")
    assert res["rows"] == [{"n": 14}]


def test_nodes_come_back_as_business_data_without_element_ids(guard):
    res = guard.read_cypher("MATCH (s:Site {duns: '012345678'}) RETURN s")
    assert res["rows"] == [{"s": {"labels": ["Site"], "properties": {
        "id": "S012345678", "duns": "012345678", "name": "Bigco North Plant", "country": "USA"}}}]


def test_runaway_read_times_out_and_the_guard_still_works(guard):
    t = time.monotonic()
    res = guard.read_cypher("UNWIND range(1, 20000) AS a UNWIND range(1, 20000) AS b RETURN count(*) AS n")
    took = time.monotonic() - t
    assert "timed out" in res["error"]
    assert took < 5
    # The message gives the limit and what the read really took, so it matches what the caller waited.
    assert res["error"].startswith("This read timed out: reads here stop after 0.3 s, and this one stopped after ")
    assert 300 <= res["elapsed_ms"] <= took * 1000 + 1
    assert guard.read_cypher("RETURN 1 AS one")["rows"] == [{"one": 1}]


def test_syntax_error_and_empty_and_two_statements(guard):
    assert "error" in guard.read_cypher("MATCH (n RETURN n")
    assert guard.read_cypher("   ")["refused"] is True
    assert "error" in guard.read_cypher("MATCH (a) RETURN a LIMIT 1; MATCH (b) DETACH DELETE b")


def test_row_cap(store):
    g = Guard(store, max_rows=3)
    res = g.read_cypher("UNWIND range(1, 10) AS i RETURN i")
    assert res["row_count"] == 3 and res["truncated"] is True
    g.close()
