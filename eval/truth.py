"""Answer keys in plain Python over the CSV tables. No Relate, no templates.json.

This is one of the two independent key implementations. The other is eval/keys_cypher.py, written
separately against the store. The generator keeps a question only when both agree.
The rules are the data notes in eval/prompts.py, word for word.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache

TODAY = "2026-12-10"
VERDICT_ORDER = ["UNKNOWN", "SAME_PLANT", "SAME_REGISTRANT", "NO_SHARED_SOURCE"]


def norm_ndc(s: str) -> str:
    s = str(s).strip().upper()
    parts = s.split("-")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return parts[0].zfill(5) + "-" + parts[1].zfill(4)
    return s


def norm_duns(s: str) -> str:
    d = "".join(ch for ch in str(s) if ch.isdigit())
    return d.zfill(9) if d else str(s).strip()


class Truth:
    def __init__(self, tables):
        self.t = tables
        prod = tables["product"]
        self.products = list(prod["id"])
        self.labeler_of = dict(zip(prod["id"], prod["labeler_id"]))
        self.drug_of = dict(zip(prod["id"], prod["drug_id"]))
        self.prod_name = dict(zip(prod["id"], prod["name"]))
        self.drug_products = defaultdict(set)
        for p, d in self.drug_of.items():
            if d:
                self.drug_products[d].add(p)
        lab = tables["labeler"]
        self.labeler_name = dict(zip(lab["id"], lab["name"]))
        self.labeler_duns = dict(zip(lab["id"], lab["duns"]))
        site = tables["site"]
        self.site_duns = dict(zip(site["id"], site["duns"]))
        self.site_name = dict(zip(site["id"], site["name"]))
        self.site_by_duns = {d: s for s, d in self.site_duns.items()}
        self.reg_of = {s: r for s, r in zip(site["id"], site["registrant_id"]) if r}
        self.made = defaultdict(list)          # product -> [(site, from, to, setid, version)]
        self.site_made = defaultdict(list)     # site -> [(product, from, to)]
        for r in tables["made_at"].itertuples(index=False):
            self.made[r.product_id].append((r.site_id, r.from_date, r.to_date, r.setid, r.version))
            self.site_made[r.site_id].append((r.product_id, r.from_date, r.to_date))
        self.subs = defaultdict(set)
        for r in tables["substitute"].itertuples(index=False):
            if r.drug_id_a != r.drug_id_b:
                self.subs[r.drug_id_a].add(r.drug_id_b)
                self.subs[r.drug_id_b].add(r.drug_id_a)
        self.event_sites = defaultdict(set)
        for r in tables["event_hit"].itertuples(index=False):
            self.event_sites[r.event_id].add(r.site_id)
        ev = tables["event"]
        self.event_date = dict(zip(ev["id"], ev["date"]))
        self.by_norm_ndc = {norm_ndc(p): p for p in self.products}

    # ------------------------------------------------------------ the rules

    def factories(self, p, d=TODAY) -> frozenset:
        return frozenset(s for s, f, t, _, _ in self.made.get(p, ()) if f <= d < t)

    def regs(self, sites) -> set:
        return {self.reg_of[s] for s in sites if s in self.reg_of}

    def verdict(self, a, b, d=TODAY) -> str:
        fa, fb = self.factories(a, d), self.factories(b, d)
        if not fa or not fb:
            return "UNKNOWN"
        if fa & fb:
            return "SAME_PLANT"
        if self.regs(fa) & self.regs(fb):
            return "SAME_REGISTRANT"
        return "NO_SHARED_SOURCE"

    def exposure(self, site, d=TODAY) -> set:
        return {p for p, f, t in self.site_made.get(site, ()) if f <= d < t}

    def independent(self, cand, avoid_sites, avoid_regs, d) -> bool:
        fc = self.factories(cand, d)
        if not fc:
            return False
        return not (fc & avoid_sites) and not (self.regs(fc) & avoid_regs)

    def nearest(self, p, d=TODAY, event=None):
        """Returns (status, hops, acceptable products).
        status UNKNOWN when p's own label names no factory; NONE_FOUND; or FOUND with
        hops 0 (same drug) or 1 (one SUBSTITUTE step) and the set of products at that distance."""
        own = self.factories(p, d)
        if not own:
            return "UNKNOWN", None, set()
        avoid = set(own) | (self.event_sites.get(event, set()) if event else set())
        avoid_regs = self.regs(avoid)
        drug = self.drug_of.get(p)
        same = {q for q in self.drug_products.get(drug, ()) if q != p and self.independent(q, avoid, avoid_regs, d)}
        if same:
            return "FOUND", 0, same
        sub = set()
        for d2 in self.subs.get(drug, ()):
            sub |= {q for q in self.drug_products.get(d2, ()) if q != p and self.independent(q, avoid, avoid_regs, d)}
        if sub:
            return "FOUND", 1, sub
        return "NONE_FOUND", None, set()

    def independent_any(self, p, d=TODAY, event=None) -> set:
        """Every product, same drug or one SUBSTITUTE step away, that is independent of p (any distance)."""
        own = self.factories(p, d)
        if not own:
            return set()
        avoid = set(own) | (self.event_sites.get(event, set()) if event else set())
        avoid_regs = self.regs(avoid)
        drug = self.drug_of.get(p)
        pool = set(self.drug_products.get(drug, ()))
        for d2 in self.subs.get(drug, ()):
            pool |= self.drug_products.get(d2, set())
        return {q for q in pool if q != p and self.independent(q, avoid, avoid_regs, d)}

    def label_spans(self, p):
        """[(from, to, setid, version, frozenset of factory sites)] for each version span of p's labels."""
        spans = defaultdict(set)
        for s, f, t, setid, v in self.made.get(p, ()):
            spans[(f, t, setid, v)].add(s)
        return sorted((f, t, sid, v, frozenset(ss)) for (f, t, sid, v), ss in spans.items())

    # ------------------------------------------------------------ simple facts for control items

    def labelers_of_drug(self, drug) -> set:
        return {self.labeler_of[p] for p in self.drug_products.get(drug, ()) if self.labeler_of.get(p)}

    def products_no_factory(self, d=TODAY) -> set:
        return {p for p in self.products if not self.factories(p, d)}

    def site_product_counts(self, d=TODAY):
        c = defaultdict(int)
        for p in self.products:
            for s in self.factories(p, d):
                c[s] += 1
        return c
