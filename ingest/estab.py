"""Copied from context/killchecks/behind_the_label/scripts/estab.py (a working, checked parser).

Establishment parser for DailyMed SPL XML. Uses lxml with namespace-agnostic local-name matching, so
attribute order, case of operation names and the hl7 namespace do not matter.

Structure (author block):
 author/assignedEntity/representedOrganization  = labeler (id extension = labeler DUNS, name)
   assignedEntity/assignedOrganization          = registrant (sometimes)
     assignedEntity/assignedOrganization        = establishment (DUNS, name)
     assignedEntity/performance/actDefinition/code displayName (manufacture, analysis, pack, label, api manufacture...)
       .../product/manufacturedProduct/manufacturedMaterialKind/code code = NDC product code
We take every assignedOrganization that has a sibling performance list, which covers both 2- and 3-level nesting."""
from lxml import etree

DUNS_ROOT = "1.3.6.1.4.1.519.1"
MFG_CODES = {"C43360"}  # NCI 'manufacture'
# other codes seen: C82401 api manufacture, C25391 analysis, C84731 pack, C73606 relabel, C73607 repack,
# C48482 label, C25428 sterilize, C84732 particle size reduction


def L(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def kids(el, name):
    return [c for c in el if L(c) == name]


def parse(xml_bytes):
    """Return dict: labeler, labeler_duns, products (ndc product code -> name, form, generic),
    establishments: list of {duns, name, ops:set(display lower), codes:set, ndcs:set}."""
    try:
        root = etree.fromstring(xml_bytes, parser=etree.XMLParser(recover=True, huge_tree=True))
    except Exception:
        return None
    res = {"labeler": None, "labeler_duns": None, "establishments": [], "products": {}, "version": None,
           "effective": None, "title": None}
    for c in root:
        if L(c) == "versionNumber":
            res["version"] = c.get("value")
        if L(c) == "effectiveTime":
            res["effective"] = c.get("value")
    for author in [e for e in root.iter() if L(e) == "author"][:1]:
        for ro in [e for e in author.iter() if L(e) == "representedOrganization"][:1]:
            for c in ro:
                if L(c) == "id" and c.get("root") == DUNS_ROOT:
                    res["labeler_duns"] = c.get("extension")
                if L(c) == "name" and res["labeler"] is None:
                    res["labeler"] = (c.text or "").strip()
        for ae in [e for e in author.iter() if L(e) == "assignedEntity"]:
            perfs = kids(ae, "performance")
            orgs = kids(ae, "assignedOrganization")
            if not perfs or not orgs:
                continue
            org = orgs[0]
            duns = None; name = None
            for c in org:
                if L(c) == "id" and (c.get("root") == DUNS_ROOT or duns is None) and c.get("extension"):
                    duns = c.get("extension")
                if L(c) == "name":
                    name = (c.text or "").strip()
            ops = set(); codes = set(); ndcs = set(); mfg_ndcs = set()
            for p in perfs:
                for ad in kids(p, "actDefinition"):
                    cd = kids(ad, "code")
                    disp = code = ""
                    if cd:
                        disp = (cd[0].get("displayName") or "").strip().lower()
                        code = (cd[0].get("code") or "").strip().upper()
                        ops.add(disp); codes.add(code)
                    for k in ad.iter():
                        if L(k) == "manufacturedMaterialKind":
                            for kc in kids(k, "code"):
                                if kc.get("code"):
                                    ndcs.add(kc.get("code"))
                                    if code in MFG_CODES or disp == "manufacture":
                                        mfg_ndcs.add(kc.get("code"))
            res["establishments"].append({"duns": duns, "name": name, "ops": sorted(ops), "codes": sorted(codes),
                                          "ndcs": sorted(ndcs), "mfg_ndcs": sorted(mfg_ndcs),
                                          "manufacture": bool(codes & MFG_CODES) or "manufacture" in ops})
    for mp in [e for e in root.iter() if L(e) == "manufacturedProduct"]:
        inner = kids(mp, "manufacturedProduct") or kids(mp, "manufacturedMedicine")
        if not inner:
            continue
        m = inner[0]
        code = name = form = generic = None
        for c in m:
            if L(c) == "code":
                code = c.get("code")
            elif L(c) == "name":
                name = (c.text or "").strip()
            elif L(c) == "formCode":
                form = c.get("displayName")
            elif L(c) == "asEntityWithGeneric":
                for g in c.iter():
                    if L(g) == "name":
                        generic = (g.text or "").strip(); break
        if code and code not in res["products"]:
            res["products"][code] = {"name": name, "form": form, "generic": generic}
    for c in root:
        if L(c) == "title":
            res["title"] = " ".join("".join(c.itertext()).split())
    return res


def mfg_sites(res):
    return [(e["duns"], e["name"]) for e in res["establishments"] if e["manufacture"]]


if __name__ == "__main__":
    import sys, json
    r = parse(open(sys.argv[1], "rb").read())
    print(json.dumps({k: v for k, v in r.items() if k != "products"}, indent=1)[:3000])
    print("products", list(r["products"].items())[:5])
