"""The recorded first-screen answers still match the store.

The home page shows web/data/recorded/<case>.json before the in-tab engine has loaded, then reruns
the call live and compares rows_sha256. This test reruns each recorded command on store/rxtwin.rl.
"""

import json
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RECORDED = sorted((ROOT / "web" / "data" / "recorded").glob("*.json"))


@pytest.mark.skipif(not (ROOT / "store" / "rxtwin.rl").exists(), reason="needs store/rxtwin.rl")
@pytest.mark.parametrize("path", RECORDED, ids=[p.stem for p in RECORDED])
def test_recorded_answer_matches_store(path):
    saved = json.loads(path.read_text())
    cmd = shlex.split(saved["_recorded"]["command"])
    assert cmd[:3] == ["python", "-m", "rxtwin"], cmd
    out = subprocess.run([sys.executable, *cmd[1:]], cwd=ROOT, capture_output=True, text=True, timeout=60, check=True).stdout
    fresh = json.loads(out)
    assert fresh["rows_sha256"] == saved["rows_sha256"]
    assert fresh.get("verdict") == saved.get("verdict")
    assert fresh["template_id"] == saved["template_id"]
