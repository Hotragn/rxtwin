"""rxtwin/api.py: the HTTP API over the same typed tools.

Fast part (FastAPI's test client, fixture store): every endpoint, every error path, the limits, and the
same envelope as the Python tools on every fixture call. Browser part (real store, a real uvicorn server):
web/wasm/rxtwin.js runs the same calls on the in-tab engine and on the API and gets the same rows_sha256."""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests
from fastapi.testclient import TestClient

from rxtwin import site_templates
from rxtwin.api import create_app
from rxtwin.build import build_store
from rxtwin.guard import Guard
from rxtwin.tools import Tools, ToolInputError, _plain, rows_sha256
from rxtwin.whatif import what_if
from test_tools_wasm import fixture_calls

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "tests" / "fixtures" / "csv"
TODAY = "2026-12-10"
from rxtwin import templates_v2  # noqa: E402
templates_v2.install()


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("api") / "fixture.rl"
    build_store(CSV, path)
    return path


@pytest.fixture(scope="module")
def client(store):
    app = create_app(store, web_root=ROOT / "web", today=TODAY, rate=(100_000, 60.0))
    with TestClient(app) as c:
        yield c
    app.state.shutdown()


def test_health_reports_engine_and_hashes(client, store):
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["relate_version"] == "1.6.0" and h["read_only"] is True
    assert h["store_sha256"] == hashlib.sha256(store.read_bytes()).hexdigest()
    assert h["counts"] == {"nodes": 42, "relationships": 52}
    assert h["site_sha256"] == site_templates.site_sha256() and h["v2_sha256"] == templates_v2.v2_sha256()


def test_tool_catalog_matches_the_templates(client):
    tools = {t["name"]: t for t in client.get("/api/tools").json()["tools"]}
    spec = templates_v2.merged_spec()
    assert set(tools) == set(spec["tools"]) | set(spec["aliases"])
    assert tools["neighbours"]["site_only"] is True and tools["who_makes"]["site_only"] is False
    assert tools["check_backup"]["alias_of"] == "check_backup_list"
    s = tools["check_against_event"]["input_schema"]
    assert s["required"] == ["event", "ndc"] and s["additionalProperties"] is False
    assert tools["plants_you_cant_lose"]["input_schema"]["properties"]["limit"]["maximum"] == 500
    assert "MATCH" in tools["who_makes"]["cypher"]


def test_every_fixture_call_gives_the_python_envelope(client, store):
    py = Tools(store, today=TODAY)
    try:
        for c in fixture_calls():
            expected = py.run(c["tool"], c["args"])
            r = client.post(f"/api/tools/{c['tool']}", json=c["args"])
            assert r.status_code == 200, (c, r.text)
            got = r.json()
            assert got["cypher"] and got["elapsed_ms"] >= 0
            assert {k: v for k, v in got.items() if k not in ("cypher", "elapsed_ms", "params")} == expected, c
            # The bound params, run with the returned Cypher on the store, give the same rows and hash.
            rows = [_plain(dict(r)) for r in py.conn.execute(got["cypher"], got["params"]).fetchall()]
            assert rows_sha256(rows) == got["rows_sha256"], c
            assert json.loads(json.dumps(got["params"])) == got["params"]
    finally:
        py.close()


@pytest.mark.parametrize("tool,args", [("who_makes", {"ndc": ""}), ("who_makes", {"ndc": "0001-0001", "on_date": "2024-02-30"}),
                                       ("who_makes", {"ndc": "0001-0001", "bogus": 1}), ("neighbours", {"key": "x", "limit": "lots"})])
def test_bad_arguments_get_400_with_the_same_text(client, store, tool, args):
    with pytest.raises(ToolInputError) as py:
        Tools(store, today=TODAY).run(tool, args)
    r = client.post(f"/api/tools/{tool}", json=args)
    assert r.status_code == 400 and r.json() == {"error": str(py.value), "kind": "ToolInputError"}


def test_every_response_says_it_is_this_server(client):
    # The page does a HEAD on its own URL and asks /api/health only when this header is there.
    for r in (client.head("/"), client.get("/api/health"), client.post("/api/tools/drop_everything", json={}),
              client.post("/api/tools/who_makes", content=b"x" * 300_000, headers={"content-type": "application/json"})):
        assert r.headers["x-rxtwin-api"] == "1", r.status_code


