"""Relate WASM 1.6.0 features the browser module relies on, checked in Node and in headless Chrome
(tests/wasm/features_core.mjs): readOnly refuses a write, setStatementTimeout cancels a runaway read,
begin/rollback/commit, classify runs nothing, and the engine reports Relate 1.6.0."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WASM = ROOT / "tests" / "wasm"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


def check(out):
    assert out["read_only"] == {"error": "semantic error: AccessMode: Writing in read access mode not allowed. Attempted write to neo4j",
                                "written": 0}
    assert out["timeout"]["error"] == "query timed out after 200ms"
    assert out["timeout"]["ms"] < 5000  # the same read runs for tens of seconds without the timeout
    assert out["timeout"]["after"] == [{"one": 1}]
    assert out["transactions"] == {"inside": 1, "after_rollback": 0, "after_commit": 1}
    assert out["classify"] == {"MATCH (n) RETURN n": "r", "CREATE (:Q)": "w", "MERGE (q:Q) RETURN q": "rw",
                               "CREATE INDEX FOR (n:N) ON (n.i)": "s",
                               "MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1": "rw"}
    assert out["classify_ran_nothing"] == 0
    assert {"name": "Relate", "versions": ["1.6.0"]} in out["components"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_wasm_features_in_node():
    p = subprocess.run(["node", str(WASM / "features_node.mjs")], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    check(json.loads(p.stdout))


@pytest.mark.skipif(CHROME is None or not (WASM / "node_modules" / "puppeteer-core").exists(),
                    reason="needs Chrome and `npm install` in tests/wasm")
def test_wasm_features_in_headless_chrome():
    p = subprocess.run(["node", str(WASM / "features_browser.mjs")], capture_output=True, text=True, timeout=180,
                       env={**os.environ, "CHROME": CHROME})
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert "HeadlessChrome" in out["user_agent"]
    check(out)
