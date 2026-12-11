"""Freeze the v2 eval: hash every v2 input into eval/manifest_v2.json and eval/manifest_v2.sha256.

    python -m eval.freeze_v2                 # step 1: the questions and scripts, before relate's v2 tools exist
    python -m eval.freeze_v2 --tools         # step 2: add E2's tool files, prompt and schemas, before the first v2 run
    python -m eval.freeze_v2 --verify        # recompute and compare with the committed manifest

v1's manifest (eval/manifest.json) is separate and unchanged: `python -m eval.freeze --verify` checks it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

from rxtwin.agent.toolsets import canonical_json

from .data import csv_dir_sha256

FILES = [
    "eval/sets_v2/v2.jsonl", "eval/sets_v2/v2dev.jsonl", "eval/sets_v2/generation_log.json",
    "eval/PREREGISTRATION_v2.md", "eval/generate_v2.py", "eval/run_v2.py", "eval/report_v2.py", "eval/freeze_v2.py",
    # v1 files v2 runs on, hashed again here so v2's manifest stands on its own
    "eval/generate.py", "eval/truth.py", "eval/keys_cypher.py", "eval/data.py", "eval/prompts.py", "eval/run.py",
    "eval/score.py", "eval/stats.py", "eval/report.py", "eval/arms/sandbox.py",
    "rxtwin/agent/loop.py", "rxtwin/agent/providers.py", "rxtwin/agent/toolsets.py", "rxtwin/tools.py", "rxtwin/templates.json",
]
TOOL_FILES = ["rxtwin/templates_v2.json", "rxtwin/tools_v2.py", "rxtwin/templates_v2.py"]
MANIFEST, SUMS = "eval/manifest_v2.json", "eval/manifest_v2.sha256"
MODEL, ORDER_SEED, SEED = "litellm:cerebras/qwen-3.8-27b", "rxtwin-v2-order-2026-12-11", "rxtwin-v2-2026-12-11"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text(s):
    return hashlib.sha256(s.encode()).hexdigest()


def e2_block():
    from .run_v2 import ArmFactoryV2, E2Toolset
    ts = E2Toolset("store/rxtwin.rl")
    return {"system_sha256": sha256_text(ArmFactoryV2("store/rxtwin.rl", "data/csv").system("E2")),
            "tool_names": [t["name"] for t in ts.schemas()], "tools_sha256": sha256_text(canonical_json(ts.schemas()))}


def build(with_tools):
    files = FILES + (TOOL_FILES if with_tools else [])
    m = {"files": {f: sha256_file(f) for f in files}, "store_sha256": sha256_file("store/rxtwin.rl"),
         "csv_sha256": csv_dir_sha256("data/csv"), "model": MODEL, "order_seed": ORDER_SEED, "question_seed": SEED,
         "n_test": sum(1 for l in open("eval/sets_v2/v2.jsonl") if l.strip()), "v1_manifest_sha256": sha256_file("eval/manifest.json")}
    if with_tools:
        m["E2"] = e2_block()
    return m


def write(m):
    text = json.dumps(m, indent=1, sort_keys=True) + "\n"
    open(MANIFEST, "w").write(text)
    lines = [f"{h}  {f}" for f, h in sorted(m["files"].items())] + [f"{sha256_text(text)}  {MANIFEST}"]
    open(SUMS, "w").write("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tools", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)
    if a.verify:
        old = json.load(open(MANIFEST))
        new = build("E2" in old)
        bad = [k for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k) and k != "files"]
        bad += [f for f in sorted(set(old["files"]) | set(new["files"])) if old["files"].get(f) != new["files"].get(f)]
        if bad:
            print("v2 manifest MISMATCH: " + ", ".join(bad))
            return 1
        print(f"v2 manifest matches: {len(new['files'])} files, {new['n_test']} test questions, the store and the CSVs"
              + (", E2's prompt and tools" if "E2" in new else " (E2's tools not frozen yet)") + ".")
        return 0
    write(build(a.tools))
    print(f"wrote {MANIFEST} and {SUMS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
