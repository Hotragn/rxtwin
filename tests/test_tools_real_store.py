"""The same checks as the fixture tests, on the real store.

1. Cross-check: the Cypher verdicts against the independent plain-Python reference (rxtwin/reference.py),
   both reading the real data/csv (the store is rebuilt from it into a temp dir first).
2. Parity: the committed store/rxtwin.rl, exported to JSON, rebuilt in Relate WASM under Node and in a
   headless Chrome module worker, gives the same envelopes and rows_sha256 as the Python tools on the .rl file.

Skipped when the store or the CSVs are missing (a fresh clone has both).
"""
import json
import os
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import pytest

from rxtwin import site_templates
from rxtwin.build import build_store
from rxtwin.export import export_graph, rebuild_in_memory, write_export
from rxtwin.reference import Reference
from rxtwin.rerun import run_with_params
from rxtwin.tools import Tools, rows_sha256

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "csv"
STORE = ROOT / "store" / "rxtwin.rl"
TODAY = "2026-12-10"
HELENE, ROCKY = "helene-2024", "rocky-mount-2023"
DATES = ["2023-07-19", "2024-09-26", TODAY]
from rxtwin import templates_v2  # noqa: E402
templates_v2.install()

pytestmark = pytest.mark.skipif(not STORE.exists() or not (CSV / "product.csv").exists(),
                                reason="needs store/rxtwin.rl and data/csv")


# ---------- 1. cross-check against the reference, on the real CSVs ----------

@pytest.fixture(scope="module")
def ref():
    return Reference(CSV)


@pytest.fixture(scope="module")
def fresh(tmp_path_factory, ref):
    store = tmp_path_factory.mktemp("real") / "real.rl"
    build_store(CSV, store)
    t = Tools(store, today=TODAY)
    yield t
    t.close()


def same_drug_pairs(ref, per_drug=6):
    by = defaultdict(list)
    for p, d in sorted(ref.drug_of.items()):
        by[d].append(p)
    return [[a, b] for _, ps in sorted(by.items()) for a in ps[:per_drug] for b in ps[:per_drug]]


def test_same_drug_pairs_agree_with_reference(fresh, ref):
    pairs = same_drug_pairs(ref)
    assert len(pairs) > 10000
    seen = set()
    for on in DATES:
        for i in range(0, len(pairs), 500):
            chunk = pairs[i:i + 500]
            res = fresh.check_backup_list(chunk, on)
            for j, (a, b) in enumerate(chunk):
                v = res["verdicts"][str(j)]
                assert v == ref.check_backup(a, b, on), (a, b, on)
                seen.add(v)
    assert {"SAME_PLANT", "SAME_REGISTRANT", "NO_SHARED_SOURCE", "UNKNOWN"} <= seen


@pytest.mark.slow
def test_status_and_event_check_agree_with_reference(fresh, ref):
    for on in DATES:
        for p in sorted(ref.product):
            assert fresh.who_makes(p, on)["status"] == ref.who_makes_status(p, on), (p, on)
    for event in (HELENE, ROCKY):
        for p in sorted(ref.product):
            assert fresh.check_against_event(p, event)["verdict"] == ref.check_against_event(p, event), (p, event)


def test_exposure_agrees_with_reference(fresh, ref):
    for on in (DATES[1], TODAY):
        for s in ref.site.values():
            got = {r["ndc"] for r in fresh.plant_exposure(s["duns"], on)["rows"]}
            assert got == ref.plant_exposure(s["duns"], on), (s["duns"], on)


def test_plants_you_cant_lose_agrees_with_reference(fresh, ref):
    for on in DATES:
        rows = fresh.plants_you_cant_lose(on, 500)["rows"]
        got = {r["drug_id"]: "S" + r["site_duns"] for r in rows}
        expected = ref.plants_you_cant_lose(on)
        if len(expected) <= 500:
            assert got == expected, on
        else:
            assert len(rows) == 500 and got.items() <= expected.items(), on


@pytest.mark.slow
def test_nearest_agrees_with_reference_on_a_sample(fresh, ref):
    # 31722-307: one candidate on three set ids naming the same site (rows must not repeat).
    # 43598-392: the nearest product at a site is itself blocked (Relate 1.6.0 shortest-path filter bug, docs/relate.md).
    sample = sorted(ref.product) if os.environ.get("RXTWIN_FULL") else sorted(ref.product)[::10]
    sample += ["0942-0641", "31722-307", "43598-392"]
    verdicts = set()
    for p in sample:
        for on, event in ((TODAY, None), (None, HELENE), (None, ROCKY)):
            res = fresh.nearest_independent_source(p, on, event, limit=100)
            v, found = ref.nearest(p, on, event)
            assert res["verdict"] == v, (p, on, event)
            verdicts.add(v)
            if v == "FOUND":
                got = [(r["candidate_ndc"], "S" + r["site_duns"], r["hops"]) for r in res["rows"]]
                assert len(got) == len(set(got)), (p, event)  # one row per candidate and site
                if len(found) <= 100:
                    assert set(got) == found, (p, event)
                else:
                    assert len(got) == 100 and set(got) <= found, (p, event)
    assert {"FOUND", "NONE_FOUND", "UNKNOWN"} <= verdicts


