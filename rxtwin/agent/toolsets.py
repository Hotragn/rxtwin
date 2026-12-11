"""Toolsets the agent loop can drive. Each has `arm`, `schemas()`, `call(name, args)` and `describe()`.

  TypedToolset        arm E: the typed Relate tools (rxtwin.tools, CONTRACT section 4)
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

# Tools offered to the agent. check_backup_list is left out: check_backup is the same template for one pair.
AGENT_TOOLS = ["find_product", "who_makes", "check_backup", "check_against_event", "plant_exposure",
               "nearest_independent_source", "label_history", "plants_you_cant_lose", "outage_impact"]

_KIND = {
    "text": ("string", "Words to search for: an NDC, a product, generic or labeler name, or a drug id."),
    "ndc": ("string", "Product NDC as openFDA writes it, for example 0942-0641."),
    "ndc_text": ("string", "Product NDC as openFDA writes it, for example 0942-0641."),
    "date": ("string", "ISO date, for example 2024-09-26."),
    "event": ("string", "Event id, for example helene-2024."),
    "duns_or_name": ("string", "The plant's 9-digit DUNS, or part of its name."),
    "limit": ("integer", "Most rows to return."),
}


def typed_specs(names=AGENT_TOOLS):
    """Tool schemas built from rxtwin/templates.json, the single source of every typed tool."""
    from rxtwin.tools import SPEC
    out = []
    for name in names:
        t = SPEC["tools"].get(name) or SPEC["aliases"][name]
        props, req = {}, []
        for pname, p in t["params"].items():
            typ, desc = _KIND[p["kind"]]
            d = p.get("default")
            if d not in (None, "") and p["kind"] != "limit":
                desc += f" Default: {d}."
            elif p["kind"] == "date" and d is None:
                desc += " Default: the event's date if an event is given, else today."
            props[pname] = {"type": typ, "description": desc}
            if p.get("required"):
                req.append(pname)
        out.append({"name": name, "description": t["description"],
                    "parameters": {"type": "object", "properties": props, "required": req}})
    return out


class TypedToolset:
    arm = "E"

    def __init__(self, store: str, today: str | None = None, names=AGENT_TOOLS):
        from rxtwin.tools import Tools, template_id
        self.store = store
        self.tools = Tools(store, today=today)
        self.specs = typed_specs(names)
        self.names = set(names)
        self._tid = template_id

    def schemas(self):
        return self.specs

    def describe(self):
        return {"kind": "typed", "tools": sorted(self.names), "templates": "rxtwin/templates.json"}

    def call(self, name, args):
        if name not in self.names:
            return {"tool": name, "args": args, "error": f"unknown tool {name}", "rows": []}
        args = {k: v for k, v in (args or {}).items() if v not in (None, "")}
        try:
            return self.tools.run(name, args)
        except Exception as e:      # bad input comes back to the model as an error, like any tool
            return {"tool": name, "args": args, "error": f"{type(e).__name__}: {e}", "rows": []}

    def close(self):
        self.tools.close()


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

    def close(self):
        # relate-db panics at interpreter exit if a connection is left open, so close it explicitly
        with self.lock:
            self.conn.close()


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
        self.classifier.close()


# ---------------------------------------------------------------- arm A: no tools

class NoToolset:
    arm = "A"

    def schemas(self):
        return []

    def describe(self):
        return {"kind": "none"}

    def call(self, name, args):
        return {"tool": name, "args": args, "error": "no tools in this arm", "rows": []}
