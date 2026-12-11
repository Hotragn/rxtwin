"""Write web/data/scale.json: the site template shared_plant_scale run on store/rxtwin.rl, for the page's first paint.

The page shows these numbers before the in-browser engine has loaded, then reruns the same template with Relate WASM
and shows the hash; both must match. The same numbers computed in plain Python over data/csv
(ingest.csv_counts.scale) are checked here too, and the file says so. Run by `make web-data`:

    python store/scale_json.py web/data/scale.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ingest.csv_counts import scale  # noqa: E402
from rxtwin import site_templates  # noqa: E402
from rxtwin.tools import Tools  # noqa: E402

TODAY = "2026-12-10"  # the store's today, as everywhere else
EVENT_DATES = {"helene-2024": "2024-09-26", "rocky-mount-2023": "2023-07-19"}


def run(tools: Tools, on_date: str) -> dict:
    r = tools.run("shared_plant_scale", {"on_date": on_date})
    row = r["rows"][0]
    csv_side = scale(on_date, 10)
    if row != csv_side:
        raise SystemExit(f"store and data/csv disagree on {on_date}:\n{row}\n{csv_side}")
    return {"args": r["args"], "template_id": r["template_id"], "rows_sha256": r["rows_sha256"], "row": row}


def main(out: str) -> None:
    site_templates.install()
    tools = Tools(str(ROOT / "store" / "rxtwin.rl"), today=TODAY)
    try:
        doc = {
            "tool": "shared_plant_scale",
            "note": ("Computed from store/rxtwin.rl with the site template shared_plant_scale (rxtwin/templates_site.json) "
                     "and checked against the same counts in plain Python over data/csv (ingest/csv_counts.py, scale). "
                     "A product's plant is a MADE_AT edge in force on the date; a different company means a different labeler. "
                     "Labelers (LABELS) and the shortage flags (openFDA snapshot, shortage_snapshot) are today's on every date."),
            "today": run(tools, TODAY),
            "events": {ev: run(tools, d) for ev, d in EVENT_DATES.items()},
            "csv_check": "agrees",
        }
    finally:
        tools.close()
    Path(out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    t = doc["today"]["row"]
    print(f"{out}: {t['products_sharing_a_plant']} of {t['products_naming_a_plant']} products share a plant with another "
          f"labeler on {t['on_date']}; rows_sha256 {doc['today']['rows_sha256'][:16]}; data/csv agrees")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "web" / "data" / "scale.json"))
