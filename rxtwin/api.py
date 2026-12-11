"""RxTwin HTTP API: the same typed tools as the CLI, the MCP server and the browser, over HTTP. Read-only.

    python -m rxtwin.api                      # API on http://127.0.0.1:8000/api, the site from web/ at /
    python -m rxtwin.api --port 8080 --no-site

Endpoints (OpenAPI page at /api/docs):
    GET  /api/health          Relate version, store, graph and template hashes
    GET  /api/tools           every tool: name, description, JSON schema of its arguments, template id, Cypher
    POST /api/tools/{name}    run one tool; body is its arguments; returns the envelope (verdict, rows, rows_sha256)
    POST /api/cypher          free-form read through the guard (classify must say r, timeout, row cap)
    POST /api/what-if         take a plant offline on an in-memory copy, run probes, roll back

Tools and the what-if take an optional ?today=YYYY-MM-DD, the date a missing on_date falls back to.

The store is opened read-only. A Relate connection belongs to the thread that opened it, so each connection
lives on its own single worker thread: one for the store, one for the in-memory copy the what-if writes to
and rolls back. Limits: a per-IP request budget, a body size cap, CORS only for the origin named in
RXTWIN_SITE_ORIGIN (none by default: the site and the API share an origin under `make serve`).
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import concurrent.futures
import hashlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Any

import relate
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import site_templates, templates_v2
from .export import export_graph, rebuild_in_memory
from .guard import DEFAULT_TIMEOUT_S as TIMEOUT_S, Guard
from .rerun import bound_params
from .tools import DEFAULT_STORE, SPEC, ToolInputError, Tools, _date, template_id
from .whatif import what_if_on

templates_v2.install()  # site and v2 templates, and the NDC cleaning (templates.json itself stays frozen)

ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / "web"
MAX_BODY = 256 * 1024          # bytes; a 500-pair backup list is about 40 KB
RATE = (600, 60.0)             # requests per window (seconds) per client IP; a date-slider scrub sends several a second
WHATIF_RATE = (30, 60.0)       # what-ifs share one in-memory copy, one at a time
MAX_PROBES = 6


def param_schema(p: dict) -> dict:
    kind = p["kind"]
    if kind in ("text", "ndc", "ndc_text", "duns_or_name"):
        s: dict = {"type": "string", "minLength": 1}
    elif kind == "date":
        s = {"type": ["string", "null"], "format": "date", "pattern": r"^\d{4}-\d{2}-\d{2}$"}
    elif kind == "event":
        s = {"type": ["string", "null"]}
    elif kind == "limit":
        s = {"type": "integer", "minimum": 1, "maximum": p["max"], "default": p["default"]}
    elif kind == "pairs":
        s = {"type": "array", "minItems": 1, "maxItems": p["max"],
             "items": {"anyOf": [{"type": "object", "properties": {"current": {"type": "string"}, "candidate": {"type": "string"}},
                                  "required": ["current", "candidate"]},
                                 {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2}]}}
    elif kind == "ndc_list":
        s = {"anyOf": [{"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": p["max"]}, {"type": "string", "minLength": 1}]}
    elif kind == "choice":
        s = {"type": "string", "enum": list(p["choices"])}
    elif kind == "duns":
        s = {"type": ["string", "null"]}
    else:
        s = {}
    return s


def tool_catalog() -> list[dict]:
    out = []
    for name in sorted(list(SPEC["tools"]) + list(SPEC["aliases"])):
        spec = SPEC["tools"].get(name) or SPEC["aliases"][name]
        target = spec.get("of", name)
        props = {k: param_schema(p) for k, p in spec["params"].items()}
        required = sorted(k for k, p in spec["params"].items() if p.get("required"))
        out.append({"name": name, "description": spec["description"], "alias_of": spec.get("of"),
                    "site_only": name in site_templates.SITE_TOOLS, "v2": name in templates_v2.V2_TOOLS,
                    "input_schema": {"type": "object", "properties": props, "required": required, "additionalProperties": False},
                    "template_id": template_id(target), "cypher": "\n".join(SPEC["tools"][target]["cypher"])})
    return out


class RateLimiter:
    """A sliding window per (client, bucket). In memory: one process serves one judge's demo."""

    def __init__(self):
        self.hits: dict = collections.defaultdict(collections.deque)
        self.lock = threading.Lock()

    def allow(self, key: tuple, limit: tuple) -> tuple[bool, float]:
        n, window = limit
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= n:
                return False, window - (now - q[0])
            q.append(now)
            return True, 0.0


