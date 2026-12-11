"""Turn a finished run into the pre-registered analysis.

    python -m eval.report eval/runs/test-cerebras-qwen3.8-27b-k1 [--page web/data/results.json]

Re-scores every tape with eval/score.py against the frozen questions. Then it writes:
- <run>/report.json: every number, for docs/results.md
- markdown tables on stdout
- with --page, the page's scoreboard JSON ({title, summary, preregistered, table, notes})

Analysis (eval/PREREGISTRATION.md, amendment 2):
- Primary: questions finished on all three arms. E minus C and D minus C, with a 95% paired bootstrap
  clustered by drug (10,000 resamples, seed 20261210), plus exact McNemar on run 1 with Holm's adjustment.
- Sensitivity: the same over questions with no provider_limit outcome on any arm.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter, defaultdict

from .score import score_tape
from .stats import cluster_bootstrap_diff, mcnemar_exact, wilson

ARMS = ["C", "D", "E"]
NAMES = {"C": "C, sandbox (pandas and DuckDB)", "D": "D, Relate MCP server (read_cypher)", "E": "E, typed graph tools"}
PATTERN_NAMES = {
    "B_backup_verdict": "Backup verdict", "N_nearest_independent": "Nearest independent source",
    "P_plant_exposure": "Plant exposure", "H_dated_label": "Label in force on a date",
    "U_abstain": "Data cannot answer (abstain)", "X_letter": "Company letter items",
    "K_lookup": "Lookups", "K_store_stat": "Store-wide counts (sandbox should win)",
}


def load(run_dir, set_path):
    qs = {json.loads(l)["id"]: json.loads(l) for l in open(set_path) if l.strip()}
    scores, tapes = [], {}
    for f in sorted(glob.glob(os.path.join(run_dir, "tapes", "*", "*.json"))):
        t = json.load(open(f))
        q = qs.get(t.get("qid"))
        if q is None or t.get("outcome") == "error":
            continue
        s = score_tape(q, t)
        s["tokens_in"] = t["usage"].get("input_tokens", 0)
        s["tokens_out"] = t["usage"].get("output_tokens", 0) + t["usage"].get("thinking_tokens", 0)
        s["wall_s"] = t.get("wall_s", 0)
        s["provider"] = (t.get("model") or {}).get("model", "")
        scores.append(s)
        tapes[(s["arm"], s["qid"])] = t
    return qs, scores, tapes


def verdict_words(ci):
    if ci["lo"] > 0:
        return "graph arm wins" if ci["diff"] >= 0.10 else "graph arm wins modestly"
    if ci["hi"] < 0:
        return "sandbox wins"
    return "tie"


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def compare(scores, qs, qids, label):
    sub = [s for s in scores if s["qid"] in qids]
    clusters = {q: qs[q]["cluster"] for q in qids}
    out = {"label": label, "n_questions": len(qids), "arms": {}, "comparisons": {}}
    for a in ARMS:
        ss = [s for s in sub if s["arm"] == a]
        k = sum(1 for s in ss if s["correct"])
        lo, hi = wilson(k, len(ss))
        out["arms"][a] = {"correct": k, "n": len(ss), "accuracy": k / len(ss) if ss else None, "wilson_lo": lo, "wilson_hi": hi}
    mc = {}
    for g in ("E", "D"):
        ci = cluster_bootstrap_diff(sub, g, "C", clusters)
        m = mcnemar_exact(sub, g, "C", run=1)
        out["comparisons"][f"{g}-C"] = {**ci, "mcnemar": m, "words": verdict_words(ci)}
        mc[g] = m.get("p")
    adj = holm([mc["E"], mc["D"]])
    out["comparisons"]["E-C"]["mcnemar"]["p_holm"] = adj[0]
    out["comparisons"]["D-C"]["mcnemar"]["p_holm"] = adj[1]
    return out


def secondary(scores, qs, qids):
    res = {}
    for a in ARMS:
        ss = [s for s in scores if s["arm"] == a and s["qid"] in qids]
        u = [s for s in ss if qs[s["qid"]]["pattern"] == "U_abstain"]
        res[a] = {
            "confidently_wrong": sum(1 for s in ss if s["confidently_wrong"]),
            "abstain_correct": sum(1 for s in u if s["correct"]), "abstain_n": len(u),
            "cited": sum(s.get("cited", 0) for s in ss), "cited_valid": sum(s.get("cited_valid", 0) for s in ss),
            "tool_calls_mean": sum(s.get("tool_calls", 0) for s in ss) / len(ss) if ss else None,
            "tokens_in": sum(s["tokens_in"] for s in ss), "tokens_out": sum(s["tokens_out"] for s in ss),
            "wall_s_median": sorted(s["wall_s"] for s in ss)[len(ss) // 2] if ss else None,
            "outcomes": dict(Counter(s["outcome"] for s in ss)),
        }
    return res


def by_pattern(scores, qs, qids):
    d = defaultdict(lambda: {a: [0, 0] for a in ARMS})
    for s in scores:
        if s["qid"] in qids:
            c = d[qs[s["qid"]]["pattern"]][s["arm"]]
            c[0] += bool(s["correct"])
            c[1] += 1
    return {p: d[p] for p in PATTERN_NAMES if p in d}


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def pts(x):
    return f"{100 * x:+.1f}"


def markdown(rep):
    lines = []
    for block in ("primary", "sensitivity"):
        r = rep[block]
        lines.append(f"### {r['label']} ({r['n_questions']} questions)\n")
        lines.append("| Arm | Correct | Accuracy | 95% Wilson interval |")
        lines.append("|---|---|---|---|")
        for a in ARMS:
            x = r["arms"][a]
            lines.append(f"| {NAMES[a]} | {x['correct']} of {x['n']} | {pct(x['accuracy'])} | {pct(x['wilson_lo'])} to {pct(x['wilson_hi'])} |")
        lines.append("")
        lines.append("| Comparison | Difference (points) | 95% clustered bootstrap | McNemar b / c | p (Holm) | In the pre-registered words |")
        lines.append("|---|---|---|---|---|---|")
        for k, c in r["comparisons"].items():
            m = c["mcnemar"]
            lines.append(f"| {k} | {pts(c['diff'])} | {pts(c['lo'])} to {pts(c['hi'])} | {m.get('b')} / {m.get('c')} | "
                         f"{m.get('p_holm'):.3f} | {c['words']} |")
        lines.append("")
    lines.append("### By pattern (primary set)\n")
    lines.append("| Pattern | C | D | E |")
    lines.append("|---|---|---|---|")
    for p, v in rep["by_pattern"].items():
        lines.append(f"| {PATTERN_NAMES[p]} | " + " | ".join(f"{v[a][0]} of {v[a][1]}" for a in ARMS) + " |")
    lines.append("")
    lines.append("### Secondary (primary set)\n")
    lines.append("| Arm | Confidently wrong | Abstained correctly | Cited keys found in own tool output | Mean tool calls | Tokens in / out | Median wall time | Outcomes |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for a in ARMS:
        x = rep["secondary"][a]
        oc = ", ".join(f"{k} {v}" for k, v in sorted(x["outcomes"].items()))
        lines.append(f"| {a} | {x['confidently_wrong']} | {x['abstain_correct']} of {x['abstain_n']} | {x['cited_valid']} of {x['cited']} | "
                     f"{x['tool_calls_mean']:.1f} | {x['tokens_in']:,} / {x['tokens_out']:,} | {x['wall_s_median']:.0f} s | {oc} |")
    return "\n".join(lines)


def page_json(rep, meta):
    p = rep["primary"]
    e, d = p["comparisons"]["E-C"], p["comparisons"]["D-C"]
    a = p["arms"]
    cover = (f"{p['n_questions']} of the {rep['questions_in_set']} frozen questions finished on all three arms "
             f"before the run reached its spending cap. " if rep.get("stopped") else "")
    lead = f"On these {p['n_questions']} questions" if cover else f"On {p['n_questions']} frozen questions"
    summary = (cover + f"{lead}, one model ({meta['model']}) answered "
               f"{a['C']['correct']} correctly with a pandas sandbox, {a['D']['correct']} with Relate's Cypher tool and "
               f"{a['E']['correct']} with typed graph tools. Typed tools minus sandbox: {pts(e['diff'])} points "
               f"({pts(e['lo'])} to {pts(e['hi'])}), {e['words']}. Cypher minus sandbox: {pts(d['diff'])} points "
               f"({pts(d['lo'])} to {pts(d['hi'])}), {d['words']}.")
    rows = []
    for arm in ARMS:
        x, s = a[arm], rep["secondary"][arm]
        rows.append([NAMES[arm], f"{x['correct']} of {x['n']}", pct(x["accuracy"]), str(s["confidently_wrong"]),
                     f"{s['abstain_correct']} of {s['abstain_n']}", f"{s['tool_calls_mean']:.1f}"])
    return {
        "title": "Three agents, one model, the same frozen questions",
        "summary": summary,
        "preregistered": f"eval/PREREGISTRATION.md, frozen in commit {meta['freeze_commit']} before any test run",
        "table": {"columns": ["Arm", "Correct", "Accuracy", "Confidently wrong", "Abstained correctly", "Tool calls per question"],
                  "rows": rows},
        "notes": [
            f"Run once per question (k = 1); the pre-registered pass^3 rule needs three runs and was not tested.",
            f"Intervals are 95% paired bootstrap intervals clustered by drug. Details and every pattern: docs/results.md.",
            f"Model {meta['model']}; run {meta['run_id']}.",
        ],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--set", default="eval/sets/test.jsonl")
    ap.add_argument("--page", default=None)
    ap.add_argument("--freeze-commit", default="3b0af13")
    a = ap.parse_args(argv)
    qs, scores, _ = load(a.run_dir, a.set)
    done = defaultdict(set)
    for s in scores:
        done[s["qid"]].add(s["arm"])
    full = {q for q, arms in done.items() if set(ARMS) <= arms}
    limited = {s["qid"] for s in scores if s["outcome"] == "provider_limit"}
    meta = json.load(open(os.path.join(a.run_dir, "meta.json")))
    meta["freeze_commit"] = a.freeze_commit
    rep = {
        "run_id": meta["run_id"], "model": meta["model"], "store_sha256": meta["store_sha256"],
        "questions_in_set": len(qs), "questions_finished_all_arms": len(full),
        "questions_partial": sorted(q for q in done if q not in full),
        "stopped": json.load(open(os.path.join(a.run_dir, "STOPPED.json"))) if os.path.exists(os.path.join(a.run_dir, "STOPPED.json")) else None,
        "provider_limit_by_arm": {arm: sum(1 for s in scores if s["arm"] == arm and s["outcome"] == "provider_limit") for arm in ARMS},
        "primary": compare(scores, qs, full, "All questions finished on all three arms"),
        "sensitivity": compare(scores, qs, full - limited, "Questions with no provider_limit outcome on any arm"),
        "by_pattern": by_pattern(scores, qs, full),
        "secondary": secondary(scores, qs, full),
    }
    json.dump(rep, open(os.path.join(a.run_dir, "report.json"), "w"), indent=1, default=str)
    print(markdown(rep))
    if a.page:
        meta["model"] = meta["model"].split(":", 1)[-1]
        json.dump(page_json(rep, meta), open(a.page, "w"), indent=1)
        print(f"\nwrote {a.page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
