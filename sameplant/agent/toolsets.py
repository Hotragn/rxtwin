"""Toolsets the agent loop can drive. Each has `arm`, `schemas()`, `call(name, args)` and `describe()`.

  TypedToolset        arm E: the typed Relate tools (sameplant.tools, CONTRACT section 4)
  RelateMCPToolset    arm D: Relate's own MCP server (`relate serve --read-only --mcp stdio`),
                      its read_cypher and get_schema tools, with our --classify gate in front
  NoToolset           arm A: no tools at all

Every result is a dict with at least `tool`, `args`, `rows` and `rows_sha256` (or `error`), so the
tape recorder and the replay verifier treat all arms the same way.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import threading


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_default)


def _default(o):
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    if hasattr(o, "text"):          # relate.Temporal
        return o.text
    return str(o)


def rows_sha256(rows) -> str:
    """SHA-256 over the canonical JSON of rows (CONTRACT section 4: sorted keys, no whitespace)."""
    return hashlib.sha256(canonical_json(rows).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- arm E: typed tools

TYPED_SPECS = [
    {"name": "find_product",
     "description": "Find products by name, generic name, labeler or NDC text. Returns up to `limit` rows {ndc, name, labeler, drug_id}. Use it to get exact NDCs; never guess an NDC.",
     "parameters": {"type": "object", "properties": {
         "text": {"type": "string", "description": "Words to search for, such as 'ACD-A Fenwal' or '0942-0641'."},
         "limit": {"type": "integer", "description": "Most rows to return (default 10)."}}, "required": ["text"]}},
    {"name": "who_makes",
     "description": "The factories named on a product's FDA label in force on a date: rows {ndc, labeler, site_duns, site_name, registrant, from, to, version}, and status NAMED or LABEL_NAMES_NO_FACTORY.",
     "parameters": {"type": "object", "properties": {
         "ndc": {"type": "string", "description": "Product NDC, such as 0942-0641."},
         "on_date": {"type": "string", "description": "ISO date, such as 2024-09-26. Default: today."}}, "required": ["ndc"]}},
    {"name": "check_backup",
     "description": "Compare the factories of a current product and a candidate backup on a date. Returns verdict SAME_PLANT, SAME_REGISTRANT, NO_SHARED_SOURCE or UNKNOWN, computed by the database, with the path rows that prove it.",
     "parameters": {"type": "object", "properties": {
         "current_ndc": {"type": "string", "description": "NDC of the product you have now."},
         "candidate_ndc": {"type": "string", "description": "NDC of the backup you are considering."},
         "on_date": {"type": "string", "description": "ISO date. Default: today."}}, "required": ["current_ndc", "candidate_ndc"]}},
    {"name": "plant_exposure",
     "description": "Every product and labeler whose label in force on a date names this plant as a factory.",
     "parameters": {"type": "object", "properties": {
         "duns_or_name": {"type": "string", "description": "The plant's 9-digit DUNS, or words from its name."},
         "on_date": {"type": "string", "description": "ISO date. Default: today."}}, "required": ["duns_or_name"]}},
    {"name": "nearest_independent_source",
     "description": "The closest product (same drug first, then one therapeutic-substitute step) whose label names a factory sharing neither site nor registrant with this product's factories or the event's site. Returns the path and hop count, or none found with the reason.",
     "parameters": {"type": "object", "properties": {
         "ndc": {"type": "string", "description": "NDC of the product that lost supply."},
         "on_date": {"type": "string", "description": "ISO date. Default: today, or the event's date when avoid_event is given."},
         "avoid_event": {"type": "string", "description": "Optional event id whose hit sites count as down."}}, "required": ["ndc"]}},
    {"name": "label_history",
     "description": "Each version of a product's label with the dates it was in force and the factories it named.",
     "parameters": {"type": "object", "properties": {
         "ndc": {"type": "string", "description": "Product NDC."}}, "required": ["ndc"]}},
]


class TypedToolset:
    arm = "E"

    def __init__(self, store: str, backend=None, specs=None):
        """backend: an object with one function per tool name taking (store, **args) or bound to a store.
        Default: sameplant.tools. specs: tool schemas (default TYPED_SPECS)."""
        self.store = store
        if backend is None:
            from sameplant import tools as backend   # owned by the relate session
        self.backend = backend
        self.specs = specs or TYPED_SPECS
        self.names = {s["name"] for s in self.specs}
        opener = getattr(backend, "open_store", None) or getattr(backend, "connect", None)
        self.handle = opener(store) if opener else store

    def schemas(self):
        return self.specs

    def describe(self):
        return {"kind": "typed", "tools": sorted(self.names), "backend": getattr(self.backend, "__name__", str(self.backend))}

    def call(self, name, args):
        if name not in self.names:
            return {"tool": name, "args": args, "error": f"unknown tool {name}", "rows": []}
        fn = getattr(self.backend, name)
        args = {k: v for k, v in (args or {}).items() if v not in (None, "")}
        res = fn(self.handle, **args)
        if isinstance(res, dict) and "rows_sha256" not in res and "rows" in res:
            res["rows_sha256"] = rows_sha256(res["rows"])
        return res


# ---------------------------------------------------------------- arm D: Relate's own MCP server

class _MCPClient:
    """A Relate MCP stdio server in a background event loop, called synchronously."""

    def __init__(self, store: str, extra_args=()):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        self.params = StdioServerParameters(command="relate", args=["serve", "--database", store, "--read-only", "--mcp", "stdio", *extra_args])
        self._stdio, self._cs = stdio_client, ClientSession
        self.loop = asyncio.new_event_loop()
        self.ready = threading.Event()
        self.stop = None
        self.error = None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        if not self.ready.wait(30):
            raise RuntimeError("relate MCP server did not start")
        if self.error:
            raise RuntimeError(self.error)

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._main())

    async def _main(self):
        self.stop = asyncio.Event()
        try:
            async with self._stdio(self.params) as (r, w):
                async with self._cs(r, w) as s:
                    init = await s.initialize()
                    self.server_info = {"name": init.server_info.name, "version": init.server_info.version}
                    self.session = s
                    self.tools = {t.name: t for t in (await s.list_tools()).tools}
                    self.ready.set()
                    await self.stop.wait()
        except Exception as e:      # surfaced to the constructor
            self.error = f"{type(e).__name__}: {e}"
            self.ready.set()

    def call(self, name, args, timeout=60):
        fut = asyncio.run_coroutine_threadsafe(self.session.call_tool(name, args), self.loop)
        res = fut.result(timeout)
        text = "".join(getattr(c, "text", "") for c in res.content)
        return res.is_error, text

    def close(self):
        if self.stop is not None:
            self.loop.call_soon_threadsafe(self.stop.set)
            self.thread.join(10)


class Classifier:
    """Our --classify gate: Relate tells us the statement kind without running it (r, w, rw, s)."""

    def __init__(self, store: str):
        import relate
        self.conn = relate.connect(store, read_only=True)
        self.lock = threading.Lock()

    def kind(self, statement: str) -> str:
        with self.lock:
            return self.conn.classify(statement).query_type


class RelateMCPToolset:
    arm = "D"

    def __init__(self, store: str, statement_timeout_s: float = 10.0, max_rows: int = 200):
        self.store = store
        self.client = _MCPClient(store)
        self.classifier = Classifier(store)
        self.timeout = statement_timeout_s
        self.max_rows = max_rows
        rc = self.client.tools["read_cypher"]
        gs = self.client.tools["get_schema"]
        # Relate's own tool names and descriptions; only the statement and parameters are offered to the model
        self.specs = [
            {"name": "read_cypher", "description": rc.description + " Our gate refuses any statement that `relate --classify` does not call read-only (r).",
             "parameters": {"type": "object", "properties": {
                 "statement": {"type": "string", "description": "The Cypher statement."},
                 "parameters": {"type": "object", "description": "The statement's parameters, as a JSON object."}},
                 "required": ["statement"]}},
            {"name": "get_schema", "description": gs.description,
             "parameters": {"type": "object", "properties": {
                 "sample_size": {"type": "integer", "description": "Rows examined per label; -1 examines all."}}}},
        ]

    def schemas(self):
        return self.specs

    def describe(self):
        return {"kind": "relate-mcp", "server": self.client.server_info, "tools": ["read_cypher", "get_schema"],
                "gate": "relate classify must return r", "statement_timeout_s": self.timeout}

    def call(self, name, args):
        args = dict(args or {})
        if name == "get_schema":
            a = {"sample_size": int(args.get("sample_size", -1) or -1)}
            err, text = self.client.call("get_schema", a)
            if err:
                return {"tool": name, "args": a, "error": text, "rows": []}
            schema = json.loads(text)
            return {"tool": name, "args": a, "rows": [schema], "rows_sha256": rows_sha256([schema])}
        if name != "read_cypher":
            return {"tool": name, "args": args, "error": f"unknown tool {name}", "rows": []}
        stmt = str(args.get("statement") or args.get("query") or "").strip()
        params = args.get("parameters") or {}
        if isinstance(params, str):
            try:
                params = json.loads(params)
            except json.JSONDecodeError:
                params = {}
        a = {"statement": stmt, "parameters": params}
        try:
            kind = self.classifier.kind(stmt)
        except Exception as e:
            return {"tool": name, "args": a, "classify": None, "error": f"{type(e).__name__}: {e}", "rows": []}
        if kind != "r":
            return {"tool": name, "args": a, "classify": kind, "rows": [],
                    "error": f"refused: relate classify says '{kind}', only read-only (r) statements run"}
        err, text = self.client.call("read_cypher", {**a, "timeout_seconds": self.timeout})
        if err:
            return {"tool": name, "args": a, "classify": kind, "error": text[:2000], "rows": []}
        d = json.loads(text)
        if d.get("error"):
            return {"tool": name, "args": a, "classify": kind, "error": str(d["error"])[:2000], "rows": []}
        rows = d.get("rows") or []
        out = {"tool": name, "args": a, "classify": kind, "columns": d.get("columns"),
               "row_count": len(rows), "rows": rows[: self.max_rows], "rows_sha256": rows_sha256(rows)}
        if len(rows) > self.max_rows:
            out["note"] = f"showing the first {self.max_rows} of {len(rows)} rows"
        if d.get("notifications"):
            out["notifications"] = d["notifications"]
        return out

    def close(self):
        self.client.close()


# ---------------------------------------------------------------- arm A: no tools

class NoToolset:
    arm = "A"

    def schemas(self):
        return []

    def describe(self):
        return {"kind": "none"}

    def call(self, name, args):
        return {"tool": name, "args": args, "error": "no tools in this arm", "rows": []}
