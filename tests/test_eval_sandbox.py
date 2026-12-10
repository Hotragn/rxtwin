"""Arm C sandbox: persistent state, DuckDB, no network, time limit, restart."""
import pandas as pd
import pytest

from eval.arms.sandbox import SandboxToolset


@pytest.fixture()
def sb():
    t = SandboxToolset({"product": pd.DataFrame({"id": ["0942-0641"], "labeler_id": ["L1"]})}, call_timeout_s=5)
    t.reset()
    yield t
    t.close()


def test_state_persists_and_duckdb_works(sb):
    assert sb.call("run_python", {"code": "x = 41"}).get("error") is None
    assert sb.call("run_python", {"code": "print(x + 1)"})["rows"] == ["42\n"]
    out = sb.call("run_python", {"code": "print(duckdb.sql('select id from product').fetchall())"})
    assert out["rows"] == ["[('0942-0641',)]\n"]
    assert len(out["rows_sha256"]) == 64


def test_no_network(sb):
    if not sb.network_off:
        pytest.skip("unshare not available")
    out = sb.call("run_python", {"code": "import socket; s=socket.socket(); s.settimeout(2); print(s.connect_ex(('1.1.1.1', 53)))"})
    assert out["rows"][0].strip() != "0"


def test_timeout_restarts(sb):
    sb.timeout = 2
    assert "timed out" in sb.call("run_python", {"code": "while True: pass"})["error"]
    assert sb.call("run_python", {"code": "print('back')"})["rows"] == ["back\n"]
