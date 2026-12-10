"""Build a CONTRACT-schema dev fixture from the round 4 kill-check CSVs.

This is only for building and debugging the eval harness before the real store
(data/csv, store/rxtwin.rl) exists. Nothing scored is ever run on it.
Label dates are not in the kill-check data, so every MADE_AT edge gets one span
2000-01-01 to 9999-12-31, version 1, except a few synthetic version changes that
exist only to exercise the dated-label code paths.

Usage: python eval/dev/make_dev_fixture.py OUT_DIR
"""
import csv, os, sys, collections

SRC = "/workspace/relate/product/context/killchecks/behind_the_label/data/graph"
REG = "/workspace/relate/product/context/round4/P2_tech/graph2"
out = sys.argv[1]
os.makedirs(out, exist_ok=True)


def rows(path):
    with open(path, newline="") as f:
        r = csv.reader(f)
        next(r)
        return list(r)


def write(name, header, data):
    with open(os.path.join(out, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)


labels = rows(f"{SRC}/labels.csv")
write("labeler.csv", ["id:ID(Labeler)", "name", "duns:string"],
      [[i, n, d] for i, d, n in rows(f"{SRC}/labeler.csv")])
setid = {}
prods = []
for ndc, brand, sid in rows(f"{SRC}/product.csv"):
    setid[ndc] = sid
    prods.append([ndc, brand, brand, sid, "", "", ""])
write("product.csv", ["id:ID(Product)", "name", "generic", "setid", "route", "dosage_form", "marketing_category"], prods)
write("drug.csv", ["id:ID(Drug)", "name", "form_class", "short:boolean", "shortage_status", "shortage_snapshot:date"],
      [[i, n, fc, s, "Current" if s == "true" else "", "2026-12-01"] for i, n, fc, s, _ in rows(f"{SRC}/drug.csv")])
write("site.csv", ["id:ID(Site)", "duns:string", "name", "country"], [[i, d, n, ""] for i, d, n in rows(f"{SRC}/site.csv")])
write("registrant.csv", ["id:ID(Registrant)", "duns:string", "name", "masked:boolean"],
      [[i, d, n, "false"] for i, d, n in rows(f"{REG}/registrant.csv")])
write("labels.csv", [":START_ID(Labeler)", ":END_ID(Product)"], labels)
write("is.csv", [":START_ID(Product)", ":END_ID(Drug)"], rows(f"{SRC}/is.csv"))
made = [[p, s, "2000-01-01", "9999-12-31", setid.get(p, ""), "1", "manufacture"] for s, p in rows(f"{SRC}/makes.csv")]
write("made_at.csv", [":START_ID(Product)", ":END_ID(Site)", "from:date", "to:date", "setid", "version:int", "ops:string[]"], made)
write("other_op.csv", [":START_ID(Product)", ":END_ID(Site)", "from:date", "to:date", "setid", "version:int", "ops:string[]"],
      [[p, s, "2000-01-01", "9999-12-31", setid.get(p, ""), "1", ops] for s, p, ops in rows(f"{SRC}/other_op.csv")])
write("registered_by.csv", [":START_ID(Site)", ":END_ID(Registrant)"], rows(f"{REG}/registered_by.csv"))
write("substitute.csv", [":START_ID(Drug)", ":END_ID(Drug)", "basis", "atc4"],
      [[a, b, "ATC4", c] for a, b, c in rows(f"{SRC}/substitute.csv")])
write("event.csv", ["id:ID(Event)", "name", "date:date"],
      [["rocky-mount-2023", "Tornado at Pfizer Rocky Mount", "2023-07-19"],
       ["helene-2024", "Hurricane Helene floods Baxter North Cove", "2024-09-26"]])
write("hit.csv", [":START_ID(Event)", ":END_ID(Site)", "from:date"],
      [["rocky-mount-2023", "S093132819", "2023-07-19"], ["helene-2024", "S059140764", "2024-09-26"]])
with open(os.path.join(out, "build.sh"), "w") as f:
    nodes = ["Labeler=labeler.csv", "Product=product.csv", "Drug=drug.csv", "Site=site.csv",
             "Registrant=registrant.csv", "Event=event.csv"]
    rels = ["LABELS=labels.csv", "IS=is.csv", "MADE_AT=made_at.csv", "OTHER_OP=other_op.csv",
            "REGISTERED_BY=registered_by.csv", "SUBSTITUTE=substitute.csv", "HIT=hit.csv"]
    args = " ".join([f"--nodes {n}" for n in nodes] + [f"--relationships {r}" for r in rels])
    f.write(f"#!/usr/bin/env bash\nset -e\ncd \"$(dirname \"$0\")\"\nrm -f dev.rl\nrelate import --graph-type -d dev.rl {args}\n")
print("wrote", out)
