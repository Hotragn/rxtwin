"""ingest/csv_counts.py (plain Python over data/csv) agrees with Cypher on store/rxtwin.rl, count by count.

This makes the CSV side a checked reference for the v2 `store_summary` tool: relate's template is the third
implementation and its test compares with ingest.csv_counts.summary().
"""
import json
import os
import shutil
import subprocess

import pytest

from ingest.csv_counts import summary

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "store", "rxtwin.rl")
DATES = ["2026-12-10", "2024-09-26", "2025-11-26", "2023-07-19"]
LIMIT = 10

pytestmark = pytest.mark.skipif(shutil.which("relate") is None, reason="needs the relate CLI (make relate)")


def q(cypher, **params):
    args = ["relate", "--database", STORE, "--read-only", "--mode", "jsonl", "--max-rows", "0"]
    for k, v in params.items():
        args += ["--param", f"{k}={json.dumps(v)}"]
    r = subprocess.run(args + [cypher], capture_output=True, text=True, check=True)
    return [json.loads(x) for x in r.stdout.splitlines() if x.strip()]


IN_FORCE = "m.from <= date($d) AND m.to > date($d)"
ON_RECORD = ("any(i IN range(0, size(coalesce(p.label_from, [])) - 1) "
             "WHERE p.label_from[i] <= date($d) AND p.label_to[i] > date($d))")

SCALARS = {
    "products": "MATCH (p:Product) RETURN count(p) AS n",
    "products_with_label_on_record": f"MATCH (p:Product) WHERE {ON_RECORD} RETURN count(p) AS n",
    "products_naming_a_plant": f"MATCH (p:Product)-[m:MADE_AT]->() WHERE {IN_FORCE} RETURN count(DISTINCT p) AS n",
    "products_naming_no_plant": (f"MATCH (p:Product) WHERE {ON_RECORD} "
                                 f"AND NOT EXISTS {{ MATCH (p)-[m:MADE_AT]->() WHERE {IN_FORCE} }} RETURN count(p) AS n"),
    "plants_named": f"MATCH ()-[m:MADE_AT]->(s:Site) WHERE {IN_FORCE} RETURN count(DISTINCT s) AS n",
    "labelers": "MATCH (l:Labeler)-[:LABELS]->() RETURN count(DISTINCT l) AS n",
    "drugs": "MATCH ()-[:IS]->(d:Drug) RETURN count(DISTINCT d) AS n",
}


@pytest.fixture(scope="module", params=DATES)
def both(request):
    return request.param, summary(request.param, LIMIT)


@pytest.mark.parametrize("name", sorted(SCALARS))
def test_scalar_counts_agree_with_the_store(both, name):
    d, csv_side = both
    got = q(SCALARS[name], d=d)[0]["n"]
    assert got == csv_side[name], (name, d, got, csv_side[name])


def test_label_on_record_splits_every_product(both):
    _, s = both
    assert s["products_with_label_on_record"] + s["products_without_label_on_record"] == s["products"]
    assert s["products_naming_a_plant"] + s["products_naming_no_plant"] == s["products_with_label_on_record"]


def test_top_plants_agree_with_the_store(both):
    d, s = both
    rows = q(f"MATCH (p:Product)-[m:MADE_AT]->(s:Site) WHERE {IN_FORCE} "
             "WITH s, count(DISTINCT p) AS n RETURN s.duns AS duns, s.name AS name, n AS products "
             "ORDER BY products DESC, s.id ASC LIMIT $k", d=d, k=LIMIT)
    assert rows == s["top_plants"]


def test_top_labelers_and_drugs_agree_with_the_store(both):
    _, s = both
    lab = q("MATCH (l:Labeler)-[:LABELS]->(p:Product) WITH l, count(DISTINCT p) AS n "
            "RETURN l.name AS labeler, l.duns AS duns, n AS products ORDER BY products DESC, l.id ASC LIMIT $k", k=LIMIT)
    assert [{**r, "duns": r["duns"] or None} for r in lab] == s["top_labelers"]
    drugs = q("MATCH (p:Product)-[:IS]->(d:Drug) WITH d, count(DISTINCT p) AS n "
              "RETURN d.id AS drug, n AS products ORDER BY products DESC, d.id ASC LIMIT $k", k=LIMIT)
    assert drugs == s["top_drugs"]
