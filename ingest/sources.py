"""Outside records we cite: fetch each one live, extract its text with pdftotext, and check that every quote we
store appears in it word for word (whitespace collapsed). A quote that is not found stops the build.
Writes data/derived/sources.json and data/derived/letters.json (the product NDCs each letter lists)."""
import datetime as dt
import json
import os
import re
import subprocess

from . import http, paths

SOURCES = [
    {"id": "fk-canada-acda-2024-10-18",
     "title": "Fresenius Kabi Canada backorder notice for ACD-A 1000 mL",
     "publisher": "Fresenius Kabi Canada Ltd.", "date": "2024-10-18",
     "url": "https://fresenius-kabi.com/content/dam/fresenius-kabi/ca/documents/product-supply-updates/2024/english/"
            "ACD-A%20Backorder%20Notification%2010.18.2024%20EN.pdf",
     "file": "fk_canada_acda_2024-10-18.pdf",
     "quote": "Baxter International is a supplier to Fresenius Kabi for this product, which is manufactured at the "
              "Baxter North Cove facility located in Marion, NC.",
     # The letter names neither Fenwal nor a US NDC, so it is not linked to Fenwal's product.
     "about": [["Event", "helene-2024"], ["Site", "S059140764"]]},
    {"id": "baxter-allocation-2024-10-01",
     "title": "Baxter allocation letter for North Cove products after Hurricane Helene",
     "publisher": "Baxter Healthcare Corporation", "date": "2024-10-01",
     "url": "https://sponsors.aha.org/rs/710-ZLL-651/images/Allocation%20Letter_HH_10.1.2024%20FINAL.pdf?version=0",
     "file": "baxter_allocation_2024-10-01.pdf",
     "quote": "we are implementing allocations on the product codes listed in this letter, effective immediately.",
     "about": [["Event", "helene-2024"], ["Site", "S059140764"]], "lists_products": True},
    {"id": "pfizer-rocky-mount-2024-01-17",
     "title": "Pfizer inventory management update for Rocky Mount products",
     "publisher": "Pfizer Inc.", "date": "2024-01-17",
     "url": "https://www.fda.gov/media/175558/download",
     "file": "pfizer_rocky_mount_2024-01-17.pdf",
     "quote": "On September 25, 2023, Pfizer announced that it had restarted the majority of its manufacturing lines "
              "at the Rocky Mount, North Carolina facility following severe damage from a tornado that occurred on "
              "July 19.",
     "about": [["Event", "rocky-mount-2023"], ["Site", "S093132819"]], "lists_products": True},
]


def collapse(s):
    return " ".join(s.replace("’", "'").split())


def letter_ndcs(raw_text):
    """Product NDCs (5-4) from package NDCs in the letter, rejoining codes split across lines."""
    j = re.sub(r"(\d)-\s+(\d)", r"\1-\2", raw_text)
    pk = re.findall(r"\b(\d{5}-\d{3,4}-\d{1,2})\b", j)
    return sorted({p.split("-")[0] + "-" + p.split("-")[1].zfill(4) for p in pk}), len(pk)


def run():
    os.makedirs(paths.SRC, exist_ok=True)
    today = dt.date.today().isoformat()
    out, letters = [], {}
    for s in SOURCES:
        pdf = os.path.join(paths.SRC, s["file"])
        b = http.get(s["url"], cache=pdf, refresh=True)
        if not b or b[:5] != b"%PDF-":
            raise SystemExit("could not fetch " + s["url"])
        txt = subprocess.run(["pdftotext", "-raw", pdf, "-"], capture_output=True, text=True, check=True).stdout
        if collapse(s["quote"]) not in collapse(txt):
            raise SystemExit("quote not found in %s: %s" % (s["id"], s["quote"]))
        rec = {k: s[k] for k in ("id", "title", "publisher", "date", "url", "quote", "about")}
        rec["checked"] = today
        if s.get("lists_products"):
            ndcs, rows = letter_ndcs(txt)
            letters[s["id"]] = {"package_rows": rows, "product_ndc54": ndcs}
            rec["about"] = rec["about"] + [["Product54", n] for n in ndcs]
        out.append(rec)
        print(s["id"], "quote found;", "lists %d products" % len(letters[s["id"]]["product_ndc54"])
              if s["id"] in letters else "")
    os.makedirs(paths.DERIVED, exist_ok=True)
    json.dump(out, open(os.path.join(paths.DERIVED, "sources.json"), "w"), indent=1)
    json.dump(letters, open(os.path.join(paths.DERIVED, "letters.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    run()
