"""Guarded free-form Cypher: the escape hatch for an agent that writes its own query.

Three gates, each enough on its own to stop a write:
1. Relate's own classifier (`Connection.classify`, the Python form of `relate query --classify`)
   plans the statement without running it. Anything but query type "r" is refused.
2. The store is opened read-only, so a write that got past the classifier still fails in the engine.
3. A statement timeout cancels a runaway read.
"""
from __future__ import annotations

import datetime
import time
from pathlib import Path

import relate

from .tools import DEFAULT_STORE, rows_sha256

DEFAULT_TIMEOUT_S = 5.0
DEFAULT_MAX_ROWS = 200


def _plain(value):
    if isinstance(value, relate.Node):
        return {"labels": sorted(value.labels), "properties": _plain(dict(value.properties))}
    if isinstance(value, relate.Relationship):
        return {"type": value.type, "properties": _plain(dict(value.properties))}
    if isinstance(value, relate.Path):
        return {"nodes": [_plain(n) for n in value.nodes], "relationships": [_plain(r) for r in value.relationships]}
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime, datetime.time)):
        return value.isoformat()
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def timeout_message(limit_s: float, elapsed_s: float) -> str:
    return (f"This read timed out: reads here stop after {limit_s:g} s, and this one stopped after {elapsed_s:.1f} s. "
            "Add a LIMIT or a narrower MATCH.")


class Guard:
    def __init__(self, store: str | Path | None = None, conn=None,
                 timeout_s: float = DEFAULT_TIMEOUT_S, max_rows: int = DEFAULT_MAX_ROWS):
        self.conn = conn if conn is not None else relate.connect(str(store or DEFAULT_STORE), read_only=True)
        self.timeout_s = timeout_s
        self.max_rows = max_rows

    def close(self):
        self.conn.close()

    def read_cypher(self, statement: str, params: dict | None = None) -> dict:
        statement = (statement or "").strip().rstrip(";").strip()
        base = {"tool": "read_cypher", "args": {"statement": statement, "params": params or {}}}
        if not statement:
            return {**base, "refused": True, "reason": "empty statement"}
        try:
            query_type = self.conn.classify(statement, params or {}).query_type
        except relate.Error as e:
            return {**base, "error": str(e), "gql_status": getattr(e, "gql_status", None)}
        if query_type != "r":
            return {**base, "refused": True, "query_type": query_type,
                    "reason": f"Relate classifies this statement as '{query_type}', not a read ('r'). Only reads run here."}
        self.conn.statement_timeout = self.timeout_s
        started = time.monotonic()
        try:
            rows = [_plain(dict(r)) for r in self.conn.execute(statement, params or {}).fetchall()]
        except relate.Error as e:
            out = {**base, "query_type": query_type, "error": str(e), "gql_status": getattr(e, "gql_status", None)}
            if "timed out" in str(e):
                # Relate checks the timeout between steps, so a read can run a little past it: say what it took.
                elapsed = time.monotonic() - started
                out["error"] = timeout_message(self.timeout_s, elapsed)
                out["elapsed_ms"] = round(elapsed * 1000)
            return out
        finally:
            self.conn.statement_timeout = None
        truncated = len(rows) > self.max_rows
        rows = rows[: self.max_rows]
        return {**base, "template_id": "read_cypher@guarded", "query_type": query_type, "rows": rows,
                "rows_sha256": rows_sha256(rows), "row_count": len(rows), "truncated": truncated}
