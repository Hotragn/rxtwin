"""A stdio MCP server with RxTwin's typed tools and the guarded read_cypher, over the store, read-only.

Add it to Claude Code from the repo root, after `make setup` (which installs rxtwin editable):
    claude mcp add rxtwin -- "$PWD/.venv/bin/python" -m rxtwin serve-mcp --store "$PWD/store/rxtwin.rl"
"""
from __future__ import annotations

import asyncio
import atexit
import threading
import concurrent.futures
import json
from pathlib import Path
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations
from pydantic import Field

from .guard import Guard
from .tools import DEFAULT_STORE, SPEC, ToolInputError, Tools

INSTRUCTIONS = """RxTwin answers one question for a hospital buyer: does this backup drug come from the same factory as the one that went down?

Graph: (Labeler)-[:LABELS]->(Product {id: NDC like '0942-0641'})-[:IS]->(Drug).
(Product)-[:MADE_AT {from, to, setid, version}]->(Site {duns})-[:REGISTERED_BY]->(Registrant).
A MADE_AT edge means one FDA label version named that site with a manufacture operation, in force from `from` to `to`.
(Drug)-[:SUBSTITUTE]-(Drug) is a therapeutic-class neighbour. (Event)-[:HIT]->(Site) is a plant loss.

Verdicts are computed by Cypher in the tools, never by you. Report them as returned:
SAME_PLANT, SAME_REGISTRANT, NO_SHARED_SOURCE, UNKNOWN (a label names no factory: say you cannot tell, never call it independent).
Start with find_product to get exact NDCs. Use read_cypher only when no typed tool fits; it refuses anything Relate does not classify as a read.
Event ids: helene-2024 (Baxter North Cove, 2024-09-26), rocky-mount-2023 (Pfizer Rocky Mount, 2023-07-19)."""

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

Ndc = Annotated[str, Field(description="Product NDC, e.g. '0942-0641'. Package NDCs and 10 or 11 digit forms are accepted.")]
Date = Annotated[str | None, Field(description="YYYY-MM-DD. Which label versions were in force on this date.")]
Event = Annotated[str | None, Field(description="Event id, e.g. 'helene-2024'.")]


