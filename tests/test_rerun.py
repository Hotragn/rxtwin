"""Every tool reply carries the parameters bound to its template. Rerunning the reply's Cypher with them
through the Relate CLI, on the committed store, gives rows with the same rows_sha256."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from rxtwin import site_templates, templates_v2  # noqa: F401
from rxtwin.rerun import relate_command, run_with_params
from rxtwin.tools import SPEC, Tools, rows_sha256

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "store" / "rxtwin.rl"
TODAY = "2026-12-10"
RELATE = shutil.which("relate")

pytestmark = pytest.mark.skipif(not STORE.exists() or RELATE is None, reason="needs store/rxtwin.rl and the relate CLI")

CALLS = [
    ("find_product", {"text": "sodium chloride", "limit": 5}),
    ("find_product", {"text": "0942-0641"}),
    ("who_makes", {"ndc": "0942-0641"}),
    ("who_makes", {"ndc": "0942-0641", "on_date": "2024-09-26"}),
    ("check_backup", {"current_ndc": "0942-0641", "candidate_ndc": "0338-0049"}),
    ("check_backup_list", {"pairs": [{"current": "0942-0641", "candidate": "0338-0049"}], "on_date": "2024-09-26"}),
    ("check_against_event", {"ndc": "0942-0641", "event": "helene-2024"}),
    ("plant_exposure", {"plant": "Fenwal"}),
    ("plant_exposure", {"plant": "093132819", "on_date": "2023-07-19"}),  # Rocky Mount: over the CLI's 100-row agent cap
    ("nearest_independent_source", {"ndc": "0942-0641", "avoid_event": "helene-2024", "limit": 5}),
    ("label_history", {"ndc": "0942-0641"}),
    ("plants_you_cant_lose", {"limit": 5}),
    ("outage_impact", {"event": "helene-2024"}),
    ("neighbours", {"key": "0942-0641", "on_date": "2025-11-26", "limit": 5}),
    ("neighbours", {"key": "helene-2024"}),
    ("check_list", {"ndcs": ["0942-0641", "0338-0049,", "99999-9999"], "event": "helene-2024"}),
    ("store_summary", {"measure": "top_plants", "limit": 5}),
    ("store_summary", {"measure": "products_naming_no_plant", "on_date": "2024-09-26"}),
    ("drug_labelers", {"drug": "heparin", "limit": 5}),
    ("lookup_product", {"text": "0942064102"}),
]
if "shared_plant_scale" in json.loads((Path(__file__).resolve().parents[1] / "rxtwin" / "templates_site.json").read_text())["tools"]:
    CALLS.append(("shared_plant_scale", {"limit": 10}))


@pytest.fixture(scope="module")
def tools():
    templates_v2.install()
    t = Tools(STORE, today=TODAY)
    yield t
    t.close()


@pytest.mark.parametrize("tool,args", CALLS, ids=[f"{t}-{i}" for i, (t, _) in enumerate(CALLS)])
def test_the_printed_relate_command_gives_the_same_hash(tools, tool, args):
    result = run_with_params(tools, tool, args)
    target = (SPEC["aliases"].get(tool) or {}).get("of", tool)
    cypher = "\n".join(SPEC["tools"][target]["cypher"])
    cmd = relate_command(cypher, result["params"], str(STORE))
    proc = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    rows = json.loads(proc.stdout)["data"]
    assert len(rows) == len(result["rows"]) and rows_sha256(rows) == result["rows_sha256"], (tool, args)
    assert result["params"]["today"] == TODAY