def test_runaway_reads_never_queue(store):
    """Each /api/cypher call takes at most its own timeout: with both Cypher readers busy, a third gets 503 at once,
    and tool calls, which run on their own connection, are not slowed."""
    import concurrent.futures as cf
    runaway = {"statement": "UNWIND range(1, 20000) AS a UNWIND range(1, 20000) AS b RETURN count(*) AS n"}
    with TestClient(create_app(store, web_root=None, today=TODAY, rate=(100_000, 60.0))) as c:
        def post(body):
            t = time.monotonic()
            r = c.post("/api/cypher", json=body)
            return r, time.monotonic() - t
        with cf.ThreadPoolExecutor(3) as pool:
            slow = [pool.submit(post, runaway) for _ in range(2)]
            time.sleep(0.5)
            third, third_s = post(runaway)
            t = time.monotonic()
            tool = c.post("/api/tools/who_makes", json={"ndc": "0001-0001"})
            tool_s = time.monotonic() - t
            done = [f.result() for f in slow]
        assert third.status_code == 503 and third.json()["kind"] == "Busy" and third_s < 1, (third.text, third_s)
        assert int(third.headers["retry-after"]) == 5
        assert tool.status_code == 200 and tool_s < 1, tool_s
        for r, took in done:
            j = r.json()
            assert r.status_code == 200 and "timed out" in j["error"], j
            assert took < 7.5, took
            assert j["error"].startswith("This read timed out: reads here stop after 5 s, and this one stopped after ")
            assert 5000 <= j["elapsed_ms"] <= took * 1000 + 1
        assert c.post("/api/cypher", json={"statement": "RETURN 1 AS one"}).json()["rows"] == [{"one": 1}]


