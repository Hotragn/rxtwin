"""Independent recount of the frozen eval, for checking docs/results.md before any number is published.

    .venv/bin/python -m research.recount eval/runs/test-cerebras-qwen3.8-27b-k1 [--json]

What it does, without using eval/report.py or eval/stats.py:
1. Rescores every tape with the frozen scorer (eval/score.py, hashed in eval/manifest.json) against the
   frozen keys (eval/sets/test.jsonl), and counts any tape whose stored score differs.
2. Takes the questions that finished on all three arms (C, D, E) in run 1, as the pre-registration says.
3. Per arm: correct, accuracy with a Wilson 95% interval, confidently wrong, abstentions on U questions,
   outcomes that are not answers.
4. E minus C and D minus C: the paired difference, an exact two-sided McNemar p on the discordant pairs,
   Holm-adjusted over the two, and a 95% bootstrap interval that resamples clusters (drugs), 10,000 times.
   The seed is ours (20261211), so the bootstrap ends can differ from ml's in the last digit.
5. The same bootstrap run the pre-registered way (seed 20261210, clusters in sorted order, as
   PREREGISTRATION.md fixes it), the share of resamples at or above 0, and with --seeds N how many of
   seeds 0 to N-1 would give an interval that contains 0. Written here, not imported from eval/stats.py.
Owner: research.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar: binomial test of min(b, c) on b + c trials at 0.5."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out = [0.0] * len(ps)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


def cluster_bootstrap(diffs_by_cluster: dict[str, list[int]], reps: int = 10_000, seed: int = 20261211):
    rng = random.Random(seed)
    clusters = list(diffs_by_cluster)
    stats = []
    for _ in range(reps):
        tot = n = 0
        for _ in clusters:
            d = diffs_by_cluster[rng.choice(clusters)]
            tot += sum(d)
            n += len(d)
        stats.append(tot / n)
    stats.sort()
    return stats[int(0.025 * reps)], stats[int(0.975 * reps) - 1]


def prereg_bootstrap(diffs_by_cluster: dict[str, list[int]], seed: int = 20261210, reps: int = 10_000):
    """Clusters in sorted order, one randrange draw per cluster, percentile ends: the procedure
    PREREGISTRATION.md fixes. Returns (lo, hi, share of resamples at or above 0)."""
    keys = sorted(diffs_by_cluster)
    rng = random.Random(seed)
    stats = []
    for _ in range(reps):
        tot = n = 0
        for _ in keys:
            d = diffs_by_cluster[keys[rng.randrange(len(keys))]]
            tot += sum(d)
            n += len(d)
        stats.append(tot / n)
    stats.sort()
    return stats[int(0.025 * reps)], stats[int(0.975 * reps) - 1], sum(1 for x in stats if x >= 0) / reps


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--set", default=os.path.join(ROOT, "eval", "sets", "test.jsonl"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--arms", default="C,D,E", help="baseline first, then the arms compared with it (v2: C,D,E2)")
    ap.add_argument("--seeds", type=int, default=0, help="also count, over seeds 0 to N-1, how often the interval contains 0")
    a = ap.parse_args(argv)

    from eval import score as S
    qs = {q["id"]: q for q in map(json.loads, open(a.set, encoding="utf-8"))}
    tapes = {}
    restored = Counter()
    for f in sorted(glob.glob(os.path.join(a.run_dir, "tapes", "*", "*.json"))):
        t = json.load(open(f, encoding="utf-8"))
        if t.get("run", 1) != 1:
            continue
        fresh = S.score_tape(qs[t["qid"]], t)
        stored = t.get("score") or {}
        for k in ("correct", "confidently_wrong", "abstained"):
            if stored.get(k) != fresh.get(k):
                restored[k] += 1
        tapes[(t["qid"], t["arm"])] = (t, fresh)

    arms = a.arms.split(",")
    base, graph = arms[0], arms[:0:-1]  # v1: compare E then D with C, as the pre-registration lists them
    done = sorted(q for q in qs if all((q, arm) in tapes for arm in arms))
    out = {"run_dir": a.run_dir, "tapes": len(tapes), "stored_score_differs": dict(restored),
           "finished_all_three": len(done), "of": len(qs), "arms": {}, "comparisons": {}}
    models = Counter(str(t["model"].get("model")) for t, _ in tapes.values())
    out["models"] = dict(models)
    for arm in arms:
        sc = [tapes[(q, arm)][1] for q in done]
        k = sum(1 for s in sc if s["correct"])
        lo, hi = wilson(k, len(sc))
        u = [s for q, s in zip(done, sc) if qs[q]["pattern"].startswith("U")]
        by_pattern = defaultdict(lambda: [0, 0])
        for q, s in zip(done, sc):
            by_pattern[qs[q]["pattern"]][0] += int(bool(s["correct"]))
            by_pattern[qs[q]["pattern"]][1] += 1
        out["arms"][arm] = {
            "correct": k, "n": len(sc), "accuracy": round(k / len(sc), 4) if sc else None,
            "wilson95": [round(lo, 4), round(hi, 4)],
            "confidently_wrong": sum(1 for s in sc if s.get("confidently_wrong")),
            "u_abstained": f"{sum(1 for s in u if s['correct'])} of {len(u)}",
            "outcomes": dict(Counter(tapes[(q, arm)][0]["outcome"] for q in done)),
            "by_pattern": {p: f"{c} of {n}" for p, (c, n) in sorted(by_pattern.items())},
        }
    ps = []
    for g in graph:
        b = c = 0
        by_cluster = defaultdict(list)
        for q in done:
            x = int(bool(tapes[(q, g)][1]["correct"]))
            y = int(bool(tapes[(q, base)][1]["correct"]))
            b += x and not y
            c += y and not x
            by_cluster[qs[q].get("cluster", q)].append(x - y)
        diff = (out["arms"][g]["correct"] - out["arms"][base]["correct"]) / len(done) if done else None
        lo, hi = cluster_bootstrap(by_cluster) if done else (None, None)
        p = mcnemar_exact(b, c)
        ps.append(p)
        plo, phi, ge0 = prereg_bootstrap(by_cluster) if done else (None, None, None)
        ties = sum(1 for sd in range(a.seeds) if prereg_bootstrap(by_cluster, seed=sd)[1] >= 0) if done else 0
        out["comparisons"][f"{g}-{base}"] = {"diff": round(diff, 4) if diff is not None else None,
                                         "bootstrap95": [round(lo, 4), round(hi, 4)] if done else None,
                                         "discordant": {f"{g} right, {base} wrong": b, f"{base} right, {g} wrong": c},
                                         "mcnemar_p": round(p, 4), "clusters": len(by_cluster),
                                         "prereg_bootstrap95": [round(plo, 4), round(phi, 4)] if done else None,
                                         "prereg_share_at_or_above_0": ge0,
                                         "seeds_tried": a.seeds, "seeds_giving_tie": ties}
    for (key, _), ph in zip(out["comparisons"].items(), holm(ps)):
        out["comparisons"][key]["holm_p"] = round(ph, 4)

    if a.json:
        print(json.dumps(out, indent=1))
        return 0
    print(f"{out['tapes']} run-1 tapes; {len(done)} of {len(qs)} questions finished on {", ".join(arms)}; models {out['models']}")
    print(f"stored scores that differ from a fresh rescore: {dict(restored) or 'none'}")
    for arm in arms:
        r = out["arms"][arm]
        print(f"  {arm}: {r['correct']} of {r['n']} ({r['accuracy']:.1%}), Wilson 95% {r['wilson95']}, "
              f"confidently wrong {r['confidently_wrong']}, U abstained {r['u_abstained']}, outcomes {r['outcomes']}")
    for key, r in out["comparisons"].items():
        print(f"  {key}: {r['diff']:+.1%}, bootstrap 95% {r['bootstrap95']} over {r['clusters']} clusters, "
              f"discordant {r['discordant']}, McNemar p {r['mcnemar_p']}, Holm p {r['holm_p']}")
        print(f"     pre-registered bootstrap (seed 20261210): {r['prereg_bootstrap95']}, "
              f"share at or above 0 {r['prereg_share_at_or_above_0']}"
              + (f", tie for {r['seeds_giving_tie']} of {r['seeds_tried']} seeds" if r['seeds_tried'] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
