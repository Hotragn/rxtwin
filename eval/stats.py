"""Statistics for the eval, fixed before any scored run (eval/PREREGISTRATION.md).

- The unit is the question. A question's score in an arm is its mean correct over the k runs.
- Paired bootstrap over clusters (a cluster is a drug, a plant, a letter or the whole store), 10,000 resamples,
  95% percentile interval on the difference in mean score between two arms (Miller 2024, arXiv 2411.00640).
- Exact McNemar test on run 1 (McNemar 1947, DOI 10.1007/BF02295996).
- pass^k: per question C(c, k) / C(n, k), c correct out of n runs, averaged (Yao et al., tau-bench, arXiv 2406.12045).
- Wilson interval for small proportions such as the letter items.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict


def by_question(scores, arm, field="correct"):
    """{qid: [values over runs]} for one arm."""
    d = defaultdict(list)
    for s in scores:
        if s["arm"] == arm:
            d[s["qid"]].append(float(bool(s[field])))
    return d


def accuracy(scores, arm):
    q = by_question(scores, arm)
    return sum(sum(v) / len(v) for v in q.values()) / len(q) if q else float("nan")


def pass_hat_k(scores, arm, k):
    q = by_question(scores, arm)
    vals = []
    for v in q.values():
        n, c = len(v), int(sum(v))
        if n < k:
            continue
        vals.append(math.comb(c, k) / math.comb(n, k))
    return sum(vals) / len(vals) if vals else float("nan")


def cluster_bootstrap_diff(scores, arm_a, arm_b, clusters, reps=10000, seed=20261210):
    """95% CI for mean(a) - mean(b) over questions both arms answered, resampling clusters."""
    qa, qb = by_question(scores, arm_a), by_question(scores, arm_b)
    qids = sorted(set(qa) & set(qb))
    diff = {q: sum(qa[q]) / len(qa[q]) - sum(qb[q]) / len(qb[q]) for q in qids}
    groups = defaultdict(list)
    for q in qids:
        groups[clusters[q]].append(diff[q])
    keys = sorted(groups)
    point = sum(diff.values()) / len(diff) if diff else float("nan")
    rng = random.Random(seed)
    stats = []
    for _ in range(reps):
        tot = n = 0
        for _ in keys:
            g = groups[keys[rng.randrange(len(keys))]]
            tot += sum(g)
            n += len(g)
        stats.append(tot / n)
    stats.sort()
    return {"diff": point, "lo": stats[int(0.025 * reps)], "hi": stats[int(0.975 * reps) - 1],
            "n_questions": len(qids), "n_clusters": len(keys)}


def mcnemar_exact(scores, arm_a, arm_b, run=1):
    """Exact two-sided McNemar on one run: b = a right and b wrong, c = the reverse."""
    ra = {s["qid"]: bool(s["correct"]) for s in scores if s["arm"] == arm_a and s.get("run") == run}
    rb = {s["qid"]: bool(s["correct"]) for s in scores if s["arm"] == arm_b and s.get("run") == run}
    qids = set(ra) & set(rb)
    b = sum(1 for q in qids if ra[q] and not rb[q])
    c = sum(1 for q in qids if rb[q] and not ra[q])
    n = b + c
    if n == 0:
        return {"b": 0, "c": 0, "p": 1.0}
    tail = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n
    return {"b": b, "c": c, "p": min(1.0, 2 * tail)}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (centre - half, centre + half)


def pattern_sign_test(scores, arm_a, arm_b, patterns):
    """How many patterns favour a over b, and the one-sided sign-test p (ties dropped)."""
    wins = losses = 0
    for p in patterns:
        sa = [s for s in scores if s["pattern"] == p]
        a, b = accuracy(sa, arm_a), accuracy(sa, arm_b)
        if a > b:
            wins += 1
        elif b > a:
            losses += 1
    n = wins + losses
    p = sum(math.comb(n, i) for i in range(wins, n + 1)) / 2 ** n if n else 1.0
    return {"favour": wins, "against": losses, "ties": len(patterns) - n, "p_one_sided": p}
