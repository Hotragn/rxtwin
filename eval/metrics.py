"""Agent metrics per arm, from the tapes (team/briefs/metrics.md, section 2). Edits no frozen file.

    python -m eval.metrics                       # every finished run below, markdown to stdout
    python -m eval.metrics --json web/data/metrics.json   # also merge an "agents" block into that file

Per arm, over the questions that finished on every arm of the run:
- wall time end to end, median and p95, with and without the pacing waits (`backoff_wait_s`);
- tool calls, mean and median; input and output tokens, mean (output includes reasoning tokens);
- cost per question at list price, mean: the tape's `cost_usd`, every model call on the tape at the price in
  rxtwin/agent/providers.py, including the few answered from our response cache (so it can be slightly above the
  billed spend in eval/spend_calls.csv);
- confidently wrong rate (eval/score.py's definition);
- abstention: correct abstentions on the U questions (the data cannot answer), and abstentions on questions whose
  key is an answer (not U, not an `UNKNOWN` verdict, not a nearest source with none to find).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import defaultdict

from .report import load

RUNS = [  # (label, run dir, question set, arms, model)
    ("v1 primary", "eval/runs/test-cerebras-qwen3.8-27b-k1", "eval/sets/test.jsonl", ["C", "D", "E"], "cerebras/qwen-3.8-27b"),
    ("v1 second model", "eval/runs/test-cerebras-gpt-oss-120b-k1", "eval/sets/test.jsonl", ["C", "D", "E"], "cerebras/gpt-oss-120b"),
    ("v2 held-out", "eval/runs/v2-cerebras-qwen3.8-27b-k1", "eval/sets_v2/v2.jsonl", ["C", "D", "E2"], "cerebras/qwen-3.8-27b"),
]


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = max(0, min(len(xs) - 1, int(round(p * (len(xs) - 1)))))   # nearest rank on 0..n-1
    return xs[k]


def arm_metrics(scores, tapes, arm, qids):
    ss = [s for s in scores if s["arm"] == arm and s["qid"] in qids]
    wall = [tapes[(arm, s["qid"])].get("wall_s") or 0 for s in ss]
    work = [(tapes[(arm, s["qid"])].get("wall_s") or 0) - (tapes[(arm, s["qid"])].get("backoff_wait_s") or 0) for s in ss]
    calls = [s.get("tool_calls", 0) for s in ss]
    cost = [tapes[(arm, s["qid"])].get("cost_usd") for s in ss]
    unk = [s for s in ss if s["pattern"] == "U_abstain"]
    ans = [s for s in ss if not s["unknowable"]]
    r = lambda x, n=2: None if x is None else round(x, n)
    return {
        "n": len(ss),
        "wall_s_median": r(statistics.median(wall), 1), "wall_s_p95": r(pct(wall, 0.95), 1),
        "wall_s_median_without_pacing": r(statistics.median(work), 1), "wall_s_p95_without_pacing": r(pct(work, 0.95), 1),
        "tool_calls_mean": r(statistics.mean(calls)), "tool_calls_median": r(statistics.median(calls), 1),
        "input_tokens_mean": round(statistics.mean(s["tokens_in"] for s in ss)),
        "output_tokens_mean": round(statistics.mean(s["tokens_out"] for s in ss)),
        "cost_usd_per_question": r(statistics.mean(cost), 4) if all(c is not None for c in cost) else None,
        "cost_usd_total": r(sum(cost), 2) if all(c is not None for c in cost) else None,
        "confidently_wrong": sum(1 for s in ss if s["confidently_wrong"]),
        "confidently_wrong_rate": r(sum(1 for s in ss if s["confidently_wrong"]) / len(ss), 4),
        "abstain_questions_n": len(unk), "abstained_correctly": sum(1 for s in unk if s["correct"]),
        "answerable_n": len(ans), "abstained_on_answerable": sum(1 for s in ans if s["abstained"]),
    }


def run_metrics(run_dir, set_path, arms):
    qs, scores, tapes = load(run_dir, set_path)
    done = defaultdict(set)
    for s in scores:
        done[s["qid"]].add(s["arm"])
    full = {q for q, a in done.items() if set(arms) <= a}
    return {"n_questions": len(full), "arms": {a: arm_metrics(scores, tapes, a, full) for a in arms}}


def markdown(label, model, m):
    out = [f"### {label} ({model}, {m['n_questions']} questions)\n",
           "| Agent | Wall time median / p95 | Without pacing waits, median / p95 | Tool calls mean / median | "
           "Tokens in / out, mean | Cost per question | Confidently wrong | Abstained correctly (U questions) | Abstained when the data has an answer |",
           "|---|---|---|---|---|---|---|---|---|"]
    for a, x in m["arms"].items():
        cost = "n/a" if x["cost_usd_per_question"] is None else f"${x['cost_usd_per_question']:.4f}"
        out.append(f"| {a} | {x['wall_s_median']} s / {x['wall_s_p95']} s | {x['wall_s_median_without_pacing']} s / "
                   f"{x['wall_s_p95_without_pacing']} s | {x['tool_calls_mean']} / {x['tool_calls_median']} | "
                   f"{x['input_tokens_mean']:,} / {x['output_tokens_mean']:,} | {cost} | {x['confidently_wrong']} of {x['n']} | "
                   f"{x['abstained_correctly']} of {x['abstain_questions_n']} | {x['abstained_on_answerable']} of {x['answerable_n']} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    block = {"source": "python -m eval.metrics (tapes in eval/runs)", "runs": []}
    for label, run_dir, set_path, arms, model in RUNS:
        if not os.path.isdir(os.path.join(run_dir, "tapes")):
            continue
        m = run_metrics(run_dir, set_path, arms)
        if not m["n_questions"]:
            continue
        print(markdown(label, model, m))
        block["runs"].append({"label": label, "model": model, "run_id": os.path.basename(run_dir), **m})
    if a.json:
        page = json.load(open(a.json)) if os.path.exists(a.json) else {}
        page["agents"] = block
        json.dump(page, open(a.json, "w"), indent=1)
        print(f"wrote the agents block of {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
