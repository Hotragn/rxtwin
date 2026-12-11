"""Replay verifier: re-run every recorded tool call of every tape, with no model, and compare hashes.

    python -m rxtwin.agent.replay web/data/tapes [--store store/rxtwin.rl] [--csv data/csv]

Typed tools (arm E) and Relate's MCP read_cypher (arm D) re-run against the store. Sandbox cells (arm C)
re-run in order in a fresh sandbox over the same tables. A match proves the tool rows the agent saw are
what the store gives today; it says nothing about the agent's sentences, which are shown as recorded.
Exit code 1 if any hash differs.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys


def _toolsets(store, csv_dir):
    cache = {}

    def get(arm):
        if arm not in cache:
            if arm == "E":
                from .toolsets import TypedToolset
                cache[arm] = TypedToolset(store)
            elif arm in ("D", "Dplain"):
                from .toolsets import RelateMCPToolset
                cache[arm] = RelateMCPToolset(store)
            elif arm == "C":
                sys.path.insert(0, os.getcwd())
                from eval.arms.sandbox import SandboxToolset
                from eval.data import load_tables
                cache[arm] = SandboxToolset(load_tables(csv_dir))
            else:
                cache[arm] = None
        return cache[arm]
    return get, cache


def replay_tape(tape: dict, get) -> list[dict]:
    ts = get(tape["arm"])
    out = []
    if ts is None:
        return out
    if hasattr(ts, "reset"):
        ts.reset()                 # a fresh sandbox, then the cells in recorded order
    for st in tape["steps"]:
        if st.get("type") != "tool_call":
            continue
        rec = st["result"]
        if "rows_sha256" not in rec:
            out.append({"tool": st["tool"], "status": "no-hash (the call returned an error)", "ok": None})
            continue
        args = dict(rec.get("args") or st.get("args") or {})
        if st["tool"] == "read_cypher":
            args = {"statement": args.get("statement", ""), "parameters": args.get("parameters") or {}}
        live = ts.call(st["tool"], args)
        ok = live.get("rows_sha256") == rec["rows_sha256"]
        out.append({"tool": st["tool"], "recorded": rec["rows_sha256"], "live": live.get("rows_sha256"), "ok": ok})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", default=["web/data/tapes"])
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--csv", default="data/csv")
    a = ap.parse_args(argv)
    files = []
    for p in a.paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.json")))
        elif os.path.isfile(p):
            files.append(p)
    if not files:
        print(f"No tapes to replay in {', '.join(a.paths)} yet.")
        return 0
    get, cache = _toolsets(a.store, a.csv)
    total = match = 0
    bad = []
    for f in files:
        tape = json.load(open(f))
        if not isinstance(tape, dict) or "steps" not in tape:
            continue                       # not a tape (for example the page's side-by-side arms file)
        res = replay_tape(tape, get)
        checked = [r for r in res if r["ok"] is not None]
        m = sum(1 for r in checked if r["ok"])
        total += len(checked)
        match += m
        print(f"{os.path.basename(f)}: {m}/{len(checked)} tool results match live ({tape['arm']}, {tape.get('model')})")
        bad += [(f, r) for r in checked if not r["ok"]]
    for ts in cache.values():
        if ts is not None and hasattr(ts, "close"):
            ts.close()
    print(f"\nReplay: {match}/{total} recorded tool results reproduced live, same SHA-256.")
    for f, r in bad:
        print(f"  MISMATCH {f} {r['tool']} recorded {r['recorded'][:12]} live {str(r['live'])[:12]}")
    return 0 if match == total else 1


if __name__ == "__main__":
    sys.exit(main())
