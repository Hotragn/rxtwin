"""A real MCP client starts the server over stdio, lists the tools and calls them."""
import json
import os
import sys
from pathlib import Path

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from rxtwin.build import build_store

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "tests" / "fixtures" / "csv"

EXPECTED_TOOLS = {"find_product", "who_makes", "check_backup", "check_backup_list", "check_against_event", "plant_exposure",
                  "nearest_independent_source", "label_history", "plants_you_cant_lose", "outage_impact", "read_cypher",
                  "check_list", "store_summary", "drug_labelers", "lookup_product"}


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("mcp") / "fixture.rl"
    build_store(CSV, path)
    return path


def documented_params(store, cwd):
    """The README's `claude mcp add` line, from another folder, with no PYTHONPATH:
    <repo>/.venv/bin/python -m rxtwin serve-mcp --store <abs path>. `make setup` installs rxtwin editable."""
    return StdioServerParameters(command=sys.executable, args=["-m", "rxtwin", "serve-mcp", "--store", str(store)],
                                 env={"PATH": os.environ.get("PATH", "")}, cwd=str(cwd))


async def session_run(store, calls, cwd):
    params = documented_params(store, cwd)
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            init = await session.initialize()
            listed = await session.list_tools()
            results = []
            for name, args in calls:
                r = await session.call_tool(name, args)
                results.append(json.loads(r.content[0].text))
            return init, listed, results


def test_handshake_list_and_call(store, tmp_path):
    init, listed, results = anyio.run(session_run, store, [
        ("check_backup", {"current_ndc": "0001-0001", "candidate_ndc": "0002-0002"}),
        ("nearest_independent_source", {"ndc": "0001-0001", "avoid_event": "fixture-flood"}),
        ("read_cypher", {"statement": "MATCH (n) DETACH DELETE n"}),
        ("read_cypher", {"statement": "MATCH (p:Product) RETURN count(p) AS n"}),
        ("check_list", {"ndcs": ["0001-0001,", "nope"], "event": "fixture-flood"}),
        ("store_summary", {"measure": "totals"}),
        ("who_makes", {"ndc": ""}),
    ], tmp_path)
    assert init.server_info.name == "rxtwin"
    tools = {t.name: t for t in listed.tools}
    assert set(tools) == EXPECTED_TOOLS
    assert all(t.annotations.read_only_hint for t in tools.values())
    assert results[0]["verdict"] == "SAME_PLANT"
    assert results[1]["rows"][0]["candidate_ndc"] == "0005-0005"
    assert results[2]["refused"] is True and results[2]["query_type"] == "w"
    assert results[3]["rows"] == [{"n": 13}]
    assert [r["status"] for r in results[4]["rows"]] == ["NAMED", "NOT_FOUND"] and results[4]["rows"][0]["ndc"] == "0001-0001"
    assert {r["key"] for r in results[5]["rows"]} == {"Product", "Drug", "Labeler", "Site", "Registrant", "Event"}
    assert "error" in results[6]


def test_mcp_rows_match_the_python_tools(store, tmp_path):
    from rxtwin.tools import Tools
    _, _, results = anyio.run(session_run, store, [("plants_you_cant_lose", {"on_date": "2026-12-10"})], tmp_path)
    direct = Tools(store).plants_you_cant_lose("2026-12-10")
    assert results[0]["rows_sha256"] == direct["rows_sha256"]


def test_server_exits_cleanly_when_stdin_closes(store, tmp_path):
    """relate-db 1.6.0 panics if a connection owned by a worker thread is left to interpreter teardown."""
    import os
    import subprocess
    proc = subprocess.run([sys.executable, "-m", "rxtwin", "serve-mcp", "--store", str(store)], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=30, cwd=tmp_path, env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
    assert "panicked" not in proc.stderr
    assert "Traceback" not in proc.stderr
    assert proc.returncode == 0


def test_library_use_exits_cleanly(store, tmp_path):
    """build_server used from other code, never served: the connection still closes before exit."""
    import subprocess
    code = ("import anyio\nfrom rxtwin.mcp_server import build_server\n"
            f"s = build_server({str(store)!r})\n"
            "async def m():\n    print(len(await s.list_tools()))\n"
            "anyio.run(m)\n")
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, cwd=tmp_path)
    assert proc.stdout.strip() == "15"
    assert "panicked" not in proc.stderr and "Traceback" not in proc.stderr, proc.stderr
    assert proc.returncode == 0
