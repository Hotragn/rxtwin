"""The judge's path through the page, end to end, in headless Chrome with a clean profile.

Serves web/ over plain http, runs tests/e2e/page.mjs once, and checks what it saw against
the Python tools on store/rxtwin.rl: every hash on the page must equal the Python hash.

Run:  (cd tests/e2e && npm ci) && .venv/bin/python -m pytest -m slow tests/e2e -q
Firefox: QA_BROWSER=firefox FIREFOX=/path/to/firefox (same checks; reduced motion is checked in Chrome only).
Screenshots go to $QA_SHOTS (default: a temp folder). QA uses docs/img/qa.
If web/data/graph.json is missing, the test exports the store into a copy of web/ first,
and test_graph_json_is_shipped fails, because a judge's clone would not have it.
"""
import functools
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from rxtwin.tools import Tools

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
STORE = ROOT / "store" / "rxtwin.rl"
HERE = Path(__file__).resolve().parent
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(shutil.which("node") is None or CHROME is None or not (HERE / "node_modules" / "puppeteer-core").exists(),
                       reason="needs node, Chrome and `npm ci` in tests/e2e"),
]

SAMPLE_PAIRS = [["14537-967", "0942-0641"], ["14537-820", "43203-852"], ["0942-0641", "14537-967"]]


def prefix(h):
    return (h or "").replace("...", "").replace("…", "").strip()[:10]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if (WEB / "data" / "graph.json").exists():
        return WEB
    from rxtwin.export import write_export
    copy = tmp_path_factory.mktemp("web") / "web"
    shutil.copytree(WEB, copy, ignore=shutil.ignore_patterns("node_modules"))
    write_export(copy / "data" / "graph.json", STORE)
    return copy


@pytest.fixture(scope="module")
def seen(site, tmp_path_factory):
    handler = functools.partial(QuietHandler, directory=str(site))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    shots = Path(os.environ.get("QA_SHOTS") or tmp_path_factory.mktemp("shots"))
    try:
        proc = subprocess.run(["node", str(HERE / "page.mjs"), f"http://127.0.0.1:{server.server_port}/case/", str(shots)],  # the worked example moved to /case/ (4dc1a5c)
                              capture_output=True, text=True, timeout=900, env={**os.environ, "CHROME": CHROME})
    finally:
        server.shutdown()
    assert proc.returncode == 0, proc.stderr[-3000:]
    data = json.loads(proc.stdout)
    data["_shots"] = str(shots)
    (shots / "page-run.json").write_text(json.dumps(data, indent=1))
    return data


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def py():
    tools = Tools(STORE)
    yield tools
    tools.close()


def test_graph_json_is_shipped_or_built_by_make_web():
    """A judge's clone must have the graph the page loads, or `make web` must build it first."""
    if (WEB / "data" / "graph.json").exists():
        return
    make = (ROOT / "Makefile").read_text()
    web_rule = make.split("\nweb:", 1)[1].split("\n\n", 1)[0] if "\nweb:" in make else ""
    assert "web-data" in web_rule or "export-json" in web_rule, "web/data/graph.json is missing and `make web` does not build it"


def test_graph_json_matches_the_store(site):
    graph = json.loads((site / "data" / "graph.json").read_text())
    assert graph["store_sha256"] == hashlib.sha256(STORE.read_bytes()).hexdigest(), "graph.json was exported from another store"


def test_engine_starts_live_with_the_store_counts(seen, site):
    graph = json.loads((site / "data" / "graph.json").read_text())
    final = seen["banners"][-1]
    assert "running in this tab" in final, final
    assert f"{graph['counts']['nodes']} nodes and {graph['counts']['relationships']} relationships" in final
    assert seen["ready_s"] < 15, seen["ready_s"]


def test_loading_banner_is_readable_text(seen):
    assert not any("[object Object]" in b for b in seen["banners"]), seen["banners"]


def test_console_is_clean(seen):
    for log in (seen["load_1440"], seen["after_1440"], seen["phone"]["log"]):
        assert log["pageErrors"] == []
        assert log["console"] == [], log["http"] or log["console"]


def test_axe_has_no_serious_or_critical_issue(seen):
    bad = [v for v in seen["axe"] if v["impact"] in ("serious", "critical")]
    assert bad == [], bad


def test_hero_verdict_and_hash_match_python(seen, py):
    r = py.run("check_against_event", {"ndc": "0942-0641", "event": "helene-2024", "on_date": "2024-09-26"})
    assert r["verdict"] == "SAME_PLANT"
    assert "SAME_PLANT" in seen["hero"]["result"]
    assert prefix(seen["hero"]["hashes"][0]) == r["rows_sha256"][:10]
    assert seen["hero"]["image"]["shown"] and seen["hero"]["image"]["loaded"], seen["hero"]["image"]


def test_path_diagram_has_no_null_or_glued_dates(seen):
    path = seen["hero"]["path"]
    assert "null" not in path
    for card in seen["bench"].values():
        if isinstance(card, dict) and card.get("text"):
            assert "null" not in card["text"], card["text"][:200]
            assert not any(f"{y}to " in card["text"] for y in ("-01", "-02", "-03", "-04", "-05", "-06", "-07", "-08", "-09", "-10", "-11", "-12",
                                                                 "-13", "-14", "-15", "-16", "-17", "-18", "-19", "-20", "-21", "-22", "-23",
                                                                 "-24", "-25", "-26", "-27", "-28", "-29", "-30", "-31")), card["text"][:200]


