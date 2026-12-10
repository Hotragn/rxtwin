"""A real MCP client starts the server over stdio, lists the tools and calls them."""
import json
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
                  "nearest_independent_source", "label_history", "plants_you_cant_lose", "outage_impact", "read_cypher"}


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("mcp") / "fixture.rl"
    build_store(CSV, path)
    return path


async def session_run(store, calls):
    params = StdioServerParameters(command=sys.executable, args=["-m", "rxtwin.mcp_server", str(store)], cwd=str(ROOT))
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            init = await session.initialize()
            listed = await session.list_tools()
            results = []
            for name, args in calls:
                r = await session.call_tool(name, args)
                results.append(json.loads(r.content[0].text))
            return init, listed, results


def test_handshake_list_and_call(store):
    init, listed, results = anyio.run(session_run, store, [
        ("check_backup", {"current_ndc": "0001-0001", "candidate_ndc": "0002-0002"}),
        ("nearest_independent_source", {"ndc": "0001-0001", "avoid_event": "fixture-flood"}),
        ("read_cypher", {"statement": "MATCH (n) DETACH DELETE n"}),
        ("read_cypher", {"statement": "MATCH (p:Product) RETURN count(p) AS n"}),
        ("who_makes", {"ndc": ""}),
    ])
    assert init.server_info.name == "rxtwin"
    tools = {t.name: t for t in listed.tools}
    assert set(tools) == EXPECTED_TOOLS
    assert all(t.annotations.read_only_hint for t in tools.values())
    assert results[0]["verdict"] == "SAME_PLANT"
    assert results[1]["rows"][0]["candidate_ndc"] == "0005-0005"
    assert results[2]["refused"] is True and results[2]["query_type"] == "w"
    assert results[3]["rows"] == [{"n": 13}]
    assert "error" in results[4]
