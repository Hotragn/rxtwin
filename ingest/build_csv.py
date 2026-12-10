"""Turn the fetched files into the typed CSVs in data/csv/ (CONTRACT.md section 2). Deterministic: every file is
sorted, so the same inputs give byte-identical CSVs.

Span rule: a label version is in force from its DailyMed published date (history.json) until the published date
of the next version listed, or 9999-12-31 for the current one. Only versions we fetched carry edges. Each Product
also lists the fetched versions that name it (label_version, label_from, label_to), so a tool can tell
"no label on record for that date" from "the label names no factory"."""
import collections
import csv
import datetime as dt
import itertools
import json
import os
import zipfile
from multiprocessing import Pool

from . import common, estab, paths, scope

FOREVER = "9999-12-31"
EVENTS = [  # id, name, date, DUNS of the site hit
    ("helene-2024", "Hurricane Helene floods Baxter North Cove (Marion, NC)", "2024-09-26", "059140764"),
    ("rocky-mount-2023", "Tornado hits Pfizer Rocky Mount (Rocky Mount, NC)", "2023-07-19", "093132819"),
]


def duns9(x):
    x = (x or "").strip()
    return x.zfill(9) if x.isdigit() and len(x) <= 9 else None


def _parse(path):
    with open(os.path.join(paths.ROOT, path), "rb") as f:
        r = estab.parse(f.read())
    if r is None:
        return path, None
    r["products"] = {k: v for k, v in r["products"].items()}
    return path, r


def _key(path):
    st = os.stat(os.path.join(paths.ROOT, path))
    return "%s|%d|%d" % (path, st.st_size, st.st_mtime_ns)  # a refreshed file at the same path parses again


