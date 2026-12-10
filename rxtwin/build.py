"""Build a Relate store from a folder of CSVs in the CONTRACT schema, with `relate import --graph-type`.

kg's store/build.sh builds the committed store. This builder is for test fixtures and for
rebuilding a throwaway copy; it uses the same file names and the same flags.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

NODE_FILES = {"Labeler": "labeler.csv", "Product": "product.csv", "Drug": "drug.csv", "Site": "site.csv",
              "Registrant": "registrant.csv", "Event": "event.csv", "Source": "source.csv"}
REL_FILES = {"LABELS": "labels.csv", "IS": "is.csv", "MADE_AT": "made_at.csv", "OTHER_OP": "other_op.csv",
             "REGISTERED_BY": "registered_by.csv", "SUBSTITUTE": "substitute.csv", "HIT": "hit.csv"}
ABOUT_FILES = ["about.csv", "about_event.csv", "about_site.csv", "about_product.csv", "about_labeler.csv"]


def _has_rows(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open(encoding="utf-8") as fh:
        return sum(1 for _ in zip(range(2), fh)) > 1


def build_store(csv_dir: str | Path, out: str | Path) -> dict:
    csv_dir, out = Path(csv_dir), Path(out)
    if out.exists():
        raise FileExistsError(out)
    cmd = ["relate", "import", "--database", str(out), "--graph-type", "--json"]
    for tag, name in NODE_FILES.items():
        if _has_rows(csv_dir / name):
            cmd += ["--nodes", f"{tag}={csv_dir / name}"]
    for typ, name in REL_FILES.items():
        if _has_rows(csv_dir / name):
            cmd += ["--relationships", f"{typ}={csv_dir / name}"]
    for name in ABOUT_FILES:
        if _has_rows(csv_dir / name):
            cmd += ["--relationships", f"ABOUT={csv_dir / name}"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"relate import failed (exit {proc.returncode}): {proc.stdout[-2000:]} {proc.stderr[-2000:]}")
    return json.loads(proc.stdout)


if __name__ == "__main__":
    report = build_store(sys.argv[1], sys.argv[2])
    print(json.dumps({k: report[k] for k in ("nodes", "relationships", "nodes_by_label", "relationships_by_type")}))
