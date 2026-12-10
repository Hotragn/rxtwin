"""A second, independent implementation of every verdict, in plain Python over the CSV files.

It shares no code and no query with templates.json. Tests compare its answers with the Cypher
tools on every product pair we can afford, so a bug in one shows up as a disagreement.
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

FOREVER = "9999-12-31"


def _read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        names = []
        for h in header:
            m = re.match(r"^(\w*):(ID|START_ID|END_ID)\(", h)
            if m:
                names.append({"ID": m.group(1) or "id", "START_ID": "start", "END_ID": "end"}[m.group(2)])
            else:
                names.append(h.split(":")[0])
        types = [h.split(":")[1] if ":" in h and "(" not in h else "string" for h in header]
        rows = []
        for raw in reader:
            row = {}
            for name, typ, cell in zip(names, types, raw):
                if cell == "":
                    row[name] = None
                elif typ == "string[]":
                    row[name] = cell.split(";")
                elif typ == "int":
                    row[name] = int(cell)
                elif typ == "boolean":
                    row[name] = cell.lower() == "true"
                else:
                    row[name] = cell
            rows.append(row)
        return rows


class Reference:
    def __init__(self, csv_dir: str | Path):
        d = Path(csv_dir)
        self.product = {r["id"]: r for r in _read(d / "product.csv")}
        self.site = {r["id"]: r for r in _read(d / "site.csv")}
        self.labeler = {r["id"]: r for r in _read(d / "labeler.csv")}
        self.event = {r["id"]: r for r in _read(d / "event.csv")}
        self.labeler_of = {r["end"]: r["start"] for r in _read(d / "labels.csv")}
        self.drug_of = {r["start"]: r["end"] for r in _read(d / "is.csv")}
        self.made_at = defaultdict(list)
        for r in _read(d / "made_at.csv"):
            self.made_at[r["start"]].append(r)
        self.registrant_of = {r["start"]: r["end"] for r in _read(d / "registered_by.csv")}
        self.subs = defaultdict(set)
        for r in _read(d / "substitute.csv"):
            self.subs[r["start"]].add(r["end"])
            self.subs[r["end"]].add(r["start"])
        self.hits = defaultdict(set)
        for r in _read(d / "hit.csv"):
            self.hits[r["start"]].add(r["end"])
        self.products_of_drug = defaultdict(set)
        for p, dr in self.drug_of.items():
            self.products_of_drug[dr].add(p)

    def factories(self, ndc: str, on: str) -> set[str]:
        return {e["end"] for e in self.made_at.get(ndc, []) if e["from"] <= on < (e["to"] or FOREVER)}

    def _regs(self, sites) -> set[str]:
        return {self.registrant_of[s] for s in sites if s in self.registrant_of}

    def who_makes_status(self, ndc: str, on: str) -> str:
        if ndc not in self.product:
            return "NOT_FOUND"
        return "NAMED" if self.factories(ndc, on) else "LABEL_NAMES_NO_FACTORY"

    def _compare(self, a_sites: set[str], b_sites: set[str]) -> str:
        if not a_sites or not b_sites:
            return "UNKNOWN"
        if a_sites & b_sites:
            return "SAME_PLANT"
        if self._regs(a_sites) & self._regs(b_sites):
            return "SAME_REGISTRANT"
        return "NO_SHARED_SOURCE"

    def check_backup(self, a: str, b: str, on: str) -> str:
        if a not in self.product or b not in self.product:
            return "NOT_FOUND"
        return self._compare(self.factories(a, on), self.factories(b, on))

    def check_against_event(self, ndc: str, event: str, on: str | None = None) -> str:
        if ndc not in self.product or event not in self.event:
            return "NOT_FOUND"
        on = on or self.event[event]["date"]
        mine = self.factories(ndc, on)
        if not mine:
            return "UNKNOWN"
        hit = self.hits.get(event, set())
        if mine & hit:
            return "SAME_PLANT"
        if self._regs(mine) & self._regs(hit):
            return "SAME_REGISTRANT"
        return "NO_SHARED_SOURCE"

    def plant_exposure(self, duns: str, on: str) -> set[str]:
        sites = {s for s, r in self.site.items() if r["duns"] == duns}
        return {p for p in self.made_at if self.factories(p, on) & sites}

    def nearest(self, ndc: str, on: str | None, event: str | None) -> tuple[str, set[tuple[str, str, int]]]:
        """Return (verdict, {(candidate ndc, site id, hops)}).

        For each independent site, keep the candidates that name it at the smallest hop count:
        3 for the same drug, 4 for one substitute hop.
        """
        if ndc not in self.product or (event is not None and event not in self.event):
            return "NOT_FOUND", set()
        if on is None:
            on = self.event[event]["date"] if event else None
        own = self.factories(ndc, on)
        if not own:
            return "UNKNOWN", set()
        avoid = own | (self.hits.get(event, set()) if event else set())
        avoid_regs = self._regs(avoid)
        drug = self.drug_of.get(ndc)
        best: dict[str, int] = {}
        seen: list[tuple[str, str, int]] = []
        for hops, drugs in ((3, {drug}), (4, self.subs.get(drug, set()) - {drug})):
            for dr in drugs:
                for q in self.products_of_drug.get(dr, ()):
                    if q == ndc:
                        continue
                    sites = self.factories(q, on)
                    if sites and not (sites & avoid) and not (self._regs(sites) & avoid_regs):
                        for s in sites:
                            seen.append((q, s, hops))
                            best[s] = min(best.get(s, hops), hops)
        found = {(q, s, h) for q, s, h in seen if h == best[s]}
        return ("FOUND" if found else "NONE_FOUND"), found

    def plants_you_cant_lose(self, on: str) -> dict[str, str]:
        """Return {drug id: the one site} for drugs whose labels in force name exactly one factory."""
        out = {}
        for dr, prods in self.products_of_drug.items():
            sites = set()
            for p in prods:
                sites |= self.factories(p, on)
            if len(sites) == 1:
                out[dr] = next(iter(sites))
        return out

    def outage_impact(self, event: str, on: str | None = None) -> dict[str, str]:
        on = on or self.event[event]["date"]
        hit = self.hits.get(event, set())
        hit_products = {p for p in self.made_at if self.factories(p, on) & hit}
        return {p: self.nearest(p, on, event) for p in hit_products}
