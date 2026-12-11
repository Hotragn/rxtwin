"""web/data/manifest.json lists exactly the optional data files that exist.

The page fetches an optional file (a recorded run, the results table) only when the manifest lists
it, so a stale list would hide a real file, and an extra entry would bring back a 404.
"""

import json
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "web"


def on_disk():
    found = {p.relative_to(WEB).as_posix() for p in (WEB / "data" / "tapes").glob("*.json")}
    if (WEB / "data" / "results.json").exists():
        found.add("data/results.json")
    return found


def test_manifest_matches_files():
    listed = set(json.loads((WEB / "data" / "manifest.json").read_text())["optional"])
    assert listed == on_disk(), f"listed but missing: {sorted(listed - on_disk())}; present but not listed: {sorted(on_disk() - listed)}"


def test_case_files_are_optional_paths():
    cases = json.loads((WEB / "data" / "cases.json").read_text())
    for key, case in cases.items():
        if not isinstance(case, dict) or "hero_call" not in case:
            continue
        for field in ("tape", "arms"):
            path = case.get(field)
            if path:
                assert path.startswith("data/tapes/") and path.endswith(".json"), (key, field, path)
