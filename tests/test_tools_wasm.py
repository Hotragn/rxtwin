"""Row parity: every template run in Relate WASM (rebuilt from the JSON export) gives the same rows and
rows_sha256 as the Python tools on the .rl store. Runs under Node with the vendored relate-wasm 1.6.0."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from rxtwin import site_templates
from rxtwin.build import build_store
from rxtwin.export import write_export
from rxtwin.guard import Guard
from rxtwin.rerun import run_with_params
from rxtwin.tools import Tools
from rxtwin.whatif import what_if

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "tests" / "fixtures" / "csv"
RUNNER = ROOT / "tests" / "wasm" / "run_tools.mjs"
TODAY = "2026-12-10"
from rxtwin import templates_v2  # noqa: E402
templates_v2.install()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("wasm")
    store = d / "fixture.rl"
    build_store(CSV, store)
    graph = d / "graph.json"
    write_export(graph, store)
    return store, graph


def run_node(graph, calls, tmp):
    calls_path = tmp / "calls.json"
    calls_path.write_text(json.dumps(calls))
    out = subprocess.run(["node", str(RUNNER), str(graph), str(calls_path), TODAY], capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)["results"]


def fixture_calls():
    products = ["0001-0001", "0002-0002", "00003-001", "0004-0004", "0005-0005", "0006-0006", "0007-0007",
                "0008-0008", "0001-0008", "0005-0009", "0001-0010", "0004-0011", "0009-0012"]
    calls = []
    for on in (None, "2024-01-01", "2024-09-26"):
        for p in products:
            calls.append({"tool": "who_makes", "args": {"ndc": p, "on_date": on}})
            calls.append({"tool": "nearest_independent_source", "args": {"ndc": p, "on_date": on, "avoid_event": "fixture-flood"}})
            calls.append({"tool": "check_against_event", "args": {"ndc": p, "event": "fixture-flood", "on_date": on}})
        calls.append({"tool": "check_backup_list", "args": {"pairs": [[a, b] for a in products for b in products], "on_date": on}})
        calls.append({"tool": "plants_you_cant_lose", "args": {"on_date": on, "avoid_event": "fixture-flood"}})
        calls.append({"tool": "plant_exposure", "args": {"plant": "012345678", "on_date": on}})
    for p in products:
        calls.append({"tool": "label_history", "args": {"ndc": p}})
        calls.append({"tool": "check_backup", "args": {"current_ndc": "0001-0001", "candidate_ndc": p}})
    calls += [
        {"tool": "find_product", "args": {"text": "acd"}},
        {"tool": "find_product", "args": {"text": "00005-0009-01", "limit": "3"}},
        {"tool": "plant_exposure", "args": {"plant": "north plant"}},
        {"tool": "outage_impact", "args": {"event": "fixture-flood"}},
        {"tool": "nearest_independent_source", "args": {"ndc": " 0001-0001 ", "avoid_event": "FIXTURE-FLOOD", "limit": 2}},
    ]
    for key in ("0001-0001", "00003-001", "S012345678", "fixture-flood", "FIXTURE-FLOOD", "no-such-node"):
        for on in (None, "2024-01-01"):
            calls.append({"tool": "neighbours", "args": {"key": key, "on_date": on, "limit": 2}})
    calls += [
        {"tool": "check_list", "args": {"ndcs": ["0001-0001", "00003-001,", "NDC 0001-0001", "nope"], "event": "fixture-flood"}},
        {"tool": "check_list", "args": {"ndcs": "0001-0001\n0002-0002", "plant": "S12345678", "on_date": "2024-01-01"}},
        {"tool": "check_list", "args": {"ndcs": ["0001\u20130001"]}},
        {"tool": "drug_labelers", "args": {"drug": "acd"}},
        {"tool": "drug_labelers", "args": {"drug": "nothing like it"}},
        {"tool": "lookup_product", "args": {"text": "ndc: 0001-0001,"}},
        {"tool": "lookup_product", "args": {"text": "north", "on_date": "2024-01-01", "limit": 3}},
        {"tool": "who_makes", "args": {"ndc": "(0001-0001)."}},
        {"tool": "check_backup", "args": {"current_ndc": "0001 0001", "candidate_ndc": "00003-001;"}},
    ]
    if "shared_plant_scale" in templates_v2.merged_spec()["tools"]:  # kg's site template, once it is in the file
        calls += [{"tool": "shared_plant_scale", "args": {"on_date": "2024-01-01", "limit": 3}},
                  {"tool": "shared_plant_scale", "args": {}}]
    for m in ("totals", "products_in_force", "products_naming_a_plant", "products_naming_no_plant",
              "top_plants", "top_labelers", "top_drugs", "plants_by_country"):
        calls.append({"tool": "store_summary", "args": {"measure": m, "on_date": "2024-01-01", "limit": 5}})
    return calls


def test_every_template_gives_the_same_rows_in_wasm(built, tmp_path):
    store, graph = built
    calls = fixture_calls()
    tools = Tools(store, today=TODAY)
    expected = [run_with_params(tools, c["tool"], c["args"]) for c in calls]
    tools.close()
    got = run_node(graph, calls, tmp_path)
    assert len(got) == len(expected)
    used = set()
    for c, e, g in zip(calls, expected, got):
        assert "error" not in g, (c, g)
        assert g["rows"] == e["rows"], c
        assert g["rows_sha256"] == e["rows_sha256"], c
        assert g == e, c  # args, template_id, verdict, note, bound params: the whole envelope
        used.add(e["template_id"].split("@")[0])
    assert used == set(templates_v2.merged_spec()["tools"])


@pytest.mark.parametrize("args", [
    {"ndc": ""}, {"ndc": "0001-0001", "on_date": "2024-02-30"}, {"ndc": "0001-0001", "bogus": 1},
])
def test_bad_input_is_refused_the_same_way(built, tmp_path, args):
    from rxtwin.tools import ToolInputError
    store, graph = built
    with pytest.raises(ToolInputError) as py:
        Tools(store, today=TODAY).run("who_makes", args)
    got = run_node(graph, [{"tool": "who_makes", "args": args}], tmp_path)[0]
    assert got["kind"] == "ToolInputError"
    assert got["error"] == str(py.value)


def test_what_if_matches_python_and_rolls_back(built, tmp_path):
    store, graph = built
    graph_body = json.loads(graph.read_text())
    probes = [{"tool": "outage_impact", "args": {"event": "whatif"}},
              {"tool": "plants_you_cant_lose", "args": {"avoid_event": "whatif"}},
              {"tool": "nearest_independent_source", "args": {"ndc": "0001-0001", "avoid_event": "whatif"}}]
    request = {"duns": "55555555", "on_date": "2024-09-26", "probes": probes}
    py = what_if("55555555", "2024-09-26", probes, graph=graph_body, today=TODAY)
    js = run_node(graph, [{"op": "whatIf", "request": request}], tmp_path)[0]
    assert js == py
    # During the outage the Fiveco plant (055555555) is down. Its two products still have a source:
    # ACD-A from any other ACD-A label (3 hops; 00003-001 sorts first), Monosub through its substitute Monodrug (4 hops).
    impact = {r["ndc"]: (r["verdict"], r["candidate_ndc"], r["hops"]) for r in py["during"][0]["rows"]}
    assert impact == {"0005-0005": ("FOUND", "00003-001", 3), "0005-0009": ("FOUND", "0001-0008", 4)}
    assert [r["drug_id"] for r in py["during"][1]["rows"] if r["down"]] == ["MONOSUB|INJ"]
    # After rollback the event is gone: outage_impact on 'whatif' has no rows.
    assert py["after"][0]["rows"] == []
    assert all(not r["down"] for r in py["after"][1]["rows"])


def test_guarded_cypher_matches_python(built, tmp_path):
    store, graph = built
    statements = ["MATCH (p:Product)-[:MADE_AT]->(s:Site {duns: '023648251'}) RETURN p.id AS ndc",
                  "MATCH (s:Site {duns: '012345678'}) RETURN s",
                  "CREATE (:X)", "MATCH (n) DETACH DELETE n", "CREATE INDEX FOR (p:Product) ON (p.name)",
                  "LOAD CSV FROM 'file:///etc/passwd' AS r RETURN r",
                  "MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1",
                  "MATCH (n) FOREACH (x IN [1] | CREATE (:Zed))",
                  "MATCH (n) WHERE n.hack IS NOT NULL RETURN count(n) AS n",
                  RUNAWAY]
    g = Guard(store)
    expected = [g.read_cypher(s) for s in statements]
    g.close()
    got = run_node(graph, [{"op": "readCypher", "statement": s} for s in statements], tmp_path)
    for s, e, j in zip(statements, expected, got):
        assert j.get("refused") == e.get("refused") and j.get("query_type") == e.get("query_type"), s
        assert j.get("rows") == e.get("rows"), s
        assert j.get("rows_sha256") == e.get("rows_sha256"), s
    by = dict(zip(statements, got))
    assert by["MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1"]["refused"] is True
    assert by["MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1"]["query_type"] == "rw"
    assert by["MATCH (n) FOREACH (x IN [1] | CREATE (:Zed))"]["refused"] is True
    assert by["MATCH (n) WHERE n.hack IS NOT NULL RETURN count(n) AS n"]["rows"] == [{"n": 0}]
    # Both guards word a timeout the same way: the limit, then what the read took.
    for res in (by[RUNAWAY], expected[-1]):
        assert res["error"].startswith("This read timed out: reads here stop after 5 s, and this one stopped after "), res
        assert res["elapsed_ms"] >= 5000


RUNAWAY = "UNWIND range(1, 20000) AS a UNWIND range(1, 20000) AS b RETURN count(*) AS n"


CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


@pytest.mark.skipif(CHROME is None or not (ROOT / "tests" / "wasm" / "node_modules" / "puppeteer-core").exists(),
                    reason="needs Chrome and `npm install` in tests/wasm")
def test_headless_chrome_module_worker_gives_the_same_rows(built, tmp_path):
    store, graph = built
    calls = fixture_calls()
    tools = Tools(store, today=TODAY)
    expected = [run_with_params(tools, c["tool"], c["args"]) for c in calls]
    tools.close()
    probes = [{"tool": "outage_impact", "args": {"event": "whatif"}}]
    calls_all = calls + [{"op": "whatIf", "request": {"duns": "012345678", "on_date": "2024-09-26", "probes": probes}},
                         {"op": "readCypher", "statement": "CREATE (:X)"}]
    calls_path = tmp_path / "calls.json"
    calls_path.write_text(json.dumps(calls_all))
    proc = subprocess.run(["node", str(ROOT / "tests" / "wasm" / "browser.mjs"), str(graph), str(calls_path), TODAY],
                          capture_output=True, text=True, timeout=180, env={**__import__("os").environ, "CHROME": CHROME})
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["meta"]["relate_version"] == "1.6.0"
    assert out["meta"]["nodes"] == 42 and out["meta"]["relationships"] == 52
    for c, e, g in zip(calls, expected, out["results"]):
        assert "error" not in g, (c, g)
        assert g["rows_sha256"] == e["rows_sha256"], c
        assert g["cypher"] and g["elapsed_ms"] >= 0
        assert {k: v for k, v in g.items() if k not in ("cypher", "elapsed_ms")} == e, c
    py = what_if("012345678", "2024-09-26", probes, graph=json.loads(graph.read_text()), today=TODAY)
    assert out["results"][-2] == py
    assert out["results"][-1]["refused"] is True and out["results"][-1]["query_type"] == "w"
    assert not [line for line in out["console"] if line.startswith(("error", "pageerror"))]
