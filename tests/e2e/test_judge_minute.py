"""The judge's minute from team/briefs/site.md, as an acceptance test.

Serves web/ over plain http, runs tests/e2e/minute.mjs (hooks in tests/e2e/HOOKS.md), and checks
what it saw against the Python tools on store/rxtwin.rl.

Run:  (cd tests/e2e && npm ci) && .venv/bin/python -m pytest -m slow tests/e2e/test_judge_minute.py -q
Firefox too: FIREFOX=/path/to/firefox (the browser runs once per browser named in QA_BROWSERS, default "chrome").
Screenshots go to $QA_SHOTS (default: a temp folder).
"""
import functools
import http.server
import json
import os
import shlex
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from rxtwin.tools import Tools, rows_sha256

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
STORE = ROOT / "store" / "rxtwin.rl"
HERE = Path(__file__).resolve().parent
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
BROWSERS = [b for b in os.environ.get("QA_BROWSERS", "chrome").split(",") if b]
PAGES = ["/", "case/", "app/", "eval/", "docs/", "judges/"]
PRESETS = {
    "fenwal-helene": {"verdict": "SAME_PLANT"},
    "arteriocyte-terumo": {"verdict": "SAME_PLANT"},
    "rocky-mount": {},
}

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("node") is None or CHROME is None or not (HERE / "node_modules" / "puppeteer-core").exists(),
                       reason="needs node, Chrome and `npm ci` in tests/e2e"),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if (WEB / "data" / "graph.json").exists():
        return WEB
    from rxtwin.export import write_export
    copy = tmp_path_factory.mktemp("web") / "web"
    shutil.copytree(WEB, copy, ignore=shutil.ignore_patterns("node_modules"))
    write_export(copy / "data" / "graph.json", STORE)
    return copy


@pytest.fixture(scope="module", params=BROWSERS)
def seen(request, site, tmp_path_factory):
    which = request.param
    if which == "firefox" and not os.environ.get("FIREFOX"):
        pytest.skip("set FIREFOX=/path/to/firefox")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    shots = Path(os.environ.get("QA_SHOTS") or tmp_path_factory.mktemp("shots"))
    try:
        proc = subprocess.run(["node", str(HERE / "minute.mjs"), f"http://127.0.0.1:{server.server_port}/", str(shots), which],
                              capture_output=True, text=True, timeout=1200, env={**os.environ, "CHROME": CHROME})
    finally:
        server.shutdown()
    assert proc.returncode == 0, proc.stderr[-3000:]
    data = json.loads(proc.stdout)
    (shots / f"minute-run-{which}.json").write_text(json.dumps(data, indent=1))
    return data


@pytest.fixture(scope="module")
def py():
    try:  # the site and v2 templates (shared_plant_scale and the rest), as the CLI loads them (rxtwin/cli.py)
        from rxtwin import templates_v2
        templates_v2.install()
    except ImportError:
        pass
    tools = Tools(STORE)
    yield tools
    tools.close()


def check_cards(cards, py):
    """Every card that names its call must hash the same as Python on the same call."""
    checked = 0
    for c in cards:
        if c["tool"] and isinstance(c["args"], dict) and c["hash"]:
            r = py.run(c["tool"], c["args"])
            assert c["hash"] == r["rows_sha256"], (c["tool"], c["args"], c["hash"], r["rows_sha256"])
            if c["verdict"] and r.get("verdict"):
                assert c["verdict"] == r["verdict"], (c["tool"], c["args"])
            checked += 1
    return checked


# ---- 1. First screen

def test_first_screen_shows_the_fenwal_verdict_without_a_click(seen, py):
    first = seen["first"]
    assert first["status"] in (200, 304)
    assert first["first_verdict_s"] is not None and first["first_verdict_s"] <= 10, first["first_verdict_s"]
    fenwal = [c for c in first["results"] if c["verdict"] == "SAME_PLANT"]
    assert fenwal, first["results"]
    assert check_cards(first["results"], py) >= 1


def test_first_screen_goes_live(seen):
    assert seen["first"]["engine"]["mode"] == "live", seen["first"]["engine"]


# ---- 2. Presets and "Check your own"

@pytest.mark.parametrize("where", ["/", "app/"])
def test_three_presets_run_live_and_match_python(seen, py, where):
    p = seen["presets"][where]
    assert set(PRESETS) <= set(p["ids"]), p["ids"]
    for pid, want in PRESETS.items():
        cards = p["runs"][pid]
        assert check_cards(cards, py) >= 1, (pid, cards)
        if want.get("verdict"):
            assert any(c["verdict"] == want["verdict"] for c in cards), (pid, cards)