def build_server(store: str | Path | None = None) -> MCPServer:
    from . import templates_v2
    templates_v2.install()  # the v2 tools and the NDC cleaning (templates.json itself stays frozen)
    owner = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="relate")
    state: dict = {}

    def _open():
        state["tools"] = Tools(store or DEFAULT_STORE)
        state["guard"] = Guard(conn=state["tools"].conn)

    def _close():
        tools = state.pop("tools", None)
        if tools is not None:
            tools.close()

    def shutdown():
        # A relate connection must be closed on the thread that opened it. If it is left to the
        # garbage collector at interpreter exit, relate-db 1.6.0 panics (docs/upstream/).
        if not state.get("closed"):
            state["closed"] = True
            owner.submit(_close).result()
            owner.shutdown(wait=True)

    owner.submit(_open).result()
    # Close before concurrent.futures stops its worker threads at exit. Plain atexit callbacks run after
    # that, when the owner thread can no longer take work. threading._register_atexit callbacks run in
    # reverse order of registration, so this one runs before the executor's own.
    register = getattr(threading, "_register_atexit", None)
    if register is not None:
        register(shutdown)
    else:
        atexit.register(shutdown)

    async def on_owner(fn, *args):
        def call():
            try:
                return fn(*args)
            except ToolInputError as e:
                return {"error": str(e)}
        result = await asyncio.wrap_future(owner.submit(call))
        return json.dumps(result, ensure_ascii=False)

    def desc(name: str) -> str:
        return (SPEC["tools"].get(name) or SPEC["aliases"][name])["description"]

    server = MCPServer(name="rxtwin", instructions=INSTRUCTIONS)
    server.rxtwin_shutdown = shutdown
    tool = lambda name: server.tool(name=name, description=desc(name), annotations=READ_ONLY)  # noqa: E731
    run = lambda name, args: on_owner(lambda: state["tools"].run(name, args))  # noqa: E731

    @tool("find_product")
    async def find_product(text: Annotated[str, Field(description="Drug name, labeler name or NDC")], limit: int = 10) -> str:
        return await run("find_product", {"text": text, "limit": limit})

    @tool("who_makes")
    async def who_makes(ndc: Ndc, on_date: Date = None) -> str:
        return await run("who_makes", {"ndc": ndc, "on_date": on_date})

    @tool("check_backup")
    async def check_backup(current_ndc: Ndc, candidate_ndc: Ndc, on_date: Date = None) -> str:
        return await run("check_backup", {"current_ndc": current_ndc, "candidate_ndc": candidate_ndc, "on_date": on_date})

    @tool("check_backup_list")
    async def check_backup_list(
        pairs: Annotated[list[list[str]], Field(description="List of [current_ndc, candidate_ndc] pairs")],
        on_date: Date = None,
    ) -> str:
        return await run("check_backup_list", {"pairs": pairs, "on_date": on_date})

    @tool("check_against_event")
    async def check_against_event(ndc: Ndc, event: Annotated[str, Field(description="Event id, e.g. 'helene-2024'")], on_date: Date = None) -> str:
        return await run("check_against_event", {"ndc": ndc, "event": event, "on_date": on_date})

    @tool("plant_exposure")
    async def plant_exposure(plant: Annotated[str, Field(description="9-digit DUNS of the plant, or part of its name")], on_date: Date = None) -> str:
        return await run("plant_exposure", {"plant": plant, "on_date": on_date})

    @tool("nearest_independent_source")
    async def nearest_independent_source(ndc: Ndc, on_date: Date = None, avoid_event: Event = None, limit: int = 20) -> str:
        return await run("nearest_independent_source", {"ndc": ndc, "on_date": on_date, "avoid_event": avoid_event, "limit": limit})

    @tool("label_history")
    async def label_history(ndc: Ndc) -> str:
        return await run("label_history", {"ndc": ndc})

    @tool("plants_you_cant_lose")
    async def plants_you_cant_lose(on_date: Date = None, limit: int = 50, avoid_event: Event = None) -> str:
        return await run("plants_you_cant_lose", {"on_date": on_date, "limit": limit, "avoid_event": avoid_event})

    @tool("outage_impact")
    async def outage_impact(event: Annotated[str, Field(description="Event id, e.g. 'helene-2024'")], on_date: Date = None) -> str:
        return await run("outage_impact", {"event": event, "on_date": on_date})

    @tool("check_list")
    async def check_list(ndcs: Annotated[list[str], Field(description="Up to 50 product NDCs, in any common form.")],
                         on_date: Date = None, event: Event = None,
                         plant: Annotated[str | None, Field(description="A plant's 9-digit DUNS, e.g. '059140764'.")] = None) -> str:
        return await run("check_list", {"ndcs": ndcs, "on_date": on_date, "event": event, "plant": plant})

    @tool("store_summary")
    async def store_summary(measure: Annotated[str, Field(description="totals, products_in_force, products_naming_a_plant, "
                            "products_naming_no_plant, top_plants, top_labelers, top_drugs or plants_by_country")],
                            on_date: Date = None, limit: int = 10) -> str:
        return await run("store_summary", {"measure": measure, "on_date": on_date, "limit": limit})

    @tool("drug_labelers")
    async def drug_labelers(drug: Annotated[str, Field(description="A drug id such as 'HEPARIN|INJ', or part of an ingredient name")],
                            on_date: Date = None, limit: int = 50) -> str:
        return await run("drug_labelers", {"drug": drug, "on_date": on_date, "limit": limit})

    @tool("lookup_product")
    async def lookup_product(text: Annotated[str, Field(description="NDC, product, generic or labeler name, labeler DUNS, or drug id")],
                             on_date: Date = None, limit: int = 10) -> str:
        return await run("lookup_product", {"text": text, "on_date": on_date, "limit": limit})

    @server.tool(name="read_cypher", annotations=READ_ONLY, description=(
        "Run one read-only Cypher statement on the RxTwin graph. Refused unless Relate's classifier reports it as a read ('r'). "
        "5 second timeout, at most 200 rows. Prefer the typed tools: their verdicts are checked; yours are not."))
    async def read_cypher(statement: str, params: dict | None = None) -> str:
        return await on_owner(lambda: state["guard"].read_cypher(statement, params))

    return server


def main(store: str | None = None) -> None:
    server = build_server(store)
    try:
        server.run("stdio")
    finally:
        server.rxtwin_shutdown()