@pytest.mark.parametrize("event", [HELENE, ROCKY])
def test_outage_impact_agrees_with_reference(fresh, ref, event):
    rows = fresh.outage_impact(event)["rows"]
    expected = ref.outage_impact(event)
    assert rows and {r["ndc"] for r in rows} == set(expected)
    for r in rows:
        v, found = expected[r["ndc"]]
        assert r["verdict"] == v, r["ndc"]
        if v == "FOUND":
            assert r["hops"] == min(h for _, _, h in found)
            assert (r["candidate_ndc"], "S" + r["candidate_site_duns"], r["hops"]) in found


# ---------- the committed browser export matches the committed store and templates ----------

GRAPH_JSON = ROOT / "web" / "data" / "graph.json"


@pytest.mark.skipif(not GRAPH_JSON.exists(), reason="web/data/graph.json is committed after store v2 (team/DECISIONS.md)")
def test_committed_graph_json_matches_a_fresh_export():
    import hashlib
    committed = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    fresh_export = export_graph(STORE)
    assert committed["graph_sha256"] == fresh_export["graph_sha256"], "store changed: run make web-data"
    # The page runs the templates embedded in graph.json, so they must be the current templates.json.
    templates = ROOT / "rxtwin" / "templates.json"
    assert committed["templates_sha256"] == hashlib.sha256(templates.read_bytes()).hexdigest(), "templates changed: run make web-data"
    from rxtwin import site_templates
    assert committed.get("site_sha256") == site_templates.site_sha256(), "site templates changed: run make web-data"
    assert committed.get("v2_sha256") == templates_v2.v2_sha256(), "v2 templates changed: run make web-data"
    assert committed["templates"] == templates_v2.merged_spec()


# ---------- facts about the opening case, on the committed store ----------

def test_fenwal_acd_a_facts_on_the_committed_store():
    """Facts that hold on every store version: the NDC sits on the two Fenwal set ids, every label in force on
    the Helene date names North Cove (DUNS 059140764), and the nearest independent source avoids it."""
    fenwal = {"22805f0d-ba58-41ea-b245-19980abcda22", "ab19b011-0a51-4f04-9881-d9fc7cae95ae"}
    t = Tools(STORE, today=TODAY)
    try:
        hist = t.label_history("0942-0641")["rows"]
        assert {r["setid"] for r in hist} == fenwal
        hit = t.check_against_event("0942-0641", HELENE)
        assert hit["verdict"] == "SAME_PLANT" and hit["args"]["on_date"] in (None, "2024-09-26")
        assert hit["note"].startswith("This label names a plant the event hit")
        shared = [r for r in hit["rows"] if r["fact"] == "SHARED_SITE"]
        assert shared
        for row in shared:
            assert [n["key"] for n in row["nodes"]] == ["0942-0641", "S059140764", HELENE]
            [made] = [r for r in row["rels"] if r["type"] == "MADE_AT"]
            assert made["setid"] in fenwal and made["from"] <= "2024-09-26" < made["to"]
        near = t.nearest_independent_source("0942-0641", None, HELENE)
        assert near["verdict"] == "FOUND"
        assert all(r["site_duns"] != "059140764" for r in near["rows"])
    finally:
        t.close()


# ---------- 2. Python vs Node WASM vs headless Chrome, on the committed store ----------

