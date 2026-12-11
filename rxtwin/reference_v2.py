"""A second implementation of the v2 tools' counts and statuses, in plain Python over data/csv.

Like rxtwin/reference.py it shares no query with the templates. tests/test_tools_v2.py compares every store_summary
measure, drug_labelers' counts and check_list's statuses with the Cypher answers on the real store.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .reference import Reference, _read


class ReferenceV2(Reference):
    def __init__(self, csv_dir: str | Path):
        super().__init__(csv_dir)
        d = Path(csv_dir)
        self.drug = {r["id"]: r for r in _read(d / "drug.csv")}
        self.counts = {name: len(_read(d / f"{name.lower()}.csv")) for name in
                       ("Product", "Drug", "Labeler", "Site", "Registrant", "Event")}
        self.reg_ids = {r["id"] for r in _read(d / "registrant.csv")}
        # A product can carry more than one LABELS edge (25021-826 has two labelers), so keep them all here.
        self.labelers_of = defaultdict(set)
        for r in _read(d / "labels.csv"):
            self.labelers_of[r["end"]].add(r["start"])

    def label_in_force(self, ndc: str, on: str) -> bool:
        p = self.product[ndc]
        froms = (p.get("label_from") or "").split(";") if p.get("label_from") else []
        tos = (p.get("label_to") or "").split(";") if p.get("label_to") else []
        return any(f <= on < t for f, t in zip(froms, tos))

    def plants(self, ndc: str, on: str) -> set[str]:
        return {self.site[e["end"]]["duns"] for e in self.made_at.get(ndc, []) if e["from"] <= on < e["to"]}

    def site_ids(self, ndc: str, on: str) -> set[str]:
        return {e["end"] for e in self.made_at.get(ndc, []) if e["from"] <= on < e["to"]}

    # store_summary
    def summary(self, measure: str, on: str, limit: int) -> list[tuple]:
        prods = list(self.product)
        if measure == "totals":
            return sorted(self.counts.items())
        if measure == "products_in_force":
            return [(None, sum(self.label_in_force(p, on) for p in prods))]
        if measure == "products_naming_a_plant":
            return [(None, sum(bool(self.site_ids(p, on)) for p in prods))]
        if measure == "products_naming_no_plant":
            return [(None, sum(self.label_in_force(p, on) and not self.site_ids(p, on) for p in prods))]
        c: Counter = Counter()
        if measure == "top_plants":
            for p in prods:
                for s in self.site_ids(p, on):
                    c[self.site[s]["duns"]] += 1
        elif measure == "top_labelers":
            for p in prods:
                if self.label_in_force(p, on):
                    for lab in self.labelers_of.get(p, ()):
                        c[lab] += 1
        elif measure == "top_drugs":
            for p in prods:
                if self.label_in_force(p, on) and p in self.drug_of:
                    c[self.drug_of[p]] += 1
        elif measure == "plants_by_country":
            sites = {s for p in prods for s in self.site_ids(p, on)}
            for s in sites:
                c[self.site[s].get("country") or ""] += 1
        else:
            raise ValueError(measure)
        return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]

    # drug_labelers
    def drug_labelers(self, drug_id: str, on: str) -> dict[str, int]:
        by: Counter = Counter()
        for p in self.products_of_drug.get(drug_id, ()):
            if self.label_in_force(p, on):
                for lab in self.labelers_of.get(p, ()):
                    by[lab] += 1
        return dict(by)

    # check_list, one product
    def check_one(self, ndc: str, on: str, target_duns: set[str]) -> tuple[str, str | None]:
        if ndc not in self.product:
            return "NOT_FOUND", ("NOT_FOUND" if target_duns is not None else None)
        sites = self.site_ids(ndc, on)
        if sites:
            status = "NAMED"
        elif not self.label_in_force(ndc, on):
            status = "NO_LABEL_IN_FORCE"
        else:
            status = "NO_PLANT_NAMED"
        if target_duns is None:
            return status, None
        if not target_duns:
            return status, "NOT_FOUND"
        if not sites:
            return status, "UNKNOWN"
        duns = {self.site[s]["duns"] for s in sites}
        if duns & target_duns:
            return status, "SAME_PLANT"
        target_regs = {self.registrant_of[s] for s in self.site if self.site[s]["duns"] in target_duns and s in self.registrant_of}
        if {self.registrant_of[s] for s in sites if s in self.registrant_of} & target_regs:
            return status, "SAME_REGISTRANT"
        return status, "NO_SHARED_SOURCE"
