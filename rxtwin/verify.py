"""Recheck each hop of a product's path at the agency that owns it, live.

Hop 1, openFDA NDC API: the labeler and the label set ids for the product NDC.
Hop 2, DailyMed SPL XML for each set id: the establishments the label names with a MANUFACTURE
operation (NCI code C43360) for this NDC.
Then compare with what the store says (who_makes, today). The SPL parser here is written separately
from ingest/, so a parsing bug on one side shows up as a mismatch.

A live run saves the responses in a temp folder, or with --save in tests/fixtures/live/<ndc>/, where the\ntests replay them offline.
"""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from lxml import etree

OPENFDA_URL = "https://api.fda.gov/drug/ndc.json"
DAILYMED_SPL_URL = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}.xml"
DAILYMED_LABEL_URL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={setid}"
MANUFACTURE = "C43360"
DUNS_ROOT = "1.3.6.1.4.1.519.1"
LIVE_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "live"
HEADERS = {"User-Agent": "rxtwin-verify/1.0"}


def _local(el) -> str:
    return etree.QName(el).localname


def _children(el, name):
    return [c for c in el if isinstance(c.tag, str) and _local(c) == name]


def _first(el, name):
    found = _children(el, name)
    return found[0] if found else None


def parse_spl(xml: bytes) -> dict:
    """Set id, version, effective date, and every establishment with its operations and product codes."""
    root = etree.fromstring(xml)
    out = {"setid": None, "version": None, "effective": None, "labeler": None, "establishments": []}
    for el in root:
        if not isinstance(el.tag, str):
            continue
        name = _local(el)
        if name == "setId":
            out["setid"] = el.get("root")
        elif name == "versionNumber":
            out["version"] = int(el.get("value"))
        elif name == "effectiveTime":
            v = el.get("value", "")
            out["effective"] = f"{v[:4]}-{v[4:6]}-{v[6:8]}" if len(v) >= 8 else None
    org = root.find(".//{*}author/{*}assignedEntity/{*}representedOrganization")
    if org is not None:
        out["labeler"] = (org.findtext("{*}name") or "").strip() or None
        for entity in org.iter("{*}assignedEntity"):
            site = _first(entity, "assignedOrganization")
            performances = _children(entity, "performance")
            if site is None or not performances:
                continue
            duns = None
            for i in _children(site, "id"):
                if i.get("root") == DUNS_ROOT and i.get("extension"):
                    duns = i.get("extension").strip()
            ops = []
            for perf in performances:
                act = _first(perf, "actDefinition")
                if act is None:
                    continue
                code = _first(act, "code")
                products = [c.get("code") for c in act.iter("{*}code")
                            if c.get("codeSystem") == "2.16.840.1.113883.6.69" and c.get("code")]
                ops.append({"code": code.get("code") if code is not None else None,
                            "name": (code.get("displayName") or "").lower() if code is not None else None,
                            "products": products})
            out["establishments"].append({"duns": duns, "name": (site.findtext("{*}name") or "").strip(), "ops": ops})
    return out


def manufacture_duns(spl: dict, ndc: str) -> list[str]:
    """DUNS of sites with a MANUFACTURE operation that covers this product NDC.

    An operation that lists product codes covers only those products. One that lists none covers every
    product on the label.
    """
    out = set()
    for est in spl["establishments"]:
        for op in est["ops"]:
            if op["code"] == MANUFACTURE and est["duns"] and (not op["products"] or ndc in op["products"]):
                out.add(est["duns"])
    return sorted(out)


def response_folder(ndc: str, folder: str | Path | None = None, offline: bool = False, save: bool = False) -> Path:
    """Where verify reads or writes responses. A plain live run never touches the repo."""
    if folder:
        return Path(folder)
    if offline or save:
        return LIVE_DIR / ndc
    import tempfile
    return Path(tempfile.mkdtemp(prefix=f"rxtwin-verify-{ndc}-"))


