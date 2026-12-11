"""Store-wide counts in plain Python over data/csv. No Relate, no templates.

The second implementation for the v2 tool `store_summary` (team/briefs/v2.md): relate's Cypher template and this
module are written apart, and a test checks that they agree. The rules follow docs/schema.md:

- A label version is in force on day D when from <= D < to.
- A product has a label on record on D when one of its label_from/label_to spans covers D.
- A product names a plant on D when it has a MADE_AT edge in force on D.
- A product names no plant on D when it has a label on record on D and no MADE_AT edge in force on D.
- LABELS and IS are not dated: LABELS is the labeler of the label in force today.

Each count, by name (D is on_date):
  products                          every Product
  products_with_label_on_record     products with a label on record on D
  products_without_label_on_record  products with no label on record on D
  products_naming_a_plant           products with a MADE_AT edge in force on D
  products_naming_no_plant          products with a label on record on D and no MADE_AT edge in force on D
  plants_named                      distinct Sites with a MADE_AT edge in force on D
  labelers                          Labelers that label at least one product
  drugs                             Drugs with at least one product
  top_plants                        Sites by distinct products with a MADE_AT edge in force on D
  top_labelers                      Labelers by products they label
  top_drugs                         Drugs by products

Ties in the top lists are broken by id, ascending. Run: python -m ingest.csv_counts [--on-date D] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

CSV = Path(__file__).resolve().parents[1] / "data" / "csv"
TODAY = "2026-12-10"  # the store's "today", as in eval/truth.py


def _rows(name: str):
    with open(CSV / f"{name}.csv", newline="") as f:
        r = csv.reader(f)
        # "id:ID(Product)" -> "id", "from:date" -> "from", ":START_ID(Product)" -> ":START_ID"
        head = [h.split("(")[0] if h.startswith(":") else h.split(":")[0] for h in next(r)]
        for row in r:
            yield dict(zip(head, row))


def _arr(cell: str) -> list[str]:
    return cell.split(";") if cell else []


@lru_cache(maxsize=1)
def _tables():
    products = {}
    for r in _rows("product"):
        products[r["id"]] = list(zip(_arr(r["label_from"]), _arr(r["label_to"])))
    made = [(r[":START_ID"], r[":END_ID"], r["from"], r["to"]) for r in _rows("made_at")]
    labels = [(r[":START_ID"], r[":END_ID"]) for r in _rows("labels")]
    is_ = [(r[":START_ID"], r[":END_ID"]) for r in _rows("is")]
    sites = {r["id"]: (r["duns"], r["name"]) for r in _rows("site")}
    labelers = {r["id"]: (r["duns"], r["name"]) for r in _rows("labeler")}
    return products, made, labels, is_, sites, labelers


def _top(counter: Counter, limit: int):
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def summary(on_date: str = TODAY, limit: int = 10) -> dict:
    products, made, labels, is_, sites, labelers = _tables()
    d = on_date
    on_record = {p for p, spans in products.items() if any(f <= d < t for f, t in spans)}
    plants_by_product = defaultdict(set)
    for p, s, f, t in made:
        if f <= d < t:
            plants_by_product[p].add(s)
    naming = set(plants_by_product)
    by_plant = Counter()
    for p, ss in plants_by_product.items():
        for s in ss:
            by_plant[s] += 1
    by_labeler = Counter(l for l, _ in set(labels))
    by_drug = Counter(dr for _, dr in set(is_))
    return {
        "on_date": d,
        "products": len(products),
        "products_with_label_on_record": len(on_record),
        "products_without_label_on_record": len(products) - len(on_record),
        "products_naming_a_plant": len(naming),
        "products_naming_no_plant": len(on_record - naming),
        "plants_named": len(by_plant),
        "labelers": len(by_labeler),
        "drugs": len(by_drug),
        "top_plants": [{"duns": sites[s][0], "name": sites[s][1], "products": n} for s, n in _top(by_plant, limit)],
        "top_labelers": [{"labeler": labelers[l][1], "duns": labelers[l][0] or None, "products": n}
                         for l, n in _top(by_labeler, limit)],
        "top_drugs": [{"drug": dr, "products": n} for dr, n in _top(by_drug, limit)],
    }


@lru_cache(maxsize=1)
def _drugs():
    return {r["id"]: (r["short"] == "true", r["shortage_snapshot"]) for r in _rows("drug")}


def scale(on_date: str = TODAY, limit: int = 10) -> dict:
    """Shared plants across the whole store on one date: the second implementation of the site template
    `shared_plant_scale` (rxtwin/templates_site.json). Definitions:

      products_naming_a_plant    products with a MADE_AT edge in force on D
      products_sharing_a_plant   of those, products that name, on D, a plant that a product of a different labeler
                                 (a labeler that does not label this product) also names on D
      plants_named               Sites with a MADE_AT edge in force on D
      plants_two_or_more_labelers  of those, Sites whose products on D have 2 or more distinct labelers
      top_plants                 Sites by distinct labelers of their products on D, then by products, then DUNS
      drugs_two_or_more_labelers Drugs whose products have 2 or more distinct labelers (LABELS is not dated)
      drugs_shared_plant         Drugs with a plant that 2 or more of the drug's labelers name on D
      shortage_drugs             Drugs flagged on FDA's shortage list (Drug.short, openFDA drug shortages snapshot)
      shortage_drugs_naming_a_plant  of those, drugs with a product that names a plant on D
      shortage_drugs_shared_plant    of those, drugs with a plant that 2 or more of the drug's labelers name on D
      shortage_drugs_one_plant       of those, drugs whose products name exactly one distinct plant on D
                                     (the rule of plants_you_cant_lose)
    """
    products, made, labels, is_, sites, labelers = _tables()
    drugs = _drugs()
    d = on_date
    labs = defaultdict(set)
    for l, p in labels:
        labs[p].add(l)
    drug_of = defaultdict(set)
    for p, dr in is_:
        drug_of[p].add(dr)
    at = defaultdict(set)          # site -> products naming it on D
    plants_of = defaultdict(set)   # product -> sites on D
    for p, s, f, t in made:
        if f <= d < t:
            at[s].add(p)
            plants_of[p].add(s)
    site_labs = {s: set().union(*(labs[p] for p in ps)) for s, ps in at.items()}
    sharing = {p for p, ss in plants_of.items() if any(site_labs[s] - labs[p] for s in ss)}
    top = sorted(at, key=lambda s: (-len(site_labs[s]), -len(at[s]), sites[s][0]))[:limit]
    short = sorted(dr for dr, (is_short, _) in drugs.items() if is_short)
    dsites = defaultdict(lambda: defaultdict(set))  # drug -> site -> labelers on D
    for p, ss in plants_of.items():
        for dr in drug_of[p]:
            for s in ss:
                dsites[dr][s] |= labs[p]
    drug_labs = defaultdict(set)
    for p in products:
        for dr in drug_of[p]:
            drug_labs[dr] |= labs[p]
    snap = sorted({snapdate for _, snapdate in drugs.values() if snapdate})
    return {
        "on_date": d,
        "products_naming_a_plant": len(plants_of),
        "products_sharing_a_plant": len(sharing),
        "plants_named": len(at),
        "plants_two_or_more_labelers": sum(1 for s in at if len(site_labs[s]) >= 2),
        "top_plants": [{"duns": sites[s][0], "name": sites[s][1], "labelers": len(site_labs[s]), "products": len(at[s])}
                       for s in top],
        "drugs_two_or_more_labelers": sum(1 for ls in drug_labs.values() if len(ls) >= 2),
        "drugs_shared_plant": sum(1 for dr in dsites if any(len(ls) >= 2 for ls in dsites[dr].values())),
        "shortage_drugs": len(short),
        "shortage_drugs_naming_a_plant": sum(1 for dr in short if dsites[dr]),
        "shortage_drugs_shared_plant": sum(1 for dr in short if any(len(ls) >= 2 for ls in dsites[dr].values())),
        "shortage_drugs_one_plant": sum(1 for dr in short if len(dsites[dr]) == 1),
        "shortage_snapshot": snap[-1] if snap else None,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on-date", default=TODAY)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--scale", action="store_true", help="shared plants across the store (shared_plant_scale)")
    a = ap.parse_args(argv)
    print(json.dumps((scale if a.scale else summary)(a.on_date, a.limit), indent=1))


if __name__ == "__main__":
    main()