def test_check_your_own_finds_fenwal(seen, py):
    own = seen["presets"]["app/"]["own"]
    assert isinstance(own, list) and own, own
    assert any(isinstance(c["args"], dict) and "0942-0641" in json.dumps(c["args"]) for c in own), own
    check_cards(own, py)


# ---- 4. How this was answered

def test_every_result_says_how_it_was_answered(seen):
    cards = [c for runs in seen["presets"]["app/"]["runs"].values() for c in runs]
    assert cards
    for c in cards:
        assert c["how"] and c["cypher"] and "MATCH" in c["cypher"].upper(), c
        assert c["relate_command"] and c["relate_command"].startswith("relate "), c
        assert c["mcp_call"], c


def test_copied_relate_command_gives_the_same_rows(seen):
    """The judge pastes the command in a terminal at the repo root and gets the same rows (same hash)."""
    card = seen["presets"]["app/"]["runs"]["fenwal-helene"][0]
    cmd = card["relate_command"]
    argv = shlex.split(cmd)
    assert argv[0] == "relate" and "--read-only" in argv, cmd
    if "--mode" not in argv:
        argv += ["--mode", "jsonl"]
    proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    rows = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    assert rows, proc.stdout[:500]
    assert rows_sha256(rows) == card["hash"], "rows from the copied command hash differently from the page"


# ---- 3. Explorer and date slider

def test_explorer_draws_the_path_and_expands_a_node(seen):
    ex = seen["explorer"]
    assert ex["present"], "no explorer"
    keys = {n["key"] for n in ex["nodes_before"]}
    assert {"P0942-0641", "S059140764"} <= keys, keys
    assert ex.get("props"), "clicking a node shows no properties"
    assert len(ex.get("nodes_after", [])) > len(ex["nodes_before"]), "expand added no nodes"


def test_date_slider_moves_fenwal_from_v6_to_v7_on_2025_11_26(seen):
    ex = seen["explorer"]
    def versions(edges):
        return {e.get("version") for e in edges if e.get("type") == "MADE_AT" and str(e.get("setid", "")).startswith("ab19b011")}
    assert "6" in versions(ex["edges_2025_11_25"]) and "7" not in versions(ex["edges_2025_11_25"]), ex["edges_2025_11_25"]
    assert "7" in versions(ex["edges_2025_11_26"]) and "6" not in versions(ex["edges_2025_11_26"]), ex["edges_2025_11_26"]


# ---- 5. Cypher console

def test_console_refuses_writes_with_relates_query_type(seen):
    con = seen["console"]
    assert con["present"], "no console"
    assert con["create"]["refused"] == "true" and con["create"]["query_type"] == "w", con["create"]
    assert con["detach"]["refused"] == "true", con["detach"]
    assert con["read"]["refused"] != "true" and "Baxter" in con["read"]["text"], con["read"]


def test_console_has_five_examples_that_run(seen):
    con = seen["console"]
    assert len(con["examples"]) == 5, con["examples"]
    assert all(r["refused"] != "true" and r["text"] for r in con["example_runs"]), con["example_runs"]


# ---- Every page

@pytest.mark.parametrize("page", PAGES)
def test_page_loads_clean_at_both_widths(seen, page):
    rec = seen["pages"][page]
    for w, r in rec.items():
        assert r["status"] in (200, 304), (page, w, r["status"])
        assert r["log"]["pageErrors"] == [] and r["log"]["console"] == [] and r["log"]["http"] == [], (page, w, r["log"])
        assert r["overflow_x"] <= 0, (page, w, r["overflow_x"])
        if "axe" in r:
            assert r["axe"] == [], (page, r["axe"])


def test_app_console_log_is_clean(seen):
    log = seen["app_log"]
    assert log["pageErrors"] == [] and log["console"] == [], log


# ---- Keyboard only

@pytest.mark.parametrize("page", PAGES)
def test_keyboard_reaches_the_page_with_visible_focus(seen, page):
    k = seen["pages"][page]["1440"]["keyboard"]
    assert k["n"] >= 3, k
    assert not k["stuck"], k
    assert k["no_ring"] == [], k["no_ring"]
    assert k["offscreen"] == [], k["offscreen"]


@pytest.mark.parametrize("where", ["/", "app/"])
def test_a_preset_runs_with_the_keyboard_alone(seen, py, where):
    kp = seen["keyboard_preset"][where]
    assert kp["found"], "Tab never reached the Arteriocyte preset"
    assert kp["result"] and kp["result"]["verdict"] == "SAME_PLANT", kp
    check_cards([kp["result"]], py)
