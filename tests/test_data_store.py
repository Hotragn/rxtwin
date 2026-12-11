"""Checks on store/rxtwin.rl: it matches data/csv, keeps DUNS as text, and rebuilds the same way every time."""
import csv
import glob
import hashlib
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "store", "rxtwin.rl")
LABEL = {"labeler": "Labeler", "product": "Product", "drug": "Drug", "site": "Site", "registrant": "Registrant",
         "event": "Event", "source": "Source"}
TYPE = {"labels": "LABELS", "is": "IS", "made_at": "MADE_AT", "other_op": "OTHER_OP",
        "registered_by": "REGISTERED_BY", "substitute": "SUBSTITUTE", "hit": "HIT"}


def q(cypher, store=STORE):
    r = subprocess.run(["relate", "--database", store, "--read-only", "--mode", "jsonl", "--max-rows", "0", cypher],
                       capture_output=True, text=True, check=True)
    return [json.loads(x) for x in r.stdout.splitlines() if x.strip()]


def build(store):
    """Run store/build.sh into a temp path; on failure show its stdout and stderr (qa asked for this)."""
    r = subprocess.run(["bash", os.path.join(ROOT, "store", "build.sh"), str(store)], capture_output=True, text=True)
    assert r.returncode == 0, f"store/build.sh exit {r.returncode}\nstdout:\n{r.stdout}\nstderr:\n{r.stderr}"


def csv_count(name):
    with open(os.path.join(ROOT, "data", "csv", name + ".csv")) as f:
        return sum(1 for _ in csv.reader(f)) - 1


def test_node_and_relationship_counts_match_the_csvs():
    nodes = {r["l"]: r["n"] for r in q("MATCH (n) RETURN labels(n)[0] AS l, count(*) AS n")}
    for f, label in LABEL.items():
        assert nodes.get(label, 0) == csv_count(f), label
    rels = {r["t"]: r["n"] for r in q("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n")}
    for f, t in TYPE.items():
        assert rels.get(t, 0) == csv_count(f), t
    about = sum(csv_count("about_" + x) for x in ("event", "site", "product", "labeler"))
    assert rels.get("ABOUT", 0) == about


def test_duns_stays_text_with_leading_zero():
    rows = q("MATCH (s:Site {duns:'023648251'}) RETURN s.duns AS d, s.duns IS :: STRING AS is_text")
    assert rows == [{"d": "023648251", "is_text": True}]
    assert q("MATCH (s:Site) WHERE NOT s.duns IS :: STRING RETURN count(*) AS n") == [{"n": 0}]


def test_every_span_has_from_before_to():
    assert q("MATCH ()-[m:MADE_AT|OTHER_OP]->() WHERE NOT m.from < m.to RETURN count(*) AS n") == [{"n": 0}]


def test_graph_type_refuses_a_duplicate_key_and_a_mistyped_duns(tmp_path):
    store = str(tmp_path / "copy.rl")
    build(store)
    dup = subprocess.run(["relate", "--database", store, "CREATE (:Site {id:'S023648251', duns:'023648251'})"],
                         capture_output=True, text=True)
    assert dup.returncode != 0
    bad = subprocess.run(["relate", "--database", store, "CREATE (:Site {id:'S_TEST', duns:23648251})"],
                         capture_output=True, text=True)
    assert bad.returncode != 0


def test_rebuild_is_deterministic(tmp_path):
    """Same CSV bytes give the same counts, and the same rows for a business-key query, on two fresh builds."""
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "csv", "*.csv"))):
        h.update(open(f, "rb").read())
    out = []
    for i in range(2):
        store = str(tmp_path / f"b{i}.rl")
        build(store)
        out.append((q("MATCH (n) RETURN labels(n)[0] AS l, count(*) AS n ORDER BY l", store),
                    q("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY t", store),
                    q("MATCH (p:Product)-[m:MADE_AT]->(s:Site) RETURN p.id AS p, s.duns AS d, toString(m.from) AS f "
                      "ORDER BY p, d, f", store)))
    assert out[0] == out[1], h.hexdigest()