class Owner:
    """One worker thread that owns one Relate connection and everything built on it."""

    def __init__(self, name: str, opener):
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix=name)
        self.state: dict = self.pool.submit(opener).result()
        self.closed = False

    async def run(self, fn, *args):
        return await asyncio.wrap_future(self.pool.submit(fn, self.state, *args))

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.pool.submit(lambda: self.state["conn"].close()).result()
        self.pool.shutdown(wait=True)


class NoQueue:
    """Owners that each take one call at a time. A call that finds every owner busy is refused at once instead of
    waiting, so a caller never waits behind someone else's runaway read: the most a /api/cypher request takes is
    its own statement timeout."""

    def __init__(self, owners: list[Owner]):
        self.owners = owners
        self.free = list(owners)
        self.lock = threading.Lock()

    async def run(self, fn, *args):
        with self.lock:
            if not self.free:
                return BUSY
            owner = self.free.pop()

        def release(_):
            with self.lock:
                self.free.append(owner)
        # Released when the read ends in its thread, not when the request ends: a caller who hangs up does not
        # free an owner that is still running their read.
        future = owner.pool.submit(fn, owner.state, *args)
        future.add_done_callback(release)
        return await asyncio.wrap_future(future)

    def close(self):
        for owner in self.owners:
            owner.close()


BUSY = object()
CYPHER_READERS = 2


