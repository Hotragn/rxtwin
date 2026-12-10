"""Load the store's CSVs (CONTRACT section 2) into plain relational tables.

The same tables feed two things:
  - arm C, the pandas and DuckDB sandbox, which gets them as DataFrames and DuckDB tables;
  - eval/truth.py, the plain-Python answer keys.
The Relate store is built from these same CSV rows, so all three arms see the same facts.

Table shapes (normal form: one table per entity, foreign keys as columns, link tables only for
many-to-many relationships):
  labeler(id, name, duns)
  product(id, name, generic, setid, route, dosage_form, marketing_category, labeler_id, drug_id)
  drug(id, name, form_class, short, shortage_status, shortage_snapshot)
  site(id, duns, name, country, registrant_id)
  registrant(id, duns, name, masked)
  made_at(product_id, site_id, from_date, to_date, setid, version, ops)
  other_op(product_id, site_id, from_date, to_date, setid, version, ops)
  substitute(drug_id_a, drug_id_b, basis, atc4)
  event(id, name, date)
  event_hit(event_id, site_id, from_date)
"""
from __future__ import annotations

import csv
import hashlib
import os

import pandas as pd

NODE_FILES = {"labeler": "labeler.csv", "product": "product.csv", "drug": "drug.csv", "site": "site.csv",
              "registrant": "registrant.csv", "event": "event.csv"}
REL_FILES = {"LABELS": "labels.csv", "IS": "is.csv", "MADE_AT": "made_at.csv", "OTHER_OP": "other_op.csv",
             "REGISTERED_BY": "registered_by.csv", "SUBSTITUTE": "substitute.csv", "HIT": "hit.csv"}


def _read(path):
    """Read a typed-header CSV. Returns (DataFrame with plain column names, {name: type})."""
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r)
        rows = list(r)
    names, types = [], {}
    for h in header:
        if h.startswith(":START_ID"):
            n, t = "_start", "string"
        elif h.startswith(":END_ID"):
            n, t = "_end", "string"
        elif ":ID(" in h:
            n, t = h.split(":")[0] or "id", "string"
        elif ":" in h:
            n, t = h.split(":", 1)
        else:
            n, t = h, "string"
        names.append(n)
        types[n] = t
    df = pd.DataFrame(rows, columns=names, dtype=object)
    for n, t in types.items():
        if t.endswith("[]"):
            df[n] = df[n].map(lambda v: [x for x in (v or "").split(";") if x])
        elif t == "boolean":
            df[n] = df[n].map(lambda v: str(v).strip().lower() == "true")
        elif t in ("int", "long", "integer"):
            df[n] = df[n].map(lambda v: int(v) if str(v).strip() else None)
        else:
            df[n] = df[n].map(lambda v: v if v is not None else "")
    return df, types


def csv_dir_sha256(csv_dir: str) -> str:
    h = hashlib.sha256()
    for name in sorted(os.listdir(csv_dir)):
        if name.endswith(".csv"):
            h.update(name.encode())
            with open(os.path.join(csv_dir, name), "rb") as f:
                h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def load_tables(csv_dir: str) -> dict[str, pd.DataFrame]:
    p = lambda n: os.path.join(csv_dir, n)
    lab, _ = _read(p(NODE_FILES["labeler"]))
    prod, _ = _read(p(NODE_FILES["product"]))
    drug, _ = _read(p(NODE_FILES["drug"]))
    site, _ = _read(p(NODE_FILES["site"]))
    reg, _ = _read(p(NODE_FILES["registrant"]))
    labels, _ = _read(p(REL_FILES["LABELS"]))
    is_, _ = _read(p(REL_FILES["IS"]))
    made, _ = _read(p(REL_FILES["MADE_AT"]))
    other, _ = _read(p(REL_FILES["OTHER_OP"]))
    regby, _ = _read(p(REL_FILES["REGISTERED_BY"]))
    subs, _ = _read(p(REL_FILES["SUBSTITUTE"]))
    ev = _read(p(NODE_FILES["event"]))[0] if os.path.exists(p(NODE_FILES["event"])) else pd.DataFrame(columns=["id", "name", "date"])
    hit = _read(p(REL_FILES["HIT"]))[0] if os.path.exists(p(REL_FILES["HIT"])) else pd.DataFrame(columns=["_start", "_end", "from"])

    # product gets labeler_id and drug_id as foreign keys (each product has one labeler and one drug)
    lab_of = labels.drop_duplicates("_end").set_index("_end")["_start"]
    drug_of = is_.drop_duplicates("_start").set_index("_start")["_end"]
    prod = prod.copy()
    prod["labeler_id"] = prod["id"].map(lab_of).fillna("")
    prod["drug_id"] = prod["id"].map(drug_of).fillna("")
    reg_of = regby.drop_duplicates("_start").set_index("_start")["_end"]
    site = site.copy()
    site["registrant_id"] = site["id"].map(reg_of).fillna("")

    def link(df):
        out = df.rename(columns={"_start": "product_id", "_end": "site_id", "from": "from_date", "to": "to_date"})
        cols = ["product_id", "site_id", "from_date", "to_date", "setid", "version", "ops"]
        return out[[c for c in cols if c in out.columns]].reset_index(drop=True)

    tables = {
        "labeler": lab[["id", "name", "duns"]],
        "product": prod[["id", "name", "generic", "setid", "route", "dosage_form", "marketing_category", "labeler_id", "drug_id"]],
        "drug": drug[[c for c in ["id", "name", "form_class", "short", "shortage_status", "shortage_snapshot"] if c in drug.columns]],
        "site": site[["id", "duns", "name", "country", "registrant_id"]],
        "registrant": reg[[c for c in ["id", "duns", "name", "masked"] if c in reg.columns]],
        "made_at": link(made),
        "other_op": link(other),
        "substitute": subs.rename(columns={"_start": "drug_id_a", "_end": "drug_id_b"})[["drug_id_a", "drug_id_b", "basis", "atc4"]],
        "event": ev[[c for c in ["id", "name", "date"] if c in ev.columns]],
        "event_hit": hit.rename(columns={"_start": "event_id", "_end": "site_id", "from": "from_date"})[["event_id", "site_id", "from_date"]],
    }
    return {k: v.reset_index(drop=True) for k, v in tables.items()}


TABLE_DOC = """Tables (pandas DataFrames, and DuckDB tables with the same names and columns; every value is text unless noted):
  labeler(id, name, duns)                      a company on a label
  product(id, name, generic, setid, route, dosage_form, marketing_category, labeler_id, drug_id)
                                               id is the NDC product code; labeler_id -> labeler.id; drug_id -> drug.id
  drug(id, name, form_class, short, shortage_status, shortage_snapshot)
                                               id like 'HEPARIN SODIUM|INJ'; short is boolean
  site(id, duns, name, country, registrant_id) a site named on a label; registrant_id -> registrant.id ('' if none)
  registrant(id, duns, name, masked)           the FDA registrant of a site; masked is boolean
  made_at(product_id, site_id, from_date, to_date, setid, version, ops)
                                               the label version `version` of `setid` names this site as a factory;
                                               in force from from_date (inclusive) to to_date (exclusive), ISO date text;
                                               version is an integer; ops is a list of operation names
  other_op(product_id, site_id, from_date, to_date, setid, version, ops)
                                               the same shape, for sites with no manufacture operation (not factories)
  substitute(drug_id_a, drug_id_b, basis, atc4) two drugs in the same ATC4 class; treat each row as going both ways
  event(id, name, date)                        a plant loss
  event_hit(event_id, site_id, from_date)      the event hit this site"""