def parse_all(files):
    cache_path = os.path.join(paths.DERIVED, "parsed.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    keys = {f: _key(f) for f in files}
    todo = sorted(f for f in files if keys[f] not in cache)
    if todo:
        with Pool(8) as p:
            for path, r in p.imap_unordered(_parse, todo, chunksize=20):
                cache[keys[path]] = r
        cache = {k: v for k, v in cache.items() if k in set(keys.values())}
        tmp = cache_path + ".part"
        json.dump(cache, open(tmp, "w"))
        os.replace(tmp, cache_path)
    return {f: cache[keys[f]] for f in files}


def decrs():
    z = zipfile.ZipFile(os.path.join(paths.RAW, "decrs/drls_reg.zip"))
    name = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
    out = {}
    with z.open(name) as f:
        lines = f.read().decode("latin-1").splitlines()
    hdr = [h.strip() for h in lines[0].split("\t")]
    # Only these columns are read. Contact names, emails and agent details are never read.
    keep = ("DUNS_NUMBER", "FIRM_NAME", "ADDRESS", "REGISTRANT_NAME", "REGISTRANT_DUNS")
    ix = {k: hdr.index(k) for k in keep}
    for line in lines[1:]:
        v = line.split("\t")
        if len(v) <= max(ix.values()):
            continue
        rec = {k: v[i].strip() for k, i in ix.items()}
        d = duns9(rec["DUNS_NUMBER"])
        if d:
            out.setdefault(d, rec)
    return out


def country(address):
    a = (address or "").strip()
    if a.endswith(")") and "(" in a:
        return a.rsplit("(", 1)[1].rstrip(")").strip()
    return ""


def shortages():
    z = zipfile.ZipFile(os.path.join(paths.RAW, "openfda/shortages.zip"))
    d = json.load(z.open(z.namelist()[0]))
    rank = {"Current": 3, "To Be Discontinued": 2, "Resolved": 1}
    best = {}
    for r in d["results"]:
        of = r.get("openfda") or {}
        subs = of.get("substance_name")
        if not subs:
            continue  # rows with no substance_name are not matched (counted in the report)
        key = common.ing_key(subs)
        fc = scope.fclass({"dosage_form": r.get("dosage_form"), "route": of.get("route")})
        st = r.get("status") or ""
        k = (key, fc)
        if rank.get(st, 0) > rank.get(best.get(k), 0):
            best[k] = st
    nosub = sum(1 for r in d["results"] if not (r.get("openfda") or {}).get("substance_name"))
    return d["meta"]["last_updated"], best, len(d["results"]), nosub


def write(name, header, rows):
    rows = sorted(set(tuple(r) for r in rows))
    with open(os.path.join(paths.CSV, name), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def arr(xs):
    return ";".join(str(x) for x in xs)


def build():
    os.makedirs(paths.CSV, exist_ok=True)
    meta, rows = scope.ndc_rows()
    rows = [r for r in rows if scope.in_scope(r)]
    versions = json.load(open(os.path.join(paths.DERIVED, "versions.json")))
    report = collections.OrderedDict()
    report["openfda_ndc_last_updated"] = meta["last_updated"]
    report["ndc_rows_in_scope"] = len(rows)
    report["ndc_rows_in_scope_without_setid"] = sum(1 for r in rows if not (r.get("openfda") or {}).get("spl_set_id"))

    # Products (one per openFDA product NDC; a few NDCs sit on more than one set id)
    by_ndc = collections.defaultdict(list)
    for r in rows:
        if (r.get("openfda") or {}).get("spl_set_id"):
            by_ndc[r["product_ndc"]].append(r)
    prod, prod_setids, prod_drug = {}, {}, {}
    drugs = {}
    for ndc, rs in by_ndc.items():
        rs = sorted(rs, key=lambda r: r["openfda"]["spl_set_id"][0])
        r0 = rs[0]
        sids = sorted({s for r in rs for s in r["openfda"]["spl_set_id"]})
        names = [a.get("name", "") for a in r0.get("active_ingredients") or []] or [r0.get("generic_name", "")]
        key, fc = common.ing_key(names), scope.fclass(r0)
        did = key + "|" + fc
        drugs[did] = (key, fc)
        prod_drug[ndc] = did
        prod_setids[ndc] = sids
        routes = sorted({x for r in rs for x in r.get("route") or []})
        prod[ndc] = {"name": r0.get("brand_name") or r0.get("generic_name") or "", "generic": r0.get("generic_name") or "",
                     "setid": sids[0], "route": routes, "dosage_form": r0.get("dosage_form") or "",
                     "marketing_category": r0.get("marketing_category") or "", "ndc54": common.ndc54(ndc)}
    report["products"] = len(prod)
    report["products_on_more_than_one_setid"] = sum(1 for s in prod_setids.values() if len(s) > 1)
    n54 = {}
    for ndc, sids in prod_setids.items():
        for s in sids:
            n54[(s, prod[ndc]["ndc54"])] = ndc

    files = sorted({f for v in versions.values() for f in v["files"].values()})
    parsed = parse_all(files)

    labelers, labels = {}, set()
    sites = {}
    made, other = {}, {}
    cover = collections.defaultdict(list)  # ndc -> [(version, from, to, setid)]
    mfg_no_ndc = 0
    for sid in sorted(versions):
        v = versions[sid]
        hist = sorted(v["history"])
        pubs = {ver: d for ver, d in hist}
        nxt = {hist[i][0]: hist[i + 1][1] for i in range(len(hist) - 1)}
        for ver_s, f in sorted(v["files"].items(), key=lambda kv: int(kv[0]) if kv[0] != "None" else -1):
            r = parsed.get(f)
            if not r or ver_s == "None":
                continue
            ver = int(ver_s)
            eff = r.get("effective") or ""
            frm = pubs.get(ver) or (eff[:4] + "-" + eff[4:6] + "-" + eff[6:8] if len(eff) >= 8 else None)
            if not frm:
                continue
            to = FOREVER if ver == v["current"] else nxt.get(ver, FOREVER)
            listed = {n54[(sid, common.ndc54(c))] for c in r["products"] if (sid, common.ndc54(c)) in n54}
            for ndc in listed:
                cover[ndc].append((ver, frm, to, sid))
            if ver == v["current"]:
                ld = duns9(r.get("labeler_duns"))
                lname = (r.get("labeler") or "").strip()
                lid = "L" + ld if ld else "LN:" + lname.upper()
                labelers.setdefault(lid, (ld or "", lname))
                for ndc in listed:
                    labels.add((lid, ndc))
            for e in r["establishments"]:
                d = duns9(e["duns"])
                if not d:
                    continue
                sites.setdefault(d, {})[ver if ver == v["current"] else -1] = e["name"]
                if e["manufacture"] and not e["ndcs"]:
                    mfg_no_ndc += 1
                mset = {n54[(sid, common.ndc54(c))] for c in e["mfg_ndcs"] if (sid, common.ndc54(c)) in n54}
                aset = {n54[(sid, common.ndc54(c))] for c in e["ndcs"] if (sid, common.ndc54(c)) in n54}
                for ndc in aset:
                    k = (ndc, "S" + d, frm, to, sid, ver)
                    tgt = made if ndc in mset else other
                    tgt.setdefault(k, set()).update(e["ops"])
    report["establishment_entries_with_manufacture_but_no_ndc_listed"] = mfg_no_ndc
    # a site that manufactures a product in a version is MADE_AT only (no duplicate OTHER_OP for that version)
    for k in list(other):
        if k in made:
            made[k] |= other.pop(k)

    # Labelers for products whose current label failed to fetch or parse: fall back to the openFDA name
    have = {n for _, n in labels}
    by_name = {}
    for lid, (d, nm) in sorted(labelers.items()):
        if d:
            by_name.setdefault(nm.upper(), lid)  # reuse a labeler with a DUNS rather than split a company
    for ndc in prod:
        if ndc not in have:
            lname = by_ndc[ndc][0].get("labeler_name") or ""
            lid = by_name.get(lname.upper(), "LN:" + lname.upper())
            labelers.setdefault(lid, ("", lname))
            labels.add((lid, ndc))

    dec = decrs()
    regs, reg_by = {}, set()
    site_rows = []
    for d, names in sites.items():
        name = names.get(max(names)) or ""
        rec = dec.get(d)
        nm, _ = common.mask_name(name)
        site_rows.append(("S" + d, d, nm, country(rec["ADDRESS"]) if rec else ""))
        if rec and duns9(rec["REGISTRANT_DUNS"]):
            rd = duns9(rec["REGISTRANT_DUNS"])
            rn, masked = common.mask_name(rec["REGISTRANT_NAME"])
            regs["R" + rd] = (rd, rn, str(masked).lower())
            reg_by.add(("S" + d, "R" + rd))
    report["sites"] = len(site_rows)
    report["sites_found_in_decrs"] = len(reg_by)

    snap, short, nshort, nosub = shortages()
    report["shortage_rows"] = nshort
    report["shortage_rows_without_substance_name_not_matched"] = nosub
    report["shortage_snapshot"] = snap
    from . import atc
    amap = atc.run({k for k, fc in drugs.values() if fc == "INJ"})
    byc = collections.defaultdict(set)
    for did, (k, fc) in drugs.items():
        if fc == "INJ":
            for c, _ in amap.get(k, []):
                byc[c].add(did)
    pair = {}
    for c in sorted(byc):
        for a, b in itertools.combinations(sorted(byc[c]), 2):
            pair.setdefault((a, b), c)

    n = collections.OrderedDict()
    n["Labeler"] = write("labeler.csv", ["id:ID(Labeler)", "name:string", "duns:string"],
                         [(k, common.mask_name(nm)[0], d) for k, (d, nm) in labelers.items()])
    prow = []
    for ndc, p in prod.items():
        cv = sorted(set(cover.get(ndc, [])))
        prow.append((ndc, p["name"], p["generic"], p["setid"], arr(prod_setids[ndc]), arr(p["route"]), p["dosage_form"],
                     p["marketing_category"], p["ndc54"], arr(c[0] for c in cv), arr(c[1] for c in cv),
                     arr(c[2] for c in cv), arr(c[3] for c in cv)))
    n["Product"] = write("product.csv", ["id:ID(Product)", "name:string", "generic:string", "setid:string",
                                         "setids:string[]", "route:string[]", "dosage_form:string",
                                         "marketing_category:string", "ndc54:string", "label_version:int[]",
                                         "label_from:date[]", "label_to:date[]", "label_setid:string[]"], prow)
    n["Drug"] = write("drug.csv", ["id:ID(Drug)", "name:string", "form_class:string", "short:boolean",
                                   "shortage_status:string", "shortage_snapshot:date", "atc4:string[]"],
                      [(did, k, fc, str(short.get((k, fc)) == "Current").lower(), short.get((k, fc), ""), snap,
                        arr(c for c, _ in amap.get(k, [])) if fc == "INJ" else "")
                       for did, (k, fc) in drugs.items()])
    n["Site"] = write("site.csv", ["id:ID(Site)", "duns:string", "name:string", "country:string"], site_rows)
    n["Registrant"] = write("registrant.csv", ["id:ID(Registrant)", "duns:string", "name:string", "masked:boolean"],
                            [(k, d, nm, m) for k, (d, nm, m) in regs.items()])
    n["Event"] = write("event.csv", ["id:ID(Event)", "name:string", "date:date"], [e[:3] for e in EVENTS])
    rel = collections.OrderedDict()
    rel["LABELS"] = write("labels.csv", [":START_ID(Labeler)", ":END_ID(Product)"], labels)
    rel["IS"] = write("is.csv", [":START_ID(Product)", ":END_ID(Drug)"], prod_drug.items())
    hdr = [":START_ID(Product)", ":END_ID(Site)", "from:date", "to:date", "setid:string", "version:int", "ops:string[]"]
    rel["MADE_AT"] = write("made_at.csv", hdr, [k + (arr(sorted(o)),) for k, o in made.items()])
    rel["OTHER_OP"] = write("other_op.csv", hdr, [k + (arr(sorted(o)),) for k, o in other.items()])
    rel["REGISTERED_BY"] = write("registered_by.csv", [":START_ID(Site)", ":END_ID(Registrant)"], reg_by)
    rel["SUBSTITUTE"] = write("substitute.csv", [":START_ID(Drug)", ":END_ID(Drug)", "basis:string", "atc4:string"],
                              [(a, b, "ATC4", c) for (a, b), c in pair.items()])
    site_ids = {r[0] for r in site_rows}
    rel["HIT"] = write("hit.csv", [":START_ID(Event)", ":END_ID(Site)", "from:date"],
                       [(e[0], "S" + e[3], e[2]) for e in EVENTS if "S" + e[3] in site_ids])
    src = os.path.join(paths.DERIVED, "sources.json")
    srcs = json.load(open(src)) if os.path.exists(src) else []
    n["Source"] = write("source.csv", ["id:ID(Source)", "title:string", "publisher:string", "date:date", "url:string",
                                       "quote:string", "checked:date"],
                        [(s["id"], s["title"], s["publisher"], s["date"], s["url"], s["quote"], s["checked"]) for s in srcs])
    about = collections.defaultdict(list)
    by54 = {p["ndc54"]: ndc for ndc, p in prod.items()}
    for s in srcs:
        for label, target in s["about"]:
            if label == "Product54":  # letter NDCs: link only products that are in the store
                if target in by54:
                    about["Product"].append((s["id"], by54[target]))
            else:
                about[label].append((s["id"], target))
    for label in ("Event", "Site", "Product", "Labeler"):
        rel["ABOUT_" + label] = write("about_%s.csv" % label.lower(), [":START_ID(Source)", ":END_ID(%s)" % label],
                                      about.get(label, []))
    report["nodes"] = n
    report["relationships"] = rel
    json.dump(report, open(os.path.join(paths.CSV, "build_report.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    build()