def parity_calls(ref):
    products = sorted(ref.product)[::150] + ["0942-0641"]
    calls = []
    for p in products:
        calls.append({"tool": "who_makes", "args": {"ndc": p}})
        calls.append({"tool": "check_against_event", "args": {"ndc": p, "event": HELENE}})
        calls.append({"tool": "nearest_independent_source", "args": {"ndc": p, "avoid_event": HELENE}})
        calls.append({"tool": "label_history", "args": {"ndc": p}})
    pairs = same_drug_pairs(ref, 4)
    for on in ("2024-09-26", None):
        calls.append({"tool": "check_backup_list", "args": {"pairs": pairs[:500], "on_date": on}})
        calls.append({"tool": "check_backup_list", "args": {"pairs": pairs[-500:], "on_date": on}})
    for event in (HELENE, ROCKY):
        calls.append({"tool": "outage_impact", "args": {"event": event}})
        calls.append({"tool": "plants_you_cant_lose", "args": {"avoid_event": event, "limit": 500}})
        calls.append({"tool": "check_against_event", "args": {"ndc": "0942-0641", "event": event}})
    calls += [
        {"tool": "plants_you_cant_lose", "args": {}},
        {"tool": "plant_exposure", "args": {"plant": "059140764"}},
        {"tool": "plant_exposure", "args": {"plant": "093132819", "on_date": "2023-07-19"}},
        {"tool": "plant_exposure", "args": {"plant": "north cove"}},
        {"tool": "find_product", "args": {"text": "anticoagulant", "limit": 50}},
        {"tool": "find_product", "args": {"text": "0942-0641-03"}},
        {"tool": "check_backup", "args": {"current_ndc": "0942-0641", "candidate_ndc": "14537-820"}},
    ]
    for key, on in (("0942-0641", "2024-09-26"), ("0942-0641", "2026-01-01"), ("S059140764", None), ("helene-2024", None),
                    ("R005083209", None), ("CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ", None), ("nope", None)):
        calls.append({"tool": "neighbours", "args": {"key": key, "on_date": on}})
    return calls


@pytest.fixture(scope="module")
def real_export(tmp_path_factory):
    graph = tmp_path_factory.mktemp("realwasm") / "graph.json"
    body = write_export(graph, STORE)
    return graph, body


@pytest.fixture(scope="module")
def expected(ref):
    calls = parity_calls(ref)
    t = Tools(STORE, today=TODAY)
    try:
        return calls, [run_with_params(t, c["tool"], c["args"]) for c in calls]
    finally:
        t.close()


def test_export_rebuilds_the_store_exactly(real_export):
    graph, body = real_export
    import relate
    queries = ["MATCH (n) RETURN labels(n) AS l, properties(n) AS p ORDER BY l[0], n.id",
               "MATCH (a)-[r]->(b) RETURN type(r) AS t, a.id AS s, b.id AS e, properties(r) AS p ORDER BY t, s, e, toString(p)"]
    a = relate.connect(str(STORE), read_only=True)
    b = rebuild_in_memory(body)
    try:
        for q in queries:
            x = json.loads(json.dumps(a.execute(q).fetchall(), default=str))
            y = json.loads(json.dumps(b.execute(q).fetchall(), default=str))
            assert x == y and rows_sha256(x) == rows_sha256(y)
    finally:
        a.close()
        b.close()
    assert body["relate_version"] == "1.6.0"
    assert export_graph(STORE)["graph_sha256"] == body["graph_sha256"]  # deterministic


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_node_wasm_matches_python_on_the_real_store(real_export, expected, tmp_path):
    graph, _ = real_export
    calls, want = expected
    calls_path = tmp_path / "calls.json"
    calls_path.write_text(json.dumps(calls))
    out = subprocess.run(["node", str(ROOT / "tests" / "wasm" / "run_tools.mjs"), str(graph), str(calls_path), TODAY],
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)["results"]
    assert len(got) == len(want)
    for c, e, g in zip(calls, want, got):
        assert "error" not in g, (c, g)
        assert g["rows_sha256"] == e["rows_sha256"], c
        assert g == e, c
    assert any(e["rows"] for e in want if e["template_id"].startswith("outage_impact"))


CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


@pytest.mark.skipif(CHROME is None or not (ROOT / "tests" / "wasm" / "node_modules" / "puppeteer-core").exists(),
                    reason="needs Chrome and `npm install` in tests/wasm")
def test_headless_chrome_matches_python_on_the_real_store(real_export, expected, tmp_path):
    graph, body = real_export
    calls, want = expected
    calls_path = tmp_path / "calls.json"
    calls_path.write_text(json.dumps(calls))
    proc = subprocess.run(["node", str(ROOT / "tests" / "wasm" / "browser.mjs"), str(graph), str(calls_path), TODAY],
                          capture_output=True, text=True, timeout=600, env={**os.environ, "CHROME": CHROME})
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    meta = out["meta"]
    assert meta["relate_version"] == "1.6.0"
    assert (meta["nodes"], meta["relationships"]) == (body["counts"]["nodes"], body["counts"]["relationships"])
    for c, e, g in zip(calls, want, out["results"]):
        assert "error" not in g, (c, g)
        assert g["rows_sha256"] == e["rows_sha256"], c
        assert {k: v for k, v in g.items() if k not in ("cypher", "elapsed_ms")} == e, c
    assert not [line for line in out["console"] if line.startswith(("error", "pageerror"))]
    report = {"download_bytes": meta.get("download_bytes"), "load_ms": meta.get("load_ms"),
              "build_ms": meta.get("build_ms"), "init_ms": round(out["init_ms"], 1), "calls": len(calls),
              "export_bytes": graph.stat().st_size}
    print("\nREAL_STORE_BROWSER " + json.dumps(report))
