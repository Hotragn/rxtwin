"""The scope: every Rx human prescription set id in openFDA NDC with an injectable product, plus Rx irrigation
solutions (sterile fluids such as Baxter's irrigation bags). Writes data/derived/scope.json."""
import json
import os
import zipfile

from . import common, paths


def ndc_rows():
    z = zipfile.ZipFile(os.path.join(paths.RAW, "openfda/ndc.zip"))
    d = json.load(z.open(z.namelist()[0]))
    return d["meta"], [r for r in d["results"] if r.get("product_type") == "HUMAN PRESCRIPTION DRUG"]


def fclass(r):
    fc = common.form_class(r.get("dosage_form"), r.get("route"))
    if fc != "INJ" and "IRRIGATION" in (r.get("route") or []):
        return "IRRIGATION"
    return fc


def in_scope(r):
    return fclass(r) in ("INJ", "IRRIGATION")


def build():
    meta, rows = ndc_rows()
    sids = sorted({s for r in rows if in_scope(r) for s in (r.get("openfda") or {}).get("spl_set_id") or []})
    os.makedirs(paths.DERIVED, exist_ok=True)
    json.dump({"ndc_last_updated": meta["last_updated"], "setids": sids},
              open(os.path.join(paths.DERIVED, "scope.json"), "w"))
    print("scope set ids", len(sids), "openFDA NDC last_updated", meta["last_updated"])
    return sids


def load():
    return json.load(open(os.path.join(paths.DERIVED, "scope.json")))["setids"]
