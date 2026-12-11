"""Site-only templates (rxtwin/templates_site.json): the explorer's bounded neighbourhood, on the fixture store.
The same templates run in WASM (tests/test_tools_wasm.py) and through the API (tests/test_api.py)."""
import hashlib
import json
from pathlib import Path

import pytest

from rxtwin import site_templates
from rxtwin.build import build_store
from rxtwin.guard import Guard
from rxtwin.tools import SPEC, Tools, ToolInputError, template_id

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "tests" / "fixtures" / "csv"
TODAY = "2026-12-10"
site_templates.install()


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("site") / "fixture.rl"
    build_store(CSV, path)
    return path


@pytest.fixture(scope="module")
def tools(store):
    t = Tools(store, today=TODAY)
    yield t
    t.close()


def test_site_templates_do_not_touch_the_frozen_files():
    templates = json.loads((ROOT / "rxtwin" / "templates.json").read_text())
    assert not set(site_templates.SITE_TOOLS) & (set(templates["tools"]) | set(templates.get("aliases", {})))
    assert "neighbours" not in templates["tools"]
    manifest = json.loads((ROOT / "eval" / "manifest.json").read_text())["files"]
    for f in ("rxtwin/templates.json", "rxtwin/tools.py"):
        assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == manifest[f], f


def test_merged_spec_is_templates_json_plus_site_templates():
    merged = site_templates.merged_spec()
    templates = json.loads((ROOT / "rxtwin" / "templates.json").read_text())
    assert set(merged["tools"]) == set(templates["tools"]) | set(site_templates.SITE_TOOLS)
    assert merged["tools"]["neighbours"]["cypher"] == SPEC["tools"]["neighbours"]["cypher"]
    assert template_id("neighbours").startswith("neighbours@")


def test_every_site_template_is_a_pure_read(store):
    g = Guard(store)
    try:
        for name in site_templates.SITE_TOOLS:
            cypher = "\n".join(site_templates.SITE["tools"][name]["cypher"])
            assert g.conn.classify(cypher, {}).query_type == "r", name
    finally:
        g.close()


def test_neighbours_of_a_product_with_a_dated_label_change(tools):
    before = tools.run("neighbours", {"key": "0006-0006", "on_date": "2024-01-01"})
    after = tools.run("neighbours", {"key": "0006-0006", "on_date": "2025-01-01"})
    for res in (before, after):
        assert res["verdict"] == "FOUND" and res["rows"][0]["label"] == "Product" and res["rows"][0]["key"] == "0006-0006"
        assert res["rows"][0]["properties"]["id"] == "0006-0006"
    made = lambda res: [(r["neighbour"]["key"], r["rel"]["version"], r["in_force"]) for r in res["rows"] if r["rel_type"] == "MADE_AT"]
    # In force first, then newest label first.
    assert made(before) == [("S012345678", 1, True), ("S066666666", 2, False)]
    assert made(after) == [("S066666666", 2, True), ("S012345678", 1, False)]
    rel = [r["rel"] for r in after["rows"] if r["rel_type"] == "MADE_AT"][0]
    assert (rel["from"], rel["to"], rel["setid"], rel["ops"]) == ("2024-06-01", "9999-12-31", "set-six", ["manufacture"])


def test_neighbours_limit_is_per_group_and_reports_the_total(tools):
    res = tools.run("neighbours", {"key": "S012345678", "limit": 2})
    groups = {}
    for r in res["rows"]:
        groups.setdefault((r["rel_type"], r["direction"]), []).append(r["group_total"])
    made_in = groups[("MADE_AT", "in")]
    assert len(made_in) == 2 and made_in[0] > 2
    assert all(len(v) <= 2 and len(set(v)) == 1 for v in groups.values())
    assert ("HIT", "in") in groups and ("REGISTERED_BY", "out") in groups


def test_neighbours_finds_every_kind_of_key(tools):
    for key, label in (("00003-001", "Product"), ("00003-0001", "Product"), ("S012345678", "Site"),
                       ("fixture-flood", "Event"), ("FIXTURE-FLOOD", "Event"), ("ACD-A|INJ", "Drug"),
                       ("L001000001", "Labeler")):
        res = tools.run("neighbours", {"key": key})
        assert res["verdict"] == "FOUND" and res["rows"][0]["label"] == label, key


def test_neighbours_not_found_and_bad_input(tools):
    res = tools.run("neighbours", {"key": "no-such-node"})
    assert res["verdict"] == "NOT_FOUND" and res["note"] == "No node in the store has that key."
    assert len(res["rows"]) == 1 and res["rows"][0]["key"] is None
    with pytest.raises(ToolInputError):
        tools.run("neighbours", {"key": " "})
    with pytest.raises(ToolInputError):
        tools.run("neighbours", {"key": "0001-0001", "limit": "many"})
    assert tools.run("neighbours", {"key": "S012345678", "limit": 1000})["args"]["limit"] == 100
