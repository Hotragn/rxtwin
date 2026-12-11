"""Research's own recount of docs/metrics.md section 2 (agent metrics per agent), straight from the tapes.

Written apart from eval/metrics.py. Reads each tape's wall_s, backoff_wait_s, tool_calls, usage and cost_usd, and the
frozen scorer's verdict stored on the tape (score.correct, confidently_wrong, abstained). Questions come from the set.

    python -m research.metrics_check eval/runs/test-cerebras-qwen3.8-27b-k1 [--set eval/sets/test.jsonl] [--arms C,D,E]
"""
import argparse
import glob
import json
import math
import os
import statistics


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, math.ceil(0.95 * len(xs)) - 1)]


def answer_bearing(q):
    """True when the key is an answer the data holds: not U, not an UNKNOWN verdict, not 'none to find'."""
    if q["pattern"].startswith("U"):
        return False
    k = q.get("key") or {}
    if k.get("verdict") in ("UNKNOWN",) or k.get("status") in ("NONE_FOUND", "UNKNOWN"):
        return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--set", default="eval/sets/test.jsonl")
    ap.add_argument("--arms", default="C,D,E")
    a = ap.parse_args(argv)
    qs = {q["id"]: q for q in map(json.loads, open(a.set, encoding="utf-8"))}
    arms = a.arms.split(",")
    tapes = {arm: {} for arm in arms}
    for arm in arms:
        for f in sorted(glob.glob(os.path.join(a.run, "tapes", arm, "*.json"))):
            t = json.load(open(f, encoding="utf-8"))
            tapes[arm][t["qid"]] = t
    common = sorted(set.intersection(*(set(tapes[x]) for x in arms)) & set(qs))
    print(f"{a.run}: {len(common)} questions on every agent")
    for arm in arms:
        ts = [tapes[arm][q] for q in common]
        wall = [t["wall_s"] for t in ts]
        net = [t["wall_s"] - (t.get("backoff_wait_s") or 0) for t in ts]
        calls = [t["tool_calls"] for t in ts]
        tin = [t["usage"]["input_tokens"] for t in ts]
        tout = [t["usage"]["output_tokens"] + (t["usage"].get("thinking_tokens") or 0) for t in ts]
        cost = [t["cost_usd"] for t in ts]
        u = [t for t in ts if qs[t["qid"]]["pattern"].startswith("U")]
        ab = [t for t in ts if answer_bearing(qs[t["qid"]])]
        print(f"{arm}: wall {statistics.median(wall):.1f} / {p95(wall):.1f} s | net {statistics.median(net):.1f} / {p95(net):.1f} s"
              f" | calls {statistics.mean(calls):.2f} / {statistics.median(calls):.1f} | tokens {statistics.mean(tin):,.0f} / {statistics.mean(tout):,.0f}"
              f" | cost ${statistics.mean(cost):.4f} | cw {sum(t['score']['confidently_wrong'] for t in ts)} of {len(ts)}"
              f" | U abstained {sum(t['score']['abstained'] for t in u)} of {len(u)}"
              f" | abstained with an answer {sum(t['score']['abstained'] for t in ab)} of {len(ab)}")
        by = {}
        for t in ab:
            if t["score"]["abstained"]:
                by[qs[t["qid"]]["pattern"]] = by.get(qs[t["qid"]]["pattern"], 0) + 1
        print(f"   abstained with an answer, by pattern: {by}")


if __name__ == "__main__":
    main()
