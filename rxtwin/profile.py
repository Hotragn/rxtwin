"""PROFILE a typed tool on the store and time it.

    python -m rxtwin.profile nearest_independent_source '{"ndc": "0942-0641", "avoid_event": "helene-2024"}'

Prints the profiled operator tree (operator, details, rows, own time) from Relate's plan, the planner's
notifications, then the wall time of N plain runs (no PROFILE) through the same Tools.run the CLI and the
MCP server use.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time

import relate

from .tools import DEFAULT_STORE, SPEC, Tools, normalize


def walk(node: dict, depth: int = 0, out: list | None = None) -> list:
    out = [] if out is None else out
    a = node.get("actual") or {}
    out.append((depth, node["operator"], node.get("details") or "", a.get("rows"), a.get("time_ms"), node.get("fused_into")))
    for child in node.get("children") or []:
        walk(child, depth + 1, out)
    return out


def profile(tool: str, args: dict, store=None, runs: int = 50, today: str | None = None) -> dict:
    tools = Tools(store, today=today)
    try:
        _, params = normalize(tool, args, tools.today)
        cypher = "\n".join(SPEC["tools"][tool]["cypher"])
        cur = tools.conn.execute("PROFILE " + cypher, params)
        rows = cur.fetchall()
        summary = cur.consume()
        tree = walk(summary.plan["root"])
        times = []
        for _ in range(runs):
            t0 = time.perf_counter()
            tools.run(tool, args)
            times.append((time.perf_counter() - t0) * 1000)
    finally:
        tools.close()
    times.sort()
    return {"tool": tool, "args": args, "rows": len(rows), "relate": relate.__version__ if hasattr(relate, "__version__") else None,
            "profile_elapsed_ms": summary.elapsed_ms, "tree": tree,
            "notifications": [n["code"] for n in summary.notifications],
            "runs": runs, "median_ms": round(statistics.median(times), 2),
            "p95_ms": round(times[max(0, int(round(0.95 * runs)) - 1)], 2), "max_ms": round(times[-1], 2)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m rxtwin.profile")
    p.add_argument("tool")
    p.add_argument("args", nargs="?", default="{}")
    p.add_argument("--store", default=str(DEFAULT_STORE))
    p.add_argument("--runs", type=int, default=50)
    p.add_argument("--today", default=None)
    a = p.parse_args(argv)
    res = profile(a.tool, json.loads(a.args), a.store, a.runs, a.today)
    print(f"PROFILE {res['tool']} {json.dumps(res['args'])}: {res['rows']} rows, {res['profile_elapsed_ms']:.2f} ms under PROFILE")
    width = max(depth + len(op) for depth, op, *_ in res["tree"])
    print(f"{'operator':<{width}} {'rows':>5} {'own ms':>7}  details")
    for depth, op, details, rows, ms, fused in res["tree"]:
        name = " " * depth + op
        print(f"{name:<{width}} {rows if rows is not None else '':>5} {'' if ms is None else round(ms, 3):>7}  {details[:80]}"
              + (f" (fused into {fused})" if fused else ""))
    from collections import Counter
    codes = Counter(c.rsplit(".", 1)[-1] for c in res["notifications"])
    print("notifications:", ", ".join(f"{c} x{n}" if n > 1 else c for c, n in codes.items()) or "none")
    print(f"{res['runs']} runs through Tools.run: median {res['median_ms']} ms, p95 {res['p95_ms']} ms, max {res['max_ms']} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
