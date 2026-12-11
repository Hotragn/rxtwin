"""ml's contract for arm E2 (team/out/ml.md, Fri 14:10): rxtwin/tools_v2.Tools answers every v1 tool exactly as
rxtwin.tools.Tools does, adds the v2 tools, changes nothing global, and agent_specs() fits typed_specs()."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "store" / "rxtwin.rl"
TODAY = "2026-12-10"
pytestmark = pytest.mark.skipif(not STORE.exists(), reason="needs the real store")

V1_CALLS = [
    ("find_product", {"text": "heparin", "limit": 5}), ("who_makes", {"ndc": "0942-0641"}),
    ("check_backup", {"current_ndc": "0942-0641", "candidate_ndc": "0338-0049"}),
    ("check_against_event", {"ndc": "0942-0641", "event": "helene-2024"}), ("plant_exposure", {"plant": "093132819"}),
    ("nearest_independent_source", {"ndc": "0942-0641", "avoid_event": "helene-2024", "limit": 3}),
    ("label_history", {"ndc": "0942-0641"}), ("plants_you_cant_lose", {"limit": 3}),
    ("outage_impact", {"event": "rocky-mount-2023"}),
]


def test_v1_calls_are_unchanged_and_nothing_global_moves():
    # A fresh interpreter, so no other test has installed anything into rxtwin.tools first.
    code = f"""
import json, copy
from rxtwin import tools
spec0, norm0 = copy.deepcopy(tools.SPEC), tools.normalize
calls = {json.dumps(V1_CALLS)}
a = tools.Tools({str(STORE)!r}, today={TODAY!r})
want = [a.run(n, x) for n, x in calls]
from rxtwin import tools_v2
b = tools_v2.Tools({str(STORE)!r}, today={TODAY!r})
got = [b.run(n, x) for n, x in calls]
b.run("check_list", {{"ndcs": ["0942-0641"]}})
print(json.dumps({{"same": got == want, "spec": tools.SPEC == spec0, "normalize": tools.normalize is norm0,
                  "v2_in_spec": "check_list" in tools.SPEC["tools"]}}))
"""
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, timeout=300)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout.strip().splitlines()[-1]) == {"same": True, "spec": True, "normalize": True, "v2_in_spec": False}


def test_v2_tools_give_the_same_answers_as_the_installed_product():
    from rxtwin import templates_v2, tools_v2
    from rxtwin.tools import Tools
    a = tools_v2.Tools(STORE, today=TODAY)
    calls = [("check_list", {"ndcs": ["0942-0641,", "0338-0049", "nope"], "event": "helene-2024"}),
             ("store_summary", {"measure": "top_plants", "limit": 5}), ("drug_labelers", {"drug": "heparin", "limit": 3}),
             ("lookup_product", {"text": "NDC 0942-0641"})]
    mine = [a.run(n, x) for n, x in calls]
    templates_v2.install()
    b = Tools(STORE, today=TODAY)
    assert [b.run(n, x) for n, x in calls] == mine
    assert all(r["rows"] and len(r["rows_sha256"]) == 64 for r in mine)


def test_agent_specs_fit_typed_specs_and_e2_runs():
    from rxtwin import tools_v2
    from rxtwin.agent.toolsets import typed_specs
    specs = tools_v2.agent_specs()
    v1 = typed_specs()
    assert [s["name"] for s in specs] == ["check_list", "store_summary", "drug_labelers", "lookup_product"]
    assert not {s["name"] for s in specs} & {s["name"] for s in v1}
    for s in specs:
        assert set(s) == {"name", "description", "parameters"} and s["parameters"]["type"] == "object"
        assert set(s["parameters"]["required"]) <= set(s["parameters"]["properties"])
        json.dumps(s)
    by = {s["name"]: s for s in specs}
    assert by["check_list"]["parameters"]["properties"]["ndcs"]["type"] == "array"
    assert by["store_summary"]["parameters"]["properties"]["measure"]["enum"][0] == "totals"
    sys.path.insert(0, str(ROOT))
    from eval.run_v2 import E2Toolset
    e2 = E2Toolset(str(STORE), today=TODAY)
    try:
        assert e2.call("store_summary", {"measure": "products_in_force"})["rows"][0]["value"] > 0
        assert e2.call("check_list", {"ndcs": ["x"] * 0})["error"].startswith("ToolInputError")
        assert e2.call("who_makes", {"ndc": "0942-0641"})["rows"][0]["ndc"] == "0942-0641"
    finally:
        e2.close()
