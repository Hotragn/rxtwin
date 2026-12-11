"""docs/relate.md prints the nearest_independent_source query and its template id: both must match templates.json."""
import json
from pathlib import Path

from rxtwin.tools import template_id

ROOT = Path(__file__).resolve().parent.parent


def test_doc_prints_the_live_nearest_query():
    doc = (ROOT / "docs" / "relate.md").read_text(encoding="utf-8")
    cypher = "\n".join(json.loads((ROOT / "rxtwin" / "templates.json").read_text())["tools"]["nearest_independent_source"]["cypher"])
    assert f"```cypher\n{cypher}\n```" in doc
    assert template_id("nearest_independent_source") in doc
