"""NLM RxClass ATC level 4 classes for every single-ingredient key in scope.
URL: https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json?drugName=<name>&relaSource=ATC
Writes data/derived/atc_map.json: ingredient key -> [[ATC4 code, class name], ...] (5-character codes only)."""
import json
import os
import urllib.parse

from . import http, paths


def run(keys):
    keys = sorted({k for k in keys if "+" not in k})
    amap, nohit = {}, 0
    for k in keys:
        fn = os.path.join(paths.ATC, k.replace(" ", "_").replace("/", "_")[:120] + ".json")
        url = ("https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json?drugName=%s&relaSource=ATC"
               % urllib.parse.quote(k.lower()))
        b = http.get(url, cache=fn)
        d = json.loads(b) if b else {}
        cl = set()
        for it in (d.get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo", []):
            c = it["rxclassMinConceptItem"]
            if len(c["classId"]) == 5:
                cl.add((c["classId"], c["className"]))
        if cl:
            amap[k] = sorted(cl)
        else:
            nohit += 1
    os.makedirs(paths.DERIVED, exist_ok=True)
    json.dump(amap, open(os.path.join(paths.DERIVED, "atc_map.json"), "w"), indent=0, sort_keys=True)
    print("single-ingredient keys", len(keys), "with an ATC4 class", len(amap), "without", nohit)
    return amap
