"""The pre-registered v2 analysis (eval/PREREGISTRATION_v2.md), written before any v2 run.

    python -m eval.report_v2 eval/runs/v2-cerebras-qwen3.8-27b-k1                  # held-out set, C, D, E2
    python -m eval.report_v2 eval/runs/v2retest-cerebras-qwen3.8-27b-k1 --retest   # E2 on 28 v1 questions

Held-out: the same statistics as v1 (eval/report.py and eval/stats.py): co-primary E2 minus C and D minus C over
the questions finished on all three arms, 95% paired bootstrap clustered by drug (10,000 resamples, seed 20261210),
exact McNemar on run 1 with Holm's adjustment, and the same four decision words.
Retest: E2's accuracy on v1 questions next to v1's E and C on the same questions. Labelled a retest, never a result.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

from .report import holm, load, secondary, verdict_words
from .stats import cluster_bootstrap_diff, mcnemar_exact, wilson

ARMS = ["C", "D", "E2"]
PATTERNS = {
    "B_backup_verdict": "Backup verdict", "N_nearest_independent": "Nearest independent source",
    "P_plant_exposure": "Plant exposure", "H_dated_label": "Label in force on a date",
    "U_abstain": "Data cannot answer (abstain)", "L_list_check": "List checks", "X_letter": "Company letter items",
    "K_lookup": "Lookups", "K_store_stat": "Store-wide counts",
}
V1_RUN = "eval/runs/test-cerebras-qwen3.8-27b-k1"


def held_out(run_dir, set_path):
    qs, scores, _ = load(run_dir, set_path)
    done = defaultdict(set)
    for s in scores:
        done[s["qid"]].add(s["arm"])
    full = {q for q, a in done.items() if set(ARMS) <= a}
    sub = [s for s in scores if s["qid"] in full]
    clusters = {q: qs[q]["cluster"] for q in full}
    arms = {}
    for a in ARMS:
        ss = [s for s in sub if s["arm"] == a]
        k = sum(1 for s in ss if s["correct"])
        lo, hi = wilson(k, len(ss))
        arms[a] = {"correct": k, "n": len(ss), "accuracy": k / len(ss) if ss else None, "wilson_lo": lo, "wilson_hi": hi}
    comps, ps = {}, []
    for g in ("E2", "D"):
        ci = cluster_bootstrap_diff(sub, g, "C", clusters)
        m = mcnemar_exact(sub, g, "C", run=1)
        comps[f"{g}-C"] = {**ci, "mcnemar": m, "words": verdict_words(ci)}
        ps.append(m["p"])
    for key, p in zip(("E2-C", "D-C"), holm(ps)):
        comps[key]["mcnemar"]["p_holm"] = p
    pat = defaultdict(lambda: {a: [0, 0] for a in ARMS})
    for s in sub:
        c = pat[qs[s["qid"]]["pattern"]][s["arm"]]
        c[0] += bool(s["correct"])
        c[1] += 1
    sec = secondary_v2(sub, qs, full)
    return {"run_dir": run_dir, "questions_in_set": len(qs), "questions_finished_all_arms": len(full),
            "questions_partial": sorted(q for q in done if q not in full), "arms": arms, "comparisons": comps,
            "by_pattern": {p: pat[p] for p in PATTERNS if p in pat}, "secondary": sec}


def secondary_v2(scores, qs, qids):
    import eval.report as r
    old = r.ARMS
    try:
        r.ARMS = ARMS
        return secondary(scores, qs, qids)
    finally:
        r.ARMS = old


def retest(run_dir, set_path="eval/sets/test.jsonl"):
    qs, scores, _ = load(run_dir, set_path)
    _, v1scores, _ = load(V1_RUN, set_path)
    e2 = {s["qid"]: bool(s["correct"]) for s in scores if s["arm"] == "E2"}
    v1 = {(s["arm"], s["qid"]): bool(s["correct"]) for s in v1scores}
    rows = defaultdict(lambda: {"n": 0, "E2": 0, "E_v1": 0, "C_v1": 0})
    for q, ok in e2.items():
        r = rows[qs[q]["pattern"]]
        r["n"] += 1
        r["E2"] += ok
        r["E_v1"] += v1.get(("E", q), False)
        r["C_v1"] += v1.get(("C", q), False)
    return {"label": "Retest on questions we had already seen (not a result)", "run_dir": run_dir,
            "n": len(e2), "by_pattern": dict(rows)}


def pts(x):
    return f"{100 * x:+.1f}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--set", default="eval/sets_v2/v2.jsonl")
    ap.add_argument("--retest", action="store_true")
    a = ap.parse_args(argv)
    if a.retest:
        rep = retest(a.run_dir)
        print(f"{rep['label']}: {rep['n']} questions")
        print("| Pattern | Questions | E2 (retest) | E in v1 | C in v1 |\n|---|---|---|---|---|")
        for p, r in rep["by_pattern"].items():
            print(f"| {PATTERNS.get(p, p)} | {r['n']} | {r['E2']} | {r['E_v1']} | {r['C_v1']} |")
    else:
        rep = held_out(a.run_dir, a.set)
        print(f"Held-out v2: {rep['questions_finished_all_arms']} of {rep['questions_in_set']} questions finished on all three arms")
        for arm, x in rep["arms"].items():
            print(f"  {arm}: {x['correct']} of {x['n']}")
        for k, c in rep["comparisons"].items():
            m = c["mcnemar"]
            print(f"  {k}: {pts(c['diff'])} points ({pts(c['lo'])} to {pts(c['hi'])}), McNemar {m['b']}/{m['c']}, "
                  f"Holm p {m['p_holm']:.4f}: {c['words']}")
        for p, v in rep["by_pattern"].items():
            print(f"  {PATTERNS[p]}: " + ", ".join(f"{arm} {v[arm][0]}/{v[arm][1]}" for arm in ARMS))
    json.dump(rep, open(os.path.join(a.run_dir, "report_v2.json"), "w"), indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
