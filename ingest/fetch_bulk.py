"""Fetch the bulk public files: openFDA NDC, openFDA drug shortages, FDA DECRS. Always fetched live (refresh)."""
import os

from . import http, paths

BULK = {
    "ndc": ("https://download.open.fda.gov/drug/ndc/drug-ndc-0001-of-0001.json.zip", "openfda/ndc.zip"),
    "shortages": ("https://download.open.fda.gov/drug/shortages/drug-shortages-0001-of-0001.json.zip",
                  "openfda/shortages.zip"),
    "decrs": ("https://www.accessdata.fda.gov/cder/drls_reg.zip", "decrs/drls_reg.zip"),
}


def run(refresh=True):
    for key, (url, rel) in BULK.items():
        path = os.path.join(paths.RAW, rel)
        if os.path.exists(path) and not refresh:
            print(key, "cached", path)
            continue
        b = http.get(url, cache=path, refresh=True, timeout=600)
        print(key, url, "->", len(b) if b else None, "bytes")
        if b is None:
            raise SystemExit("could not fetch " + url)


if __name__ == "__main__":
    run()
