"""The adversarial sweep as tests (team/briefs/v2.md, second stream). Slow: deselected by default.

    .venv/bin/python -m pytest -m slow tests/e2e/test_adversarial.py -q

Runs tests/e2e/adversarial.py once on this checkout through the Python tools, the CLI, the API, MCP
and the page's engine in headless Chrome (add page-firefox with QA_SURFACES and FIREFOX), then checks
each case: a clean answer everywhere (no traceback, no 5xx), the same answer on every surface, and
what the case expects (a verdict, an error, a refusal, a timeout, or the same rows as another form).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from adversarial import CASES  # noqa: E402

pytestmark = pytest.mark.slow
SURFACES = os.environ.get("QA_SURFACES", "py,cli,api,mcp,page")


@pytest.fixture(scope="module")
def sweep(tmp_path_factory):
    if not (ROOT / "tests/e2e/node_modules").exists() and "page" in SURFACES:
        pytest.skip("run (cd tests/e2e && npm ci) first")
    out = tmp_path_factory.mktemp("adv") / "adv.json"
    subprocess.run([sys.executable, str(ROOT / "tests/e2e/adversarial.py"), str(ROOT), str(out), "--surfaces", SURFACES],
                   check=True, timeout=1800)
    return json.loads(out.read_text())


def comparable(a: dict) -> tuple:
    if a.get("refused"):
        return ("refused", a.get("query_type"))
    if a.get("rows_sha256") and not (a.get("error") and a.get("verdict") is None and not a.get("n_rows")):
        return ("rows", a.get("verdict"), a["rows_sha256"])
    if "timed out" in str(a.get("error", "")):
        return ("timeout",)
    msg = str(a.get("error", ""))
    return ("error", (msg[len("error: "):] if msg.startswith("error: ") else msg)[:60])  # the CLI prints "error: <message>"


def test_no_surface_broke(sweep):
    for s, answers in sweep["surfaces"].items():
        assert not any(k.startswith("_") and k not in ("_engine", "_pageErrors") for k in answers), (s, {k: v for k, v in answers.items() if k.startswith("_")})
    assert sweep["surfaces"].get("page", {}).get("_engine", "live") == "live"
    assert sweep["surfaces"].get("page", {}).get("_pageErrors", []) == []


def test_store_unchanged(sweep):
    assert sweep["store_sha256_before"] == sweep["store_sha256_after"]


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case(sweep, case):
    answers = {s: a[case["id"]] for s, a in sweep["surfaces"].items() if case["id"] in a}
    assert answers, "no surface answered"
    for s, a in answers.items():
        assert not a.get("traceback"), (s, a)
        assert int(a.get("status", 200)) < 500, (s, a)
        assert a.get("error") or a.get("note") or a.get("reason") or a.get("n_rows") or a.get("refused") is not None, (s, "blank answer", a)
    seen = {s: comparable(a) for s, a in answers.items()}
    assert len(set(seen.values())) == 1, f"surfaces disagree: {seen}"
    got = next(iter(seen.values()))
    exp = case["expect"].split("|")
    if case.get("equal"):
        py, other = sweep["surfaces"]["py"][case["id"]], sweep["surfaces"]["py"][case["equal"]]
        if py.get("core_sha") and py.get("core_sha") == other.get("core_sha"):
            return  # the same rows; only the column that echoes the typed input differs
        want = comparable(other)
        assert got == want, f"{case['what']}: {got} but {case['equal']} gives {want}"
    elif exp != ["clean"]:
        kinds = {"refused": got[0] == "refused", "error": got[0] == "error", "timeout": got[0] == "timeout",
                 "read": got[0] == "rows", "same": got[0] == "rows"}
        ok = any(kinds.get(e, got[0] == "rows" and got[1] == e) for e in exp)
        assert ok, f"{case['what']}: expected {case['expect']}, got {got}"
