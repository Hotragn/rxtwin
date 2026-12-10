"""Cross-check the two key implementations (eval/truth.py in Python, eval/keys_cypher.py in Cypher).
Usage: python -m eval.dev.xcheck CSV_DIR STORE.rl"""
import random, time, collections, sys
from eval.data import load_tables
from eval.truth import Truth
from eval.keys_cypher import CypherKeys
D = sys.argv[1] if len(sys.argv) > 1 else "/tmp/rxtwin_devfix"
T = Truth(load_tables(D)); C = CypherKeys(sys.argv[2] if len(sys.argv) > 2 else D + "/dev.rl")
rng = random.Random(1)
drugs = [d for d, ps in T.drug_products.items() if len(ps) >= 2]
bad = 0; cnt = collections.Counter(); t0 = time.time()
for _ in range(1500):
    d = rng.choice(drugs); a, b = rng.sample(sorted(T.drug_products[d]), 2)
    v1, v2 = T.verdict(a, b, "2026-12-10"), C.verdict(a, b, "2026-12-10"); cnt[v1] += 1
    if v1 != v2: bad += 1; print("VERDICT MISMATCH", a, b, v1, v2)
print("verdicts", dict(cnt), "mismatch", bad, round(time.time()-t0,1), "s")
bad = 0; st = collections.Counter(); t0 = time.time()
for p in rng.sample(T.products, 300):
    ev = rng.choice([None, "helene-2024", "rocky-mount-2023"])
    r1, r2 = T.nearest(p, "2026-12-10", ev), C.nearest(p, "2026-12-10", ev); st[(r1[0], r1[1])] += 1
    if r1 != r2: bad += 1; print("NEAREST MISMATCH", p, ev, r1[:2], len(r1[2]), r2[:2], len(r2[2]), list(r1[2]^r2[2])[:5])
print("nearest", dict(st), "mismatch", bad, round(time.time()-t0,1), "s")
bad = 0
for s in rng.sample(sorted(T.site_made), 200):
    if T.exposure(s) != C.exposure(s, "2026-12-10"): bad += 1
print("exposure mismatch", bad)
print("no factory", len(T.products_no_factory()), C.product_count_no_factory("2026-12-10"))
