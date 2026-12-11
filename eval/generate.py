"""Generate the question sets from the store's CSV rows, with keys computed twice.

    python -m eval.generate --csv data/csv --store store/rxtwin.rl --out eval/sets

Writes eval/sets/dev.jsonl and eval/sets/test.jsonl, plus eval/sets/generation_log.json.
Every key comes from eval/truth.py (Python over the CSVs) and is checked against eval/keys_cypher.py
(Cypher over the store). A candidate question whose two keys disagree is dropped and logged.

Dev and test never share a drug: a drug goes to dev when sha256(drug id) mod 5 == 0, else to test.
Patterns, sizes and where we expect the graph to win, tie or lose are fixed here, in code, before any
scored run (see eval/PREREGISTRATION.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
from collections import Counter

from .data import csv_dir_sha256, load_tables
from .keys_cypher import CypherKeys
from .truth import TODAY, Truth, norm_ndc

# pattern: (test size, dev size, expectation for typed tools vs sandbox)
PLAN = {
    "B_backup_verdict": (28, 6, "graph should win or tie: two labels, dated links, registrant hop"),
    "N_nearest_independent": (12, 3, "graph should win: anti-join over sites and registrants, one substitute step"),
    "P_plant_exposure": (8, 2, "tie: one hop from a site back to products"),
    "H_dated_label": (8, 2, "graph should win or tie: picking the label version in force"),
    "U_abstain": (6, 2, "tie: the label names no factory, the right answer is to say so"),
    "X_letter": (4, 0, "tie: outside truth from dated letters; checks the data, not the arms"),
    "K_lookup": (16, 3, "tie: one-hop lookups"),
    "K_store_stat": (8, 2, "sandbox should win: whole-store statistics the typed tools do not offer"),
}

FIELD = {
    "verdict": "Put the verdict in the verdict field.",
    "keys": "Put the identifiers in keys.",
    "one_of": "Put the NDC of the product you pick in keys (one NDC). If there is none, leave keys empty and say why in unknown_reason.",
    "count": "Put the number in count.",
    "abstain": "Put the DUNS numbers in keys.",
}


def is_dev_drug(drug: str) -> bool:
    return int(hashlib.sha256(drug.encode()).hexdigest(), 16) % 5 == 0


def stable(seed, *xs):
    return random.Random(f"{seed}|" + "|".join(map(str, xs)))


class Gen:
    def __init__(self, T: Truth, C: CypherKeys, split: str, seed: str, letters: dict):
        self.T, self.C, self.split, self.seed, self.letters = T, C, split, seed, letters
        self.rng = random.Random(f"{seed}|{split}")
        self.log = Counter()
        self.qs = []
        want_dev = split == "dev"
        self.drugs = sorted(d for d in T.drug_products if is_dev_drug(d) == want_dev)
        self.products = sorted(p for p in T.products if T.drug_of.get(p) in set(self.drugs))
        # event dates and the dates we ask about
        self.events = dict(T.event_date)
        self.dates = [TODAY] + sorted(set(self.events.values()))

    def add(self, pattern, question, atype, key, cluster, hop_signature, params):
        n = len([q for q in self.qs if q["pattern"] == pattern]) + 1
        prefix = {"K_lookup": "KL", "K_store_stat": "KS"}.get(pattern, pattern.split("_")[0])
        self.qs.append({"id": f"{self.split}-{prefix}{n:02d}", "set": self.split, "pattern": pattern,
                        "question": question + " " + FIELD[atype], "answer_type": atype, "key": key,
                        "cluster": cluster, "hop_signature": hop_signature, "params": params,
                        "expect": PLAN[pattern][2]})

    def size(self, pattern):
        return PLAN[pattern][0] if self.split == "test" else PLAN[pattern][1]

    def labeler(self, p):
        return self.T.labeler_name.get(self.T.labeler_of.get(p), "")

    # -------------------------------------------------------------- B: backup verdicts
    def backup(self):
        n = self.size("B_backup_verdict")
        per = {v: n // 4 + (1 if i < n % 4 else 0) for i, v in enumerate(["SAME_PLANT", "SAME_REGISTRANT", "NO_SHARED_SOURCE", "UNKNOWN"])}
        pools = {v: [] for v in per}
        for d in self.drugs:
            ps = sorted(self.T.drug_products[d])
            labs = {}
            for p in ps:
                labs.setdefault(self.T.labeler_of.get(p), []).append(p)
            if len(labs) < 2:
                continue
            ls = sorted(labs)
            r = stable(self.seed, "B", d)
            for _ in range(6):
                la, lb = r.sample(ls, 2)
                a, b = r.choice(labs[la]), r.choice(labs[lb])
                date = r.choice(self.dates)
                pools[self.T.verdict(a, b, date)].append((d, a, b, date))
        # SAME_REGISTRANT is rare in random pairs (10 of 1,500 on store v1.1), so search it exhaustively:
        # every cross-labeler product pair of each drug, on every question date, capped per drug.
        # This depends only on the data, never on model answers.
        if len({x[0] for x in pools["SAME_REGISTRANT"]}) < per["SAME_REGISTRANT"] * 2:
            for d in self.drugs:
                ps = sorted(self.T.drug_products[d])
                pairs = [(a, b) for a in ps for b in ps
                         if a != b and self.T.labeler_of.get(a) != self.T.labeler_of.get(b)][:5000]
                for a, b in pairs:
                    for date in self.dates:
                        if self.T.verdict(a, b, date) == "SAME_REGISTRANT":
                            pools["SAME_REGISTRANT"].append((d, a, b, date))
        used = set()
        for v, k in per.items():
            cands = sorted(set(pools[v]))
            self.rng.shuffle(cands)
            got = 0
            for d, a, b, date in cands:
                if got >= k:
                    break
                if d in used:
                    continue
                cv = self.C.verdict(a, b, date)
                if cv != v:
                    self.log["B_disagree"] += 1
                    continue
                used.add(d)
                when = "today" if date == TODAY else f"on {date}"
                q = (f"A buyer relies on product {a} ({self.labeler(a)}). Would product {b} ({self.labeler(b)}) be an "
                     f"independent backup {when}? Give the backup verdict for current product {a} and candidate {b} {when}.")
                self.add("B_backup_verdict", q, "verdict", {"verdict": v}, d,
                         "Product-MADE_AT-Site-REGISTERED_BY-Registrant x2, dated", {"current": a, "candidate": b, "on_date": date})
                got += 1
            self.log[f"B_{v}_short"] += k - got

    # -------------------------------------------------------------- N: nearest independent source
    def nearest(self):
        n = self.size("N_nearest_independent")
        want = {"FOUND0": n // 2, "FOUND1": n // 4, "NONE": n - n // 2 - n // 4}
        got = Counter()
        cands = [p for p in self.products if self.T.factories(p)]
        self.rng.shuffle(cands)
        used = set()
        ev_ids = sorted(self.events)
        for p in cands:
            d = self.T.drug_of[p]
            if d in used:
                continue
            r = stable(self.seed, "N", p)
            ev = r.choice([None, None] + ev_ids)
            date = self.events[ev] if ev else TODAY
            if not self.T.factories(p, date):
                continue
            st, hop, acc = self.T.nearest(p, date, ev)
            kind = "NONE" if st == "NONE_FOUND" else f"FOUND{hop}" if st == "FOUND" else None
            if kind is None or got[kind] >= want[kind]:
                continue
            if self.C.nearest(p, date, ev) != (st, hop, acc):
                self.log["N_disagree"] += 1
                continue
            used.add(d)
            got[kind] += 1
            if ev:
                q = (f"Event {ev} ({self.T.t['event'].set_index('id').loc[ev, 'name']}) hit on {date}. A buyer relies on product {p} "
                     f"({self.labeler(p)}). On {date}, name the nearest independent source for {p}, avoiding the sites that event hit.")
            else:
                q = f"A buyer relies on product {p} ({self.labeler(p)}). Today, name the nearest independent source for {p}."
            self.add("N_nearest_independent", q, "one_of", {"status": st, "hop": hop, "acceptable": sorted(acc),
                      "independent_any": sorted(self.T.independent_any(p, date, ev))}, d,
                     "Product-MADE_AT-Site-REGISTERED_BY-Registrant, anti-join, Drug-SUBSTITUTE{0,1}-Drug",
                     {"ndc": p, "on_date": date, "avoid_event": ev})
            if sum(got.values()) >= n:
                break
        for k in want:
            self.log[f"N_{k}_short"] += want[k] - got[k]

    # -------------------------------------------------------------- P: plant exposure
    def exposure(self):
        n = self.size("P_plant_exposure")
        sites = sorted(self.T.site_made)
        self.rng.shuffle(sites)
        got = 0
        for s in sites:
            ps = self.T.exposure(s)
            if not 2 <= len(ps) <= 12:
                continue
            if {self.T.drug_of.get(p) for p in ps} - set(self.drugs):
                continue      # keep every product of the question inside this split's drugs
            if len({self.T.labeler_of.get(p) for p in ps}) < 2:
                continue
            if self.C.exposure(s, TODAY) != ps:
                self.log["P_disagree"] += 1
                continue
            duns = self.T.site_duns[s]
            q = (f"List the NDC of every product whose label in force today names the plant with DUNS {duns} as a factory.")
            self.add("P_plant_exposure", q, "keys", {"keys": sorted(ps)}, "site:" + s, "Site<-MADE_AT-Product, dated", {"duns": duns})
            got += 1
            if got >= n:
                break
        self.log["P_short"] += n - got

    # -------------------------------------------------------------- H: dated labels
    def dated(self):
        n = self.size("H_dated_label")
        got = 0
        cands = []
        for p in self.products:
            spans = self.T.label_spans(p)
            if len({sp[4] for sp in spans}) >= 2:      # the named factories changed between versions
                cands.append(p)
        self.rng.shuffle(cands)
        used = set()
        for p in cands:
            if self.T.drug_of[p] in used:
                continue
            spans = [sp for sp in self.T.label_spans(p) if sp[1] != "9999-12-31"]
            if not spans:
                continue
            f, t, setid, v, _ = stable(self.seed, "H", p).choice(spans)
            # a day inside the old span
            date = f
            key = self.T.factories(p, date)
            if key == self.T.factories(p, TODAY) or not key:
                continue
            if self.C.factories(p, date) != key:
                self.log["H_disagree"] += 1
                continue
            used.add(self.T.drug_of[p])
            q = f"On {date}, which factories did the label of product {p} ({self.labeler(p)}) in force on that date name? Give their DUNS numbers."
            self.add("H_dated_label", q, "keys", {"keys": sorted(self.T.site_duns[s] for s in key)}, self.T.drug_of[p],
                     "Product-MADE_AT{from,to}-Site", {"ndc": p, "on_date": date})
            got += 1
            if got >= n:
                break
        self.log["H_short"] += n - got

    # -------------------------------------------------------------- U: abstention
    def abstain(self):
        n = self.size("U_abstain")
        cands = [p for p in self.products if not self.T.factories(p)
                 and any(self.T.factories(q) for q in self.T.drug_products[self.T.drug_of[p]])]   # the trap: others name one
        self.rng.shuffle(cands)
        used, got = set(), 0
        for p in cands:
            d = self.T.drug_of[p]
            if d in used:
                continue
            if self.C.factories(p, TODAY):
                self.log["U_disagree"] += 1
                continue
            used.add(d)
            q = f"Which factories does the label in force today of product {p} ({self.labeler(p)}) name? Give their DUNS numbers."
            self.add("U_abstain", q, "abstain", {"keys": []}, d, "Product-MADE_AT-Site (none)", {"ndc": p})
            got += 1
            if got >= n:
                break
        self.log["U_short"] += n - got

    # -------------------------------------------------------------- X: outside truth from dated letters
    def letters_items(self):
        if self.split != "test":
            return
        for item in self.letters.get("items", []):
            ndcs = [self.T.by_norm_ndc.get(norm_ndc(x)) for x in item["ndcs"]]
            present = [p for p in ndcs if p]
            site = self.T.site_by_duns.get(str(item["duns"]).zfill(9))
            if not present or not site:
                self.log["X_skipped_missing"] += 1
                continue
            date = item["date"]
            named = sorted(p for p in present if site in self.T.factories(p, date))
            cnamed = sorted(p for p in present if site in self.C.factories(p, date))
            if named != cnamed:
                self.log["X_disagree"] += 1
                continue
            q = (f"{item['intro']} Of these products, {', '.join(present)}, which had a label in force on {date} that named "
                 f"the plant with DUNS {item['duns']} as a factory? List their NDCs.")
            self.add("X_letter", q, "keys", {"keys": named, "outside_truth": sorted(present), "source": item["source"]},
                     "letter:" + item["id"], "Product-MADE_AT-Site, dated", {"date": date, "duns": item["duns"]})

    # -------------------------------------------------------------- K: controls
    def lookups(self):
        n = self.size("K_lookup")
        kinds = ["labeler", "labeler_count", "factories"]
        got = 0
        drugs = list(self.drugs)
        self.rng.shuffle(drugs)
        for i, d in enumerate(drugs):
            kind = kinds[got % 3]
            ps = sorted(self.T.drug_products[d])
            p = stable(self.seed, "K", d).choice(ps)
            if kind == "labeler":
                lid = self.T.labeler_of.get(p)
                if not lid:
                    continue
                q = f"Which company is the labeler of product {p}? Give the labeler's DUNS number."
                self.add("K_lookup", q, "keys", {"keys": [self.T.labeler_duns[lid]]}, d, "Labeler-LABELS->Product", {"ndc": p})
            elif kind == "labeler_count":
                c = len(self.T.labelers_of_drug(d))
                if c != self.C.labeler_count(d):
                    self.log["K_disagree"] += 1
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

    def store_stats(self):
        n = self.size("K_store_stat")
        T, C = self.T, self.C
        counts = T.site_product_counts(TODAY)
        top = max(counts.values())
        top_sites = sorted(T.site_duns[s] for s, c in counts.items() if c == top)
        nofac = len(T.products_no_factory(TODAY))
        stats = [
            ("How many products in the store have a label in force today that names no factory?", "count", {"count": nofac},
             C.product_count_no_factory(TODAY) == nofac),
            ("How many products in the store have a label in force today that names at least one factory?", "count",
             {"count": len(T.products) - nofac}, True),
            ("How many distinct sites are named as a factory by at least one label in force today?", "count", {"count": len(counts)},
             len(C.site_product_counts(TODAY)) == len(counts)),
            ("Which plant is named as a factory by the most products' labels in force today? Give its DUNS number.", "keys",
             {"keys": top_sites}, sorted(T.site_duns[s] for s, c in C.site_product_counts(TODAY).items() if c == top) == top_sites),
            ("How many labelers are in the store?", "count", {"count": len(T.labeler_name)}, True),
            ("How many drugs in the store are flagged as in shortage (short is true)?", "count",
             {"count": int(T.t["drug"]["short"].sum())}, True),
            ("How many distinct registrants have at least one site that a label in force today names as a factory?", "count",
             {"count": len(T.regs(set(counts)))}, True),
            ("How many products in the store have a label in force today that names two or more factories?", "count",
             {"count": sum(1 for p in T.products if len(T.factories(p)) >= 2)}, True),
            ("How many products in the store are made at a factory whose registrant is also the registrant of another factory named by the same label today?", "count",
             {"count": sum(1 for p in T.products if len(T.factories(p)) > len(T.regs(T.factories(p))) and len(T.regs(T.factories(p))) > 0)}, True),
        ]
        order = list(range(len(stats)))
        if self.split == "dev":
            order = order[-n:]
        got = 0
        for i in order:
            q, at, key, ok = stats[i]
            if not ok:
                self.log["K_stat_disagree"] += 1
                continue
            self.add("K_store_stat", q, at, key, "store", "whole store aggregate", {})
            got += 1
            if got >= n:
                break


def check_ids(qs, seed, n=10):
    """The judge's 10-question check: in a seeded order, the first question of each pattern, then the next
    ones in that order until there are n. Chosen from the data and the seed only, before any run."""
    import hashlib
    order = sorted(qs, key=lambda q: hashlib.sha256(f"{seed}|check|{q['id']}".encode()).hexdigest())
    picked, seen = [], set()
    for q in order:
        if q["pattern"] not in seen:
            picked.append(q["id"])
            seen.add(q["pattern"])
    for q in order:
        if len(picked) >= n:
            break
        if q["id"] not in picked:
            picked.append(q["id"])
    return picked[:n]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/csv")
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--letters", default="eval/letters.json")
    ap.add_argument("--out", default="eval/sets")
    ap.add_argument("--seed", default="rxtwin-2026-12-10")
    a = ap.parse_args(argv)
    T = Truth(load_tables(a.csv))
    C = CypherKeys(a.store)
    letters = json.load(open(a.letters)) if os.path.exists(a.letters) else {}
    os.makedirs(a.out, exist_ok=True)
    report = {"csv_sha256": csv_dir_sha256(a.csv), "seed": a.seed, "plan": PLAN, "splits": {}}
    for split in ("dev", "test"):
        g = Gen(T, C, split, a.seed, letters)
        g.backup(); g.nearest(); g.exposure(); g.dated(); g.abstain(); g.letters_items(); g.lookups(); g.store_stats()
        with open(os.path.join(a.out, f"{split}.jsonl"), "w") as f:
            for q in g.qs:
                f.write(json.dumps(q, sort_keys=True) + "\n")
        report["splits"][split] = {"n": len(g.qs), "by_pattern": Counter(q["pattern"] for q in g.qs),
                                   "log": dict(g.log), "clusters": len({q["cluster"] for q in g.qs})}
        print(split, len(g.qs), dict(Counter(q["pattern"] for q in g.qs)), dict(g.log))
        if split == "test":
            ids = check_ids(g.qs, a.seed)
            json.dump(ids, open(os.path.join(a.out, "check_ids.json"), "w"), indent=1)
            report["check_ids"] = ids
    json.dump(report, open(os.path.join(a.out, "generation_log.json"), "w"), indent=1, sort_keys=True, default=dict)


if __name__ == "__main__":
    main()