BENCH_CALLS = {
    "check_backup": ("check_backup", {"current_ndc": "0942-0641", "candidate_ndc": "14537-820", "on_date": "2024-09-26"}),
    "check_backup_arteriocyte": ("check_backup", {"current_ndc": "43203-852", "candidate_ndc": "14537-820"}),
    "check_against_event": ("check_against_event", {"ndc": "0942-0641", "event": "helene-2024", "on_date": "2024-09-26"}),
    "who_makes": ("who_makes", {"ndc": "0942-0641", "on_date": "2024-09-26"}),
    "nearest_independent_source": ("nearest_independent_source", {"ndc": "0942-0641", "avoid_event": "helene-2024", "on_date": "2024-09-26"}),
    "label_history": ("label_history", {"ndc": "0942-0641"}),
    "plant_exposure": ("plant_exposure", {"plant": "059140764", "on_date": "2024-09-26"}),
}


@pytest.mark.parametrize("key", list(BENCH_CALLS))
def test_tool_by_hand_matches_python(seen, py, key):
    tool, args = BENCH_CALLS[key]
    r = py.run(tool, args)
    card = seen["bench"][key]
    assert prefix(card["hash"]) == r["rows_sha256"][:10], (card["text"][:300], r["rows_sha256"])
    if r.get("verdict"):
        assert card["verdict"] == r["verdict"]


def test_tool_form_guards(seen):
    assert seen["bench"]["event_missing"]["text"] == "Pick the event to check against."
    assert seen["bench"]["nonsense_search"] == "No product matches."


def test_typed_ndc_replaces_an_earlier_pick(seen):
    """Pick one product, clear the box, type another NDC: the tool must run on what the box says."""
    assert 'who_makes(ndc="14537-820"' in (seen["bench"]["typed_not_picked"]["text"] or ""), seen["bench"]["typed_not_picked"]["text"][:200]


def test_backup_list_sample_matches_python(seen, py):
    r = py.run("check_backup_list", {"pairs": SAMPLE_PAIRS})
    page = seen["list"]["sample"]
    assert prefix(page["hash"]) == r["rows_sha256"][:10]
    v = r.get("verdicts") or {}
    verdicts = [v[str(i)] for i in range(len(SAMPLE_PAIRS))] if isinstance(v, dict) else list(v)
    assert [row[5].split("\n")[0] for row in page["rows"]] == verdicts


def test_backup_list_bad_input(seen):
    assert seen["list"]["bad_only"]["text"].startswith("No pairs found.")
    assert "Skipped lines 3, 4: not two NDCs." in seen["list"]["mixed"]["text"]
    assert len(seen["list"]["mixed"]["rows"]) == 2
    assert "NOT_FOUND" in seen["list"]["unknown_ndc"]["rows"][0][5]
    assert len(seen["list"]["tsv"]["rows"]) == 1


def test_backup_list_file_upload_and_download(seen):
    assert "0942-0641,14537-820" in seen["list"]["file_loaded"]
    assert len(seen["list"]["file"]["rows"]) == 2
    csv = seen["list"]["download"]
    assert csv and csv.splitlines()[0] == "pair,current_ndc,current_labeler,candidate_ndc,candidate_labeler,verdict,shared"
    assert len(csv.splitlines()) == 3


def test_what_if_outage_rolls_back(seen):
    w = seen["whatif"]
    assert any("hash for hash" in p for p in w["north_cove"]["rollback"]), w["north_cove"]
    assert w["bad_duns"]["text"].startswith("A DUNS number has nine digits")
    assert prefix(w["after_check"]["hash"]) == prefix(seen["hero"]["hashes"][0])


def test_keyboard_reaches_every_control_with_visible_focus(seen):
    stops = seen["keyboard"]
    ids = {s["id"] for s in stops}
    for need in ("bench-a", "bench-plant", "bench-event", "pairs", "pairs-file", "offline-plant"):
        assert need in ids, need
    labels = " ".join(s["label"] for s in stops)
    for need in ("Run in this tab", "Check every pair", "Take it offline", "Skip to"):
        assert need in labels, need
    # A date input's segments take focus without an outline on the input itself; Chrome draws it on the segment.
    hidden = [s["key"] for s in stops if not s["visible"] and s["type"] != "date"]
    assert hidden == [], hidden


def test_deep_links(seen):
    d = seen["deep"]
    assert d["?case=rocky-mount"]["kicker"].upper().startswith("PFIZER")
    assert d["?case=rocky-mount"]["rm_hidden"] is True
    assert d["?case=nonsense"]["title"] == "Different company. Same plant."
    assert d["#try"]["scrollY"] > 0
    assert d["?engine=sample"]["banner"].startswith("Sample data")
    for q, v in d.items():
        assert v["log"]["pageErrors"] == [], q


def test_phone_width_and_reduced_motion(seen):
    p = seen["phone"]
    assert p["overflow_x"] <= 0
    if os.environ.get("QA_BROWSER") == "firefox":
        return  # no reduced-motion emulation without CDP; the Chrome run checks it
    assert p["motion"]["n"] == 0, p["motion"]
    assert p["motion"]["scrollBehavior"] != "smooth"
