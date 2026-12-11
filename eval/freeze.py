"""Freeze the eval: hash every input that decides a score into eval/manifest.json and eval/manifest.sha256.

    python -m eval.freeze --model groq:qwen/qwen3.8-27b --order-seed rxtwin-order-2026-12-11
    python -m eval.freeze --verify      # recompute everything and compare with the committed manifest

The manifest holds: the question sets and generation log, the letters file, the rendered system prompt and
the tool schemas of each arm, the store's SHA-256, the CSV folder's SHA-256, the model, the run order seed,
and the source of every script that generates, runs or scores. eval/manifest.sha256 lists each file's
SHA-256 in `sha256sum -c` format, plus the hash of manifest.json itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

from rxtwin.agent.loop import SUBMIT_TOOL
from rxtwin.agent.toolsets import canonical_json

from .data import csv_dir_sha256

FILES = [
    "eval/sets/dev.jsonl", "eval/sets/test.jsonl", "eval/sets/check_ids.json", "eval/sets/generation_log.json",
    "eval/letters.json", "eval/PREREGISTRATION.md", "eval/assets/relate_skill_SKILL.md",
    "eval/generate.py", "eval/truth.py", "eval/keys_cypher.py", "eval/data.py", "eval/prompts.py",
    "eval/run.py", "eval/score.py", "eval/stats.py", "eval/arms/sandbox.py", "eval/freeze.py",
    "rxtwin/agent/loop.py", "rxtwin/agent/providers.py", "rxtwin/agent/toolsets.py",
    "rxtwin/tools.py", "rxtwin/templates.json", "requirements.txt",
]
ARMS = ["C", "D", "E"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def build(store, csv_dir, model, order_seed):
    from .run import ArmFactory
    f = ArmFactory(store, csv_dir)
    arms = {}
    for arm in ARMS:
        ts = f.toolset(arm)
        try:
            schemas = list(ts.schemas()) + [SUBMIT_TOOL]
        finally:
            if hasattr(ts, "close"):
                ts.close()
        system = f.system(arm)
        arms[arm] = {"system_sha256": sha256_text(system), "tools_sha256": sha256_text(canonical_json(schemas)),
                     "tool_names": [s["name"] for s in schemas]}
    n_test = sum(1 for line in open("eval/sets/test.jsonl") if line.strip())
    n_dev = sum(1 for line in open("eval/sets/dev.jsonl") if line.strip())
    return {
        "model": model, "order_seed": order_seed, "k_planned": 1,
        "store": store, "store_sha256": sha256_file(store), "csv_dir": csv_dir, "csv_sha256": csv_dir_sha256(csv_dir),
        "questions": {"test": n_test, "dev": n_dev},
        "arms": arms,
        "files": {p: sha256_file(p) for p in FILES},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--csv", default="data/csv")
    ap.add_argument("--model", default="groq:qwen/qwen3.8-27b")
    ap.add_argument("--order-seed", default="rxtwin-order-2026-12-11")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)

    if a.verify:
        old = json.load(open("eval/manifest.json"))
        new = build(old["store"], old["csv_dir"], old["model"], old["order_seed"])
        diffs = [k for k in ("store_sha256", "csv_sha256", "questions", "arms") if old[k] != new[k]]
        amend = json.load(open("eval/amendments.json")) if os.path.exists("eval/amendments.json") else {}
        changed = [p for p in old["files"] if old["files"][p] != new["files"].get(p)]
        allowed = [p for p in changed if p in amend and amend[p]["sha256"] == new["files"].get(p)]
        diffs += [p for p in changed if p not in allowed and p not in ("eval/freeze.py",)]
        if "eval/freeze.py" in changed and "eval/freeze.py" not in amend:
            diffs.append("eval/freeze.py")
        if diffs:
            print("Changed since the freeze: " + ", ".join(diffs))
            return 1
        extra = f", with {len(allowed)} file(s) changed by a recorded amendment (eval/AMENDMENTS.md)" if allowed else ""
        print(f"Manifest matches: {len(old['files'])} files, 3 arms' prompts and tools, the store and the CSVs{extra}.")
        return 0

    for p in FILES:
        if not os.path.exists(p):
            print(f"Missing {p}; generate the sets first (python -m eval.generate).")
            return 2
    m = build(a.store, a.csv, a.model, a.order_seed)
    with open("eval/manifest.json", "w") as f:
        json.dump(m, f, indent=1, sort_keys=True)
        f.write("\n")
    lines = [f"{h}  {p}" for p, h in sorted(m["files"].items())]
    lines.append(f"{sha256_file('eval/manifest.json')}  eval/manifest.json")
    with open("eval/manifest.sha256", "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Froze {m['questions']['test']} test and {m['questions']['dev']} dev questions on store "
          f"{m['store_sha256'][:12]}, model {m['model']}, order seed {m['order_seed']}.")
    print(f"manifest.json sha256 {lines[-1].split()[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
