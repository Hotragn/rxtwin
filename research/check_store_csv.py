"""Check the store CSVs (data/csv) against what the live sources say about the two cases.

Usage, from the repo root: python3 -I research/check_store_csv.py
Reads only local files. Prints each check with its numbers; exits 0 always (it reports, it does not gate).
The expected facts come from docs/sources.md and research/recheck.py.
"""
import csv
import collections
import os

CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "csv")
EVENTS = {"S059140764": "2024-09-26", "S093132819": "2023-07-19"}
LETTER_RM = ["1141", "1775", "2344", "3294", "3299", "4092", "4910", "5555", "5820", "6625", "7295", "7391", "9104", "9157"]
ACDA = {"0942-0641": "Fenwal (made at Baxter Marion 059140764)", "14537-820": "Terumo BCT (own plant 233649834)",
        "43203-852": "Arteriocyte (made at Terumo BCT 233649834)", "23731-6051": "Citra Labs (own plant 962863838)",
        "53157-796": "Haemonetics (own plant 078598396)"}


def rows(name):
    with open(os.path.join(CSV, name)) as f:
        r = csv.reader(f)
        next(r)
        return list(r)


made = rows("made_at.csv")
is_ = dict((p, d) for p, d in rows("is.csv"))
products = {r[0] for r in rows("product.csv")}


def in_force(p, site, date):
    return [(f, t, sid[:8], v) for pp, s, f, t, sid, v, _ in made if pp == p and s == site and f <= date < t]


print("1. Fenwal 0942-0641 edges to Baxter Marion (S059140764):")
for pp, s, f, t, sid, v, ops in made:
    if pp == "0942-0641":
        print(f"   setid {sid[:8]} v{v} {f} to {t} ops {ops}")
print(f"   in force on 2024-09-26: {in_force('0942-0641', 'S059140764', '2024-09-26')}")
print("   expected from DailyMed: ab19b011 v6 (2022 to 2025-11) and 22805f0d v6 both in force on 2024-09-26")

print("\n2. Products whose label names the plant, and how many have an edge in force on the event date:")
for site, date in EVENTS.items():
    spans = collections.defaultdict(list)
    for p, s, f, t, *_ in made:
        if s == site:
            spans[p].append((f, t))
    ok = sum(1 for sp in spans.values() if any(f <= date < t for f, t in sp))
    print(f"   {site} on {date}: {len(spans)} products with any edge, {ok} with an edge in force, {len(spans) - ok} without")

print("\n3. Pfizer letter (Jan 17 2024), 14 product NDCs, labeler 0409:")
in_store = [c for c in LETTER_RM if f"0409-{c}" in products]
named = [c for c in in_store if any(pp == f"0409-{c}" and s == "S093132819" for pp, s, *_ in made)]
on_date = [c for c in in_store if in_force(f"0409-{c}", "S093132819", "2023-07-19")]
print(f"   in store {len(in_store)} of 14; name Rocky Mount on any fetched label {len(named)} of {len(in_store)}; "
      f"edge in force on 2023-07-19 {len(on_date)} of {len(in_store)} ({', '.join(on_date)})")
print(f"   not in store: {', '.join(c for c in LETTER_RM if c not in in_store)}")

print("\n4. ACD-A products and their Drug node:")
for ndc, who in ACDA.items():
    print(f"   {ndc:11} {who:45} drug: {is_.get(ndc, 'NOT IN STORE')}")

print("\n5. Drug keys that contain the leftover words 'UNSPECIFIED FORM':")
keys = [r[0] for r in rows("drug.csv") if "UNSPECIFIED FORM" in r[0]]
print(f"   {len(keys)} keys, e.g. {keys[:3]}")

print("\n6. Source rows:", len(rows("source.csv")))