def create_app(store: str | Path | None = None, web_root: str | Path | None = WEB_ROOT, today: str | None = None,
               site_origin: str | None = None, rate: tuple = RATE, whatif_rate: tuple = WHATIF_RATE) -> FastAPI:
    store = Path(store or DEFAULT_STORE)
    store_sha256 = hashlib.sha256(store.read_bytes()).hexdigest()
    graph = export_graph(store)  # the same build steps the browser runs; also feeds the what-if copy

    def open_store():
        conn = relate.connect(str(store), read_only=True)
        return {"conn": conn, "tools": Tools(conn=conn, today=today), "guard": Guard(conn=conn)}

    def open_copy():
        return {"conn": rebuild_in_memory(graph)}

    reader = Owner("relate-store", open_store)
    cypher_readers = NoQueue([Owner(f"relate-cypher-{i}", open_store) for i in range(CYPHER_READERS)])
    writer = Owner("relate-whatif", open_copy)
    relate_version = graph["relate_version"]
    limiter = RateLimiter()

    def shutdown():
        reader.close()
        cypher_readers.close()
        writer.close()

    # Close the connections before concurrent.futures stops its threads at exit (see mcp_server.py).
    register = getattr(threading, "_register_atexit", None)
    (register or __import__("atexit").register)(shutdown)

    app = FastAPI(title="RxTwin API", version="1.0",
                  summary="Different company. Same plant. Backup-source checks on one Relate 1.6.0 graph, read-only.",
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")
    app.state.shutdown = shutdown
    origin = site_origin if site_origin is not None else os.environ.get("RXTWIN_SITE_ORIGIN")
    if origin:
        app.add_middleware(CORSMiddleware, allow_origins=[origin], allow_methods=["GET", "POST"], allow_headers=["content-type"])

    @app.middleware("http")
    async def limits(request: Request, call_next):
        response = await guarded(request, call_next)
        # Lets the page tell this server from a static host with one HEAD on its own URL, before it calls /api/health.
        response.headers["X-RxTwin-API"] = "1"
        return response

    async def guarded(request: Request, call_next):
        if request.url.path.startswith("/api/"):
            size = request.headers.get("content-length")
            if size is not None and (not size.isdigit() or int(size) > MAX_BODY):
                return JSONResponse({"error": f"request body over {MAX_BODY} bytes", "kind": "TooLarge"}, status_code=413)
            client = request.client.host if request.client else "?"
            bucket, limit = ("what-if", whatif_rate) if request.url.path == "/api/what-if" else ("api", rate)
            ok, wait = limiter.allow((client, bucket), limit)
            if not ok:
                return JSONResponse({"error": "too many requests, try again shortly", "kind": "RateLimited"},
                                    status_code=429, headers={"Retry-After": str(max(1, int(wait + 0.999)))})
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    async def body_json(request: Request) -> Any:
        raw = await request.body()
        if len(raw) > MAX_BODY:
            raise HTTPException(413, f"request body over {MAX_BODY} bytes")
        if not raw.strip():
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise HTTPException(400, f"body is not JSON: {e.msg}")

    def body_doc(example: dict, schema: dict | None = None) -> dict:
        return {"requestBody": {"required": False, "content": {"application/json": {
            "schema": schema or {"type": "object"}, "example": example}}}}

    def request_today(request: Request) -> str | None:
        """Optional ?today=YYYY-MM-DD: the caller's date, so a browser and this server answer for the same day."""
        value = request.query_params.get("today")
        if value is None:
            return today
        import datetime
        return _date(value, "today", today or datetime.date.today().isoformat())

    def bad_input(e: ToolInputError) -> JSONResponse:
        return JSONResponse({"error": str(e), "kind": "ToolInputError"}, status_code=400)

    @app.get("/api/health", tags=["meta"], summary="Engine version and the hashes that tie every answer to one store")
    async def health():
        return {"status": "ok", "relate_version": relate_version, "store": store.name, "store_sha256": store_sha256,
                "graph_sha256": graph["graph_sha256"], "templates_sha256": graph["templates_sha256"],
                "site_sha256": graph["site_sha256"], "v2_sha256": graph["v2_sha256"], "counts": graph["counts"], "read_only": True,
                "tools": len(SPEC["tools"]) + len(SPEC["aliases"])}

    @app.get("/api/tools", tags=["tools"], summary="Every typed tool with its argument schema and Cypher template")
    async def tools_list():
        return {"tools": tool_catalog()}

    @app.post("/api/tools/{name}", tags=["tools"], summary="Run one typed tool",
              description="The body is the tool's arguments as a JSON object (see GET /api/tools). The verdict is "
                          "computed by the Cypher template, never by a model. The response is the same envelope the "
                          "CLI, the MCP server and the in-tab engine return, plus the Cypher text and the time taken.",
              openapi_extra=body_doc({"ndc": "0942-0641", "event": "helene-2024"}))
    async def run_tool(name: str, request: Request):
        if name not in SPEC["tools"] and name not in SPEC["aliases"]:
            return JSONResponse({"error": f'unknown tool "{name}"', "kind": "NotFound"}, status_code=404)
        args = await body_json(request)
        if not isinstance(args, dict):
            return JSONResponse({"error": "body must be a JSON object of arguments", "kind": "ToolInputError"}, status_code=400)

        def call(state, name, args, day):
            t0 = time.perf_counter()
            tools = state["tools"] if day == today else Tools(conn=state["conn"], today=day)
            result = tools.run(name, args)
            target, bound = bound_params(name, args, day)
            result["cypher"] = "\n".join(SPEC["tools"][target]["cypher"])
            result["params"] = bound
            result["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            return result
        try:
            return await reader.run(call, name, args, request_today(request))
        except ToolInputError as e:
            return bad_input(e)

    @app.post("/api/cypher", tags=["cypher"], summary="Read-only Cypher through the guard",
              description="Relate classifies the statement first and anything but a pure read (r) is refused with "
                          "its query type. The store is open read-only, each statement has a 5 s timeout, and rows are "
                          "capped at 200.",
              openapi_extra=body_doc({"statement": "MATCH (s:Site {duns: '059140764'})<-[:MADE_AT]-(p:Product) RETURN p.id AS ndc, p.name AS name LIMIT 5", "params": {}},
                                     {"type": "object", "properties": {"statement": {"type": "string"}, "params": {"type": "object"}}, "required": ["statement"]}))
    async def cypher(request: Request):
        body = await body_json(request)
        if not isinstance(body, dict) or not isinstance(body.get("statement"), str) or not body["statement"].strip():
            return JSONResponse({"error": "statement is required", "kind": "ToolInputError"}, status_code=400)
        params = body.get("params")
        params = {} if params is None else params
        if not isinstance(params, dict):
            return JSONResponse({"error": "params must be an object", "kind": "ToolInputError"}, status_code=400)
        result = await cypher_readers.run(lambda state, s, p: state["guard"].read_cypher(s, p), body["statement"], params)
        if result is BUSY:
            wait = max(1, int(TIMEOUT_S + 0.999))
            return JSONResponse({"error": f"{CYPHER_READERS} Cypher reads are already running here. Each stops within about "
                                          f"{TIMEOUT_S:g} s; try again then.", "kind": "Busy"},
                                status_code=503, headers={"Retry-After": str(wait)})
        return result

    @app.post("/api/what-if", tags=["what-if"], summary="Take a plant offline, run probes, roll back",
              description="On an in-memory copy of the graph (never the store file): creates an Event and a HIT edge "
                          "to the plant inside a transaction, runs the probe tools, rolls back, and runs them again. "
                          "Probe the event id 'whatif'.",
              openapi_extra=body_doc({"duns": "059140764", "on_date": "2024-09-26", "probes": [{"tool": "outage_impact", "args": {"event": "whatif"}}]},
                                     {"type": "object", "properties": {"duns": {"type": "string"}, "on_date": {"type": ["string", "null"], "format": "date"},
                                      "probes": {"type": "array", "maxItems": MAX_PROBES, "items": {"type": "object", "properties": {"tool": {"type": "string"}, "args": {"type": "object"}}, "required": ["tool"]}}},
                                      "required": ["duns"]}))
    async def what_if(request: Request):
        body = await body_json(request)
        if not isinstance(body, dict):
            return JSONResponse({"error": "body must be a JSON object", "kind": "ToolInputError"}, status_code=400)
        probes = body.get("probes") or []
        if not isinstance(probes, list) or len(probes) > MAX_PROBES or not all(isinstance(p, dict) and "tool" in p for p in probes):
            return JSONResponse({"error": f"probes must be a list of at most {MAX_PROBES} {{tool, args}}", "kind": "ToolInputError"}, status_code=400)
        try:
            day = request_today(request)
            return await writer.run(lambda state, b: what_if_on(state["conn"], b.get("duns"), b.get("on_date"), probes, day), body)
        except ToolInputError as e:
            return bad_input(e)

    if web_root is not None and Path(web_root).is_dir():
        app.mount("/", StaticFiles(directory=str(web_root), html=True), name="site")
    return app


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m rxtwin.api", description="Serve the RxTwin API and site (read-only).")
    p.add_argument("--store", default=str(DEFAULT_STORE))
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-site", action="store_true", help="serve only /api, not the static site from web/")
    a = p.parse_args(argv)
    import uvicorn
    app = create_app(a.store, None if a.no_site else WEB_ROOT)
    print(f"RxTwin API on http://{a.host}:{a.port}/api (docs at /api/docs)" + ("" if a.no_site else f", site at http://{a.host}:{a.port}/"))
    try:
        uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
    finally:
        app.state.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
