"""Research's own count of the shared-plant numbers (team/briefs/scale.md), in plain Python over data/csv.

Written without reading kg's ingest/csv_counts.py or the shared_plant_scale template, so it is a separate check.
Definitions (docs/schema.md):
- a product names a plant on day D when it has a MADE_AT edge with from <= D < to;
- a product's labelers are the LABELS edges into it (not dated; one product has two);
- two products are under different labelers when their labeler sets differ in at least one name
  (variant "disjoint" asks for no labeler in common; both are printed).

    python -m research.scale [--on-date 2026-12-11] [--json]
"""
import argparse
import collections
import csv
import datetime
import json
import os

CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "csv")


def rows(name):
    with open(os.path.join(CSV, name), newline="") as f:
        return list(csv.reader(f))[1:]


def count(on_date, top=5):
    d = on_date
    labelers = collections.defaultdict(set)
    for l, p in rows("labels.csv"):
        labelers[p].add(l)
    drug_of = {p: dr for p, dr in rows("is.csv")}
    drug_rows = {r[0]: r for r in rows("drug.csv")}
    short = {k for k, r in drug_rows.items() if r[3] == "true"}
    snapshot = {r[5] for r in drug_rows.values()}
    site_name = {r[0]: (r[1], r[2]) for r in rows("site.csv")}
    lab_name = {r[0]: r[1] for r in rows("labeler.csv")}

    plants_of = collections.defaultdict(set)  # product -> sites in force on d
    for p, s, f, t, *_ in rows("made_at.csv"):
        if f <= d < t:
            plants_of[p].add(s)
    prods_at = collections.defaultdict(set)
    for p, ss in plants_of.items():
        for s in ss:
            prods_at[s].add(p)

    def labs(ps):
        return set().union(*(labelers[p] for p in ps)) if ps else set()

    # 1. products naming a plant; 2. of those, products that share a plant with a product under a different labeler
    named = set(plants_of)
    share_diff, share_disjoint = set(), set()
    for p in named:
        mine = labelers[p]
        for s in plants_of[p]:
            for q in prods_at[s]:
                if q == p:
                    continue
                if labelers[q] != mine:
                    share_diff.add(p)
                if not (labelers[q] & mine):
                    share_disjoint.add(p)
    # 3. plants named on d, and plants whose products have 2 or more labelers
    plants = set(prods_at)
    multi = {s for s in plants if len(labs(prods_at[s])) >= 2}
    top_plants = sorted(plants, key=lambda s: (-len(labs(prods_at[s])), -len(prods_at[s]), s))[:top]
    top_by_products = sorted(plants, key=lambda s: (-len(prods_at[s]), s))[:top]

    # 4. drugs: per drug, the plants its products name on d, and the labelers at each plant
    drug_prods = collections.defaultdict(set)
    for p, dr in drug_of.items():
        drug_prods[dr].add(p)

    def drug_view(dr):
        ps = [p for p in drug_prods[dr] if p in named]
        sites = set().union(*(plants_of[p] for p in ps)) if ps else set()
        # two labelers share a plant: some plant is named by products of this drug from 2 or more labelers
        shared = any(len(labs({p for p in ps if s in plants_of[p]})) >= 2 for s in sites)
        return {"labelers_all": len(labs(drug_prods[dr])), "labelers_naming": len(labs(ps)), "plants": len(sites),
                "shared_plant": shared, "one_plant": len(sites) == 1}

    dv = {dr: drug_view(dr) for dr in drug_prods}

    def drug_block(keys):
        ks = sorted(keys)
        return {"drugs": len(ks),
                "with_2plus_labelers": sum(dv[k]["labelers_all"] >= 2 for k in ks),
                "naming_a_plant": sum(dv[k]["plants"] >= 1 for k in ks),
                "two_labelers_share_a_plant": sum(dv[k]["shared_plant"] for k in ks),
                "one_plant": sum(dv[k]["one_plant"] for k in ks),
                "one_plant_2plus_labelers": sum(dv[k]["one_plant"] and dv[k]["labelers_naming"] >= 2 for k in ks)}

    return {
        "on_date": d,
        "shortage_snapshot": sorted(snapshot),
        "products": len(drug_of),
        "products_naming_a_plant": len(named),
        "share_plant_with_different_labeler": len(share_diff),
        "share_plant_with_disjoint_labeler": len(share_disjoint),
        "share_pct": round(100 * len(share_diff) / len(named), 1),
        "plants_named": len(plants),
        "plants_2plus_labelers": len(multi),
        "top_plants_by_labelers": [{"duns": site_name[s][0], "name": site_name[s][1], "labelers": len(labs(prods_at[s])),
                                    "products": len(prods_at[s])} for s in top_plants],
        "top_plants_by_products": [{"duns": site_name[s][0], "name": site_name[s][1], "labelers": len(labs(prods_at[s])),
                                    "products": len(prods_at[s])} for s in top_by_products],
        "all_drugs": drug_block(drug_prods),
        "short_drugs": drug_block(short & set(drug_prods)),
        "short_drugs_in_store": len(short),
        "labeler_names_top": [lab_name.get(l, l) for l in sorted(labs(prods_at[top_plants[0]]))][:3],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on-date", default=datetime.date.today().isoformat())
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    out = count(a.on_date)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
