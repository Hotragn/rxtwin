"""Relate's own MCP server (`relate serve --read-only --mcp stdio|PORT`) on our store: the free-form surface
that sits beside RxTwin's typed MCP server."""
import json
import socket
import subprocess
import time
from pathlib import Path

import anyio
import pytest
import requests
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from rxtwin.build import build_store

CSV = Path(__file__).parent / "fixtures" / "csv"
READ = "MATCH (p:Product)-[:MADE_AT]->(s:Site {duns: '023648251'}) RETURN p.id AS ndc"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("serve") / "fixture.rl"
    build_store(CSV, path)
    return path


def test_relate_serve_mcp_stdio(store):
    async def run():
        params = StdioServerParameters(command="relate", args=["serve", "--read-only", "--mcp", "stdio", "--database", str(store)])
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as s:
                init = await s.initialize()
                tools = {t.name: t for t in (await s.list_tools()).tools}
                read = await s.call_tool("read_cypher", {"statement": READ})
                write = await s.call_tool("read_cypher", {"statement": "CREATE (:X)"})
                schema = await s.call_tool("get_schema", {})
                return init, tools, read, write, schema
    init, tools, read, write, schema = anyio.run(run)
    assert (init.server_info.name, init.server_info.version) == ("relate-mcp", "1.6.0")
    assert set(tools) == {"read_cypher", "get_schema"}  # no write_cypher on a read-only serve
    assert not read.is_error and json.loads(read.content[0].text)["rows"] == [{"ndc": "00003-001"}]
    assert write.is_error
    assert "MADE_AT" in schema.content[0].text


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_relate_serve_mcp_http_with_auth(store):
    port = free_port()
    proc = subprocess.Popen(["relate", "serve", "--read-only", "--mcp", str(port), "--auth", "judge:check", "--database", str(store)],
                            stderr=subprocess.PIPE, text=True)
    url = f"http://127.0.0.1:{port}/"
    headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def rpc(method, params=None, auth=("judge", "check")):
        return requests.post(url, auth=auth, headers=headers, timeout=10,
                             json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    try:
        for _ in range(50):
            try:
                if rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                      "clientInfo": {"name": "rxtwin-test", "version": "0"}}).status_code == 200:
                    break
            except requests.ConnectionError:
                time.sleep(0.1)
        tools = [t["name"] for t in rpc("tools/list").json()["result"]["tools"]]
        read = rpc("tools/call", {"name": "read_cypher", "arguments": {"statement": READ}}).json()["result"]
        write = rpc("tools/call", {"name": "read_cypher", "arguments": {"statement": "CREATE (:X)"}}).json()["result"]
        unauth = rpc("tools/list", auth=None)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    assert sorted(tools) == ["get_schema", "read_cypher"]
    assert json.loads(read["content"][0]["text"])["rows"] == [{"ndc": "00003-001"}]
    assert write["isError"] is True
    assert unauth.status_code == 401
