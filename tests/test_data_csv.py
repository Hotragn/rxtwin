"""Checks on the typed CSVs in data/csv (the store's only input)."""
import csv
import glob
import os
import re
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, "data", "csv")


def rows(name):
    with open(os.path.join(C, name), newline="") as f:
        r = csv.reader(f)
        return next(r), list(r)


def test_duns_are_nine_digit_strings_with_leading_zeros():
    for name, col in [("site.csv", "duns:string"), ("registrant.csv", "duns:string")]:
        hdr, rs = rows(name)
        i = hdr.index(col)
        assert rs and all(re.fullmatch(r"\d{9}", r[i]) for r in rs), name
    hdr, rs = rows("site.csv")
    assert any(r[1] == "023648251" for r in rs), "Fresenius Kabi USA DUNS lost its leading zero"
    hdr, rs = rows("labeler.csv")
    assert all(r[2] == "" or re.fullmatch(r"\d{9}", r[2]) for r in rs)


def test_spans_have_from_before_to():
    for name in ("made_at.csv", "other_op.csv"):
        hdr, rs = rows(name)
        f, t = hdr.index("from:date"), hdr.index("to:date")
        assert rs and all(r[f] < r[t] for r in rs), name


def test_product_coverage_arrays_line_up():
    hdr, rs = rows("product.csv")
    cols = [hdr.index(c) for c in ("label_version:int[]", "label_from:date[]", "label_to:date[]", "label_setid:string[]")]
    for r in rs:
        parts = [r[i].split(";") if r[i] else [] for i in cols]
        assert len({len(p) for p in parts}) == 1, r[0]
        assert all(a < b for a, b in zip(parts[1], parts[2])), r[0]


def test_every_relationship_endpoint_exists():
    ids = {}
    for f in glob.glob(os.path.join(C, "*.csv")):
        hdr, rs = rows(os.path.basename(f))
        if hdr and hdr[0].startswith("id:ID("):
            ids.setdefault(hdr[0][6:-1], set()).update(r[0] for r in rs)
    for f in glob.glob(os.path.join(C, "*.csv")):
        hdr, rs = rows(os.path.basename(f))
        if hdr and hdr[0].startswith(":START_ID("):
            s, e = hdr[0][10:-1], hdr[1][8:-1]
            assert all(r[0] in ids[s] and r[1] in ids[e] for r in rs), os.path.basename(f)


def test_no_email_addresses_or_phone_numbers():
    for f in glob.glob(os.path.join(C, "*.csv")):
        text = open(f).read()
        assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), f
        assert not re.search(r"\b1-\d{3}-\d{3}-\d{4}\b", text), f


def test_unmasked_names_carry_a_company_word_or_were_reviewed():
    from ingest.common import REVIEWED, is_company
    hdr, rs = rows("registrant.csv")
    for r in rs:
        assert (r[2] == "(masked)") == (r[3] == "true")
        assert r[2] == "(masked)" or is_company(r[2]) or r[2].lower() in REVIEWED, r


def test_no_decrs_contact_name_reaches_the_csvs():
    z = os.path.join(ROOT, "data", "raw", "decrs", "drls_reg.zip")
    if not os.path.exists(z):
        pytest.skip("raw DECRS not present (fresh clone); run python -m ingest bulk")
    from ingest.common import is_company
    zf = zipfile.ZipFile(z)
    lines = zf.open([n for n in zf.namelist() if n.endswith(".txt")][0]).read().decode("latin-1").splitlines()
    hdr = [h.strip() for h in lines[0].split("\t")]
    cols = [hdr.index(c) for c in ("ESTABLISHMENT_CONTACT_NAME", "REGISTRANT_CONTACT_NAME")]
    names = set()
    for line in lines[1:]:
        v = line.split("\t")
        for i in cols:
            # contact fields sometimes hold a company name; only person-like values count
            if i < len(v) and len(v[i].strip()) > 6 and " " in v[i].strip() and not is_company(v[i]):
                names.add(v[i].strip().lower())
    cells = set()
    for name in ("site.csv", "registrant.csv", "labeler.csv"):
        hdr2, rs = rows(name)
        cells |= {c.strip().lower() for r in rs for c in r}
    leaked = sorted(names & cells)
    assert not leaked, leaked[:10]


def test_event_ids_and_hits():
    hdr, rs = rows("event.csv")
    assert {r[0] for r in rs} == {"helene-2024", "rocky-mount-2023"}
    hdr, rs = rows("hit.csv")
    assert {(r[0], r[1]) for r in rs} == {("helene-2024", "S059140764"), ("rocky-mount-2023", "S093132819")}