def test_other_errors(client):
    assert client.post("/api/tools/drop_everything", json={}).status_code == 404
    assert client.post("/api/tools/who_makes", content=b"[1]", headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/api/tools/who_makes", content=b"{nope", headers={"content-type": "application/json"}).status_code == 400
    assert client.post("/api/tools/who_makes", content=b"x" * 300_000, headers={"content-type": "application/json"}).status_code == 413
    assert client.post("/api/tools/who_makes?today=2024-13-01", json={"ndc": "0001-0001"}).status_code == 400
    assert client.post("/api/tools/who_makes?today=2024-01-01", json={"ndc": "0001-0001"}).json()["args"]["on_date"] == "2024-01-01"


def test_cypher_goes_through_the_guard(client, store):
    g = Guard(store)
    try:
        for s in ["MATCH (s:Site {duns: '012345678'}) RETURN s.name AS name", "CREATE (:X)", "MATCH (n) DETACH DELETE n",
                  "MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1", "LOAD CSV FROM 'file:///etc/passwd' AS r RETURN r"]:
            assert client.post("/api/cypher", json={"statement": s}).json() == g.read_cypher(s), s
    finally:
        g.close()
    assert client.post("/api/cypher", json={}).status_code == 400
    assert client.post("/api/cypher", json={"statement": "RETURN 1", "params": []}).status_code == 400


def test_what_if_rolls_back_and_never_touches_the_store(client, store):
    before = hashlib.sha256(store.read_bytes()).hexdigest()
    probes = [{"tool": "outage_impact", "args": {"event": "whatif"}}, {"tool": "plants_you_cant_lose", "args": {"avoid_event": "whatif"}}]
    body = {"duns": "55555555", "on_date": "2024-09-26", "probes": probes}
    first = client.post("/api/what-if", json=body).json()
    second = client.post("/api/what-if", json=body).json()  # the same copy serves the next call
    assert first == second == what_if("55555555", "2024-09-26", probes, store=store, today=TODAY)
    assert first["during"][0]["rows"] and first["after"][0]["rows"] == []
    assert hashlib.sha256(store.read_bytes()).hexdigest() == before
    assert client.post("/api/what-if", json={"duns": "999999999"}).json()["error"] == "no plant with DUNS 999999999 in the store"
    assert client.post("/api/what-if", json={"duns": "55555555", "probes": [{"tool": "x"}] * 7}).status_code == 400


def test_docs_and_site_are_served(client):
    assert client.get("/api/docs").status_code == 200
    paths = client.get("/api/openapi.json").json()["paths"]
    assert {"/api/health", "/api/tools", "/api/tools/{name}", "/api/cypher", "/api/what-if"} <= set(paths)
    assert client.get("/").status_code == 200 and client.get("/wasm/rxtwin.js").status_code == 200
    assert client.get("/api/health").headers["cache-control"] == "no-store"


def test_rate_limit_and_cors(store):
    app = create_app(store, web_root=None, today=TODAY, rate=(3, 60.0), site_origin="https://rxtwin.example")
    try:
        with TestClient(app) as c:
            codes = [c.get("/api/health").status_code for _ in range(4)]
            assert codes == [200, 200, 200, 429]
            r = c.get("/api/health")
            assert r.json()["kind"] == "RateLimited" and int(r.headers["retry-after"]) >= 1
            assert r.headers["x-rxtwin-api"] == "1"
        with TestClient(create_app(store, web_root=None, today=TODAY, site_origin="https://rxtwin.example")) as c:
            ok = c.options("/api/tools", headers={"Origin": "https://rxtwin.example", "Access-Control-Request-Method": "GET"})
            bad = c.options("/api/tools", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
            assert ok.headers.get("access-control-allow-origin") == "https://rxtwin.example"
            assert "access-control-allow-origin" not in bad.headers
    finally:
        app.state.shutdown()


# ---------- browser: the same calls through rxtwin.js on both engines ----------

CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
STORE = ROOT / "store" / "rxtwin.rl"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.skipif(CHROME is None or not (ROOT / "tests" / "wasm" / "node_modules" / "puppeteer-core").exists() or not STORE.exists(),
                    reason="needs Chrome, `npm install` in tests/wasm and store/rxtwin.rl")
def test_browser_gets_the_same_hash_from_wasm_and_the_api(tmp_path):
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "rxtwin.api", "--port", str(port)], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(300):
            try:
                if requests.get(f"{base}/api/health", timeout=1).status_code == 200:
                    break
            except requests.ConnectionError:
                time.sleep(0.1)
        calls = [
            {"tool": "check_against_event", "args": {"ndc": "0942-0641", "event": "helene-2024"}},
            {"tool": "check_backup", "args": {"current_ndc": "0942-0641", "candidate_ndc": "14537-820", "on_date": "2024-09-26"}},
            {"tool": "plant_exposure", "args": {"plant": "093132819", "on_date": "2023-07-19"}},
            {"tool": "nearest_independent_source", "args": {"ndc": "0942-0641", "avoid_event": "helene-2024"}},
            {"tool": "find_product", "args": {"text": "anticoagulant"}},
            {"tool": "label_history", "args": {"ndc": "0942-0641"}},
            {"tool": "plants_you_cant_lose", "args": {"avoid_event": "rocky-mount-2023"}},
            {"tool": "outage_impact", "args": {"event": "rocky-mount-2023"}},
            {"tool": "who_makes", "args": {"ndc": "0942-0641"}},
            {"tool": "neighbours", "args": {"key": "0942-0641", "on_date": "2025-11-26"}},
            {"tool": "neighbours", "args": {"key": "S059140764"}},
            {"tool": "who_makes", "args": {"ndc": ""}},
            {"op": "readCypher", "statement": "MATCH (e:Event) RETURN e.id AS id, e.date AS date ORDER BY id"},
            {"op": "readCypher", "statement": "CREATE (:X)"},
            {"op": "whatIf", "request": {"duns": "093132819", "on_date": "2023-07-19", "probes": [{"tool": "outage_impact", "args": {"event": "whatif"}}]}},
        ]
        calls_path = tmp_path / "calls.json"
        calls_path.write_text(json.dumps(calls))
        p = subprocess.run(["node", str(ROOT / "tests" / "wasm" / "api_parity.mjs"), base, str(calls_path), TODAY],
                           capture_output=True, text=True, timeout=300, env={**os.environ, "CHROME": CHROME})
        assert p.returncode == 0, p.stderr
        out = json.loads(p.stdout)
    finally:
        proc.terminate()
        proc.wait(timeout=20)
    assert out["auto_backend"] == "api" and out["after_switch"] == "wasm"
    assert out["auto_meta"]["graph_sha256"] == out["wasm_meta"]["graph_sha256"]
    for c, w, a in zip(calls, out["wasm"], out["api"]):
        if "error" in w:
            assert w == a, c  # the same refusal text and kind
            continue
        if c.get("op") == "readCypher":
            assert (w.get("refused"), w.get("query_type"), w.get("rows"), w.get("rows_sha256")) == \
                   (a.get("refused"), a.get("query_type"), a.get("rows"), a.get("rows_sha256")), c
            continue
        if c.get("op") == "whatIf":
            assert w == a, c
            continue
        assert w["rows_sha256"] == a["rows_sha256"], c
        assert {k: v for k, v in w.items() if k != "elapsed_ms"} == {k: v for k, v in a.items() if k != "elapsed_ms"}, c
    assert out["via_active"]["rows_sha256"] == out["api"][8]["rows_sha256"]
    # Chrome logs every 4xx as a console error. Exactly two are expected: the deliberate bad-input call and
    # the favicon request of the JSON page the test opens. Anything else (a missing module, a failed call) fails.
    assert sorted(out["bad_responses"]) == ["400 /api/tools/who_makes", "404 /favicon.ico"], out["bad_responses"]
    errors = [line for line in out["console"] if line.startswith(("error", "pageerror"))]
    assert all("Failed to load resource" in line for line in errors) and len(errors) == 2, out["console"]
