"""Generate the v2 held-out question set, with keys computed twice.

    python -m eval.generate_v2 --out eval/sets_v2

Writes eval/sets_v2/v2.jsonl (the held-out test set), eval/sets_v2/v2dev.jsonl (3 questions used only to
measure cost) and eval/sets_v2/generation_log.json.

Rules (eval/PREREGISTRATION_v2.md):
- A new seed, `rxtwin-v2-2026-12-11`.
- No drug that appears in any v1 question (test or dev) is used. A drug counts as used when it is a v1
  question's cluster or the drug of any NDC written anywhere in a v1 question line.
- v1's patterns at smaller sizes, with v1's question wording, plus list checks (L): a list of 8 to 20
  products checked against one plant on one date.
- Every key comes from eval/truth.py (Python over the CSVs) or the Python half below, and is checked against
  eval/keys_cypher.py or the Cypher half below. A question whose two keys disagree is dropped and logged.

eval/generate.py, eval/truth.py and eval/keys_cypher.py are v1 files and are imported, never changed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from collections import Counter

from .data import csv_dir_sha256, load_tables
from .generate import FIELD, Gen, check_ids, stable
from .keys_cypher import IN_FORCE, CypherKeys
from .truth import TODAY, Truth

SEED = "rxtwin-v2-2026-12-11"

# pattern: (v2 size, v2dev size, expectation for typed tools (E2) vs code sandbox)
PLAN_V2 = {
    "B_backup_verdict": (8, 1, "graph should win or tie"),
    "N_nearest_independent": (5, 0, "graph should win"),
    "P_plant_exposure": (3, 0, "graph should win or tie"),
    "H_dated_label": (3, 1, "graph should win or tie"),
    "U_abstain": (3, 1, "graph should win or tie"),
    "L_list_check": (7, 1, "tie: one query in the sandbox, one batch call for the typed tools"),
    "K_lookup": (7, 0, "tie: one-hop lookups"),
    "K_store_stat": (6, 1, "tie: whole-store counts, now that the typed tools are meant to cover them"),
}

NDC_RE = re.compile(r"\b(\d{4,5}-\d{3,4})(?:-\d{1,2})?\b")


def v1_drugs(T: Truth, paths=("eval/sets/test.jsonl", "eval/sets/dev.jsonl")) -> set:
    used = set()
    drug_ids = set(T.drug_products)
    for path in paths:
        for line in open(path):
            if not line.strip():
                continue
            q = json.loads(line)
            if q.get("cluster") in drug_ids:
                used.add(q["cluster"])
            for m in NDC_RE.finditer(line):
                p = T.by_norm_ndc.get(m.group(1)) or (m.group(1) if m.group(1) in T.drug_of else None)
                if p and T.drug_of.get(p):
                    used.add(T.drug_of[p])
            for d in drug_ids & set(re.findall(r"[A-Z0-9 ,.+()/'-]+\|[A-Z]+", line)):
                used.add(d)
    return used


def is_v2dev_drug(drug: str) -> bool:
    return int(hashlib.sha256(f"v2dev|{drug}".encode()).hexdigest(), 16) % 6 == 0


class CypherKeysV2(CypherKeys):
    """The Cypher half for the new key kinds. Written against the store, apart from the Python half."""

    def labeler_duns(self, p):
        r = self.q("MATCH (l:Labeler)-[:LABELS]->(:Product {id: $p}) RETURN collect(DISTINCT l.duns) AS d", p=p)
        return sorted(r[0]["d"]) if r else []

    def labeler_product_count(self, lid):
        return self.q("MATCH (:Labeler {id: $l})-[:LABELS]->(p:Product) RETURN count(DISTINCT p) AS n", l=lid)[0]["n"]

    def list_check(self, ndcs, site_id, d):
        r = self.q(f"""UNWIND $ps AS pid MATCH (p:Product {{id: pid}})-[m:MADE_AT]->(:Site {{id: $s}})
                       WHERE {IN_FORCE} RETURN collect(DISTINCT p.id) AS ps""", ps=list(ndcs), s=site_id, d=d)
        return sorted(r[0]["ps"]) if r else []


class GenV2(Gen):
    def __init__(self, T, C, split, seed, letters, exclude):
        super().__init__(T, C, split, seed, letters)
        want_dev = split == "v2dev"
        self.drugs = sorted(d for d in T.drug_products if d not in exclude and is_v2dev_drug(d) == want_dev)
        keep = set(self.drugs)
        self.products = sorted(p for p in T.products if T.drug_of.get(p) in keep)

    def size(self, pattern):
        return PLAN_V2[pattern][0] if self.split == "v2" else PLAN_V2[pattern][1]

    def add(self, pattern, question, atype, key, cluster, hop_signature, params):
        n = len([q for q in self.qs if q["pattern"] == pattern]) + 1
        prefix = {"K_lookup": "KL", "K_store_stat": "KS"}.get(pattern, pattern.split("_")[0])
        self.qs.append({"id": f"{self.split}-{prefix}{n:02d}", "set": self.split, "pattern": pattern,
                        "question": question + " " + FIELD[atype], "answer_type": atype, "key": key,
                        "cluster": cluster, "hop_signature": hop_signature, "params": params,
                        "expect": PLAN_V2[pattern][2]})

    # ------------------------------------------------------------ L: a buyer's list against one plant and date
    def list_checks(self):
        n = self.size("L_list_check")
        if not n:
            return
        T, C = self.T, self.C
        keep = set(self.drugs)
        dates = [TODAY] + sorted(set(self.events.values()))
        sites = sorted(T.site_made)
        self.rng.shuffle(sites)
        got = 0
        for s in sites:
            r = stable(self.seed, "L", s)
            d = r.choice(dates)
            exposed = sorted(T.exposure(s, d))
            if not 3 <= len(exposed) <= 12 or {T.drug_of.get(p) for p in exposed} - keep:
                continue
            # other products of the same drugs that the plant does not make on that date: the near misses
            pool = sorted({q for p in exposed for q in T.drug_products[T.drug_of[p]]} - set(exposed))
            if len(pool) < 3:
                continue
            k = min(len(pool), r.randint(5, 20 - len(exposed)))
            listed = sorted(set(r.sample(exposed, len(exposed))) | set(r.sample(pool, k)))
            if not 8 <= len(listed) <= 20:
                continue
            r.shuffle(listed)
            key = sorted(p for p in listed if s in T.factories(p, d))
            if C.list_check(listed, s, d) != key:
                self.log["L_disagree"] += 1
                continue
            duns = T.site_duns[s]
            when = "today" if d == TODAY else f"on {d}"
            q = (f"A buyer has a list of products: {', '.join(listed)}. Which of them had a label in force {when} that named "
                 f"the plant with DUNS {duns} as a factory? List their NDCs.")
            self.add("L_list_check", q, "keys", {"keys": key}, "site:" + s, "Product-MADE_AT-Site, dated, over a list",
                     {"ndcs": listed, "duns": duns, "on_date": d})
            got += 1
            if got >= n:
                break
        self.log["L_short"] += n - got

    # ------------------------------------------------------------ K lookups, with the labeler DUNS checked twice
    def lookups(self):
        n = self.size("K_lookup")
        if not n:
            return
        kinds = ["labeler", "labeler_count", "factories"]
        got = 0
        drugs = list(self.drugs)
        self.rng.shuffle(drugs)
        for d in drugs:
            kind = kinds[got % 3]
            ps = sorted(self.T.drug_products[d])
            p = stable(self.seed, "K", d).choice(ps)
            if kind == "labeler":
                lid = self.T.labeler_of.get(p)
                if not lid or not self.T.labeler_duns.get(lid):
                    continue
                key = [self.T.labeler_duns[lid]]
                if self.C.labeler_duns(p) != key:
                    self.log["K_disagree"] += 1
                    continue
                q = f"Which company is the labeler of product {p}? Give the labeler's DUNS number."
                self.add("K_lookup", q, "keys", {"keys": key}, d, "Labeler-LABELS->Product", {"ndc": p})
            elif kind == "labeler_count":
                c = len(self.T.labelers_of_drug(d))
                if c < 2 or c != self.C.labeler_count(d):
                    self.log["K_disagree"] += c >= 2
                    continue
                q = f"How many distinct labelers sell products of drug {d}?"
                self.add("K_lookup", q, "count", {"count": c}, d, "Labeler-LABELS->Product-IS->Drug", {"drug": d})
            else:
                f = self.T.factories(p)
                if not f or self.C.factories(p, TODAY) != f:
                    continue
                q = f"Which factories does the label in force today of product {p} name? Give their DUNS numbers."
                self.add("K_lookup", q, "keys", {"keys": sorted(self.T.site_duns[s] for s in f)}, d, "Product-MADE_AT-Site", {"ndc": p})
            got += 1
            if got >= n:
                break
        self.log["K_lookup_short"] += n - got

    # ------------------------------------------------------------ K store-wide counts, none the same as a v1 question
    def store_stats(self):
        n = self.size("K_store_stat")
        if not n:
            return
        T, C = self.T, self.C
        helene, rocky = self.events["helene-2024"], self.events["rocky-mount-2023"]
        r = stable(self.seed, "KS")
        by_lab = Counter(T.labeler_of[p] for p in T.products if T.labeler_of.get(p))
        lab = r.choice(sorted(l for l, c in by_lab.items() if 20 <= c <= 200))
        today_counts = T.site_product_counts(TODAY)
        big = r.choice(sorted(s for s, c in today_counts.items() if 30 <= c <= 300))
        stats = []
        nofac_h = len(T.products_no_factory(helene))
        stats.append((f"How many products in the store had a label in force on {helene} that named no factory?", "count",
                      {"count": nofac_h}, C.product_count_no_factory(helene) == nofac_h, {"on_date": helene}))
        named_r = len(T.products) - len(T.products_no_factory(rocky))
        stats.append((f"How many products in the store had a label in force on {rocky} that named at least one factory?", "count",
                      {"count": named_r}, len(T.products) - C.product_count_no_factory(rocky) == named_r, {"on_date": rocky}))
        hc = T.site_product_counts(helene)
        stats.append((f"How many distinct sites were named as a factory by at least one label in force on {helene}?", "count",
                      {"count": len(hc)}, len(C.site_product_counts(helene)) == len(hc), {"on_date": helene}))
        rc = T.site_product_counts(rocky)
        top = max(rc.values())
        top_sites = sorted(T.site_duns[s] for s, c in rc.items() if c == top)
        crc = C.site_product_counts(rocky)
        stats.append((f"Which plant was named as a factory by the most products' labels in force on {rocky}? Give its DUNS number.",
                      "keys", {"keys": top_sites},
                      sorted(T.site_duns[s] for s, c in crc.items() if c == max(crc.values())) == top_sites, {"on_date": rocky}))
        stats.append((f"How many products in the store does the labeler {T.labeler_name[lab]} (DUNS {T.labeler_duns[lab]}) have?",
                      "count", {"count": by_lab[lab]}, C.labeler_product_count(lab) == by_lab[lab], {"labeler": lab}))
        stats.append((f"How many products' labels in force today name the plant with DUNS {T.site_duns[big]} as a factory?",
                      "count", {"count": today_counts[big]}, len(C.exposure(big, TODAY)) == today_counts[big], {"duns": T.site_duns[big]}))
        order = list(range(len(stats)))
        if self.split == "v2dev":      # dev measures cost only: a count none of the v2 test questions asks
            nf_r = len(T.products_no_factory(rocky))
            stats = [(f"How many products in the store had a label in force on {rocky} that named no factory?", "count",
                      {"count": nf_r}, C.product_count_no_factory(rocky) == nf_r, {"on_date": rocky})]
            order = [0]
        got = 0
        for i in order:
            q, at, key, ok, params = stats[i]
            if not ok:
                self.log["K_stat_disagree"] += 1
                continue
            self.add("K_store_stat", q, at, key, "store", "whole store aggregate", params)
            got += 1
            if got >= n:
                break
        self.log["K_stat_short"] += n - got


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default="data/csv")
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--out", default="eval/sets_v2")
    ap.add_argument("--seed", default=SEED)
    a = ap.parse_args(argv)
    T = Truth(load_tables(a.csv))
    C = CypherKeysV2(a.store)
    exclude = v1_drugs(T)
    os.makedirs(a.out, exist_ok=True)
    report = {"csv_sha256": csv_dir_sha256(a.csv), "seed": a.seed, "plan": PLAN_V2,
              "v1_drugs_excluded": len(exclude), "splits": {}}
    try:
        for split in ("v2dev", "v2"):
            g = GenV2(T, C, split, a.seed, {}, exclude)
            g.backup(); g.nearest(); g.exposure(); g.dated(); g.abstain(); g.list_checks(); g.lookups(); g.store_stats()
            leaked = {q["id"] for q in g.qs if q["cluster"] in exclude}
            assert not leaked, f"v1 drug in a v2 question: {leaked}"
            with open(os.path.join(a.out, f"{split}.jsonl"), "w") as f:
                for q in g.qs:
                    f.write(json.dumps(q, sort_keys=True) + "\n")
            report["splits"][split] = {"n": len(g.qs), "by_pattern": Counter(q["pattern"] for q in g.qs),
                                       "log": dict(g.log), "clusters": len({q["cluster"] for q in g.qs}),
                                       "drugs_available": len(g.drugs)}
            print(split, len(g.qs), dict(Counter(q["pattern"] for q in g.qs)), dict(g.log))
            if split == "v2":
                ids = check_ids(g.qs, a.seed)
                report["check_ids"] = ids
    finally:
        C.close()
    json.dump(report, open(os.path.join(a.out, "generation_log.json"), "w"), indent=1, sort_keys=True, default=dict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