class Fetcher:
    """Live HTTP, saving each response; or replay from a saved folder."""

    def __init__(self, folder: Path, offline: bool = False):
        self.folder = Path(folder)
        self.offline = offline

    def get(self, name: str, url: str, params: dict | None = None) -> tuple[int, bytes]:
        body_path = self.folder / name
        meta_path = self.folder / (name + ".meta.json")
        if self.offline:
            meta = json.loads(meta_path.read_text())
            return meta["status"], body_path.read_bytes()
        import requests
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        self.folder.mkdir(parents=True, exist_ok=True)
        body_path.write_bytes(r.content)
        meta_path.write_text(json.dumps({"url": r.url, "status": r.status_code,
                                         "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")},
                                        indent=1))
        return r.status_code, r.content


def openfda_hop(fetcher: Fetcher, ndc: str) -> dict:
    status, body = fetcher.get("openfda_ndc.json", OPENFDA_URL, {"search": f'product_ndc:"{ndc}"', "limit": 10})
    if status == 404:
        return {"found": False, "labelers": [], "setids": []}
    data = json.loads(body)
    results = data.get("results", [])
    labelers = sorted({r.get("labeler_name") for r in results if r.get("labeler_name")})
    setids = sorted({s for r in results for s in (r.get("openfda", {}).get("spl_set_id") or [])})
    return {"found": bool(results), "labelers": labelers, "setids": setids}


def _norm_name(s: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


def verify(ndc: str, store_result: dict, fetcher: Fetcher) -> dict:
    """Compare the store's who_makes result for today with openFDA and DailyMed, hop by hop."""
    rows = store_result["rows"]
    store_named = [r for r in rows if r.get("site_duns")]
    store_labeler = rows[0]["labeler"] if rows else None
    store_setids = sorted({r["setid"] for r in store_named})
    hops = []

    fda = openfda_hop(fetcher, ndc)
    labeler_ok = any(_norm_name(store_labeler) == _norm_name(x) for x in fda["labelers"])
    hops.append({"hop": "labeler", "source": "openFDA NDC API", "url": f'{OPENFDA_URL}?search=product_ndc:"{ndc}"',
                 "store": store_labeler, "live": fda["labelers"], "match": labeler_ok})

    for setid in sorted(set(store_setids) | set(fda["setids"])):
        status, body = fetcher.get(f"spl_{setid}.xml", DAILYMED_SPL_URL.format(setid=setid))
        store_edges = [r for r in store_named if r["setid"] == setid]
        store_duns = sorted({r["site_duns"] for r in store_edges})
        store_versions = sorted({r["version"] for r in store_edges})
        if status != 200:
            hops.append({"hop": "factory", "setid": setid, "source": "DailyMed SPL", "url": DAILYMED_SPL_URL.format(setid=setid),
                         "store_duns": store_duns, "live_duns": None, "match": False, "detail": f"HTTP {status}"})
            continue
        spl = parse_spl(body)
        live_duns = manufacture_duns(spl, ndc)
        if store_duns == live_duns:
            detail = "same factories"
        elif store_versions and spl["version"] not in store_versions:
            detail = f"label changed since the store was built: store has v{store_versions}, DailyMed now v{spl['version']}"
        else:
            detail = "factories differ"
        hops.append({"hop": "factory", "setid": setid, "source": "DailyMed SPL", "url": DAILYMED_SPL_URL.format(setid=setid),
                     "label_url": DAILYMED_LABEL_URL.format(setid=setid), "in_openfda": setid in fda["setids"],
                     "in_store": setid in store_setids, "store_versions": store_versions, "live_version": spl["version"],
                     "live_effective": spl["effective"], "store_duns": store_duns, "live_duns": live_duns,
                     "live_sites": {e["duns"]: e["name"] for e in spl["establishments"] if e["duns"] in live_duns},
                     "match": store_duns == live_duns, "detail": detail})
    ok = all(h["match"] for h in hops) and len(hops) > 1
    return {"tool": "verify", "ndc": ndc, "store_status": store_result.get("status"), "verified": ok, "hops": hops}
