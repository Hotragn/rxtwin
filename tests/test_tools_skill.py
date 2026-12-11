"""Every Cypher example in the project skill (rxtwin/skill/SKILL.md) is a pure read that returns rows on the store,
and every tool the skill names exists."""
import json
import re
from pathlib import Path

import pytest

from rxtwin.guard import Guard

ROOT = Path(__file__).resolve().parent.parent
SKILL = (ROOT / "rxtwin" / "skill" / "SKILL.md").read_text(encoding="utf-8")
STORE = ROOT / "store" / "rxtwin.rl"
EXAMPLES = re.findall(r"```cypher\n(.*?)```", SKILL, re.S)


def test_frontmatter_and_examples_present():
    assert SKILL.startswith("---\nname: rxtwin-store\ndescription: ")
    assert len(EXAMPLES) >= 5


def test_named_tools_exist():
    from rxtwin.templates_v2 import merged_spec
    spec = merged_spec()  # templates.json, the site templates and the v2 tools
    names = set(spec["tools"]) | set(spec.get("aliases", {}))
    named = set(re.findall(r"\| `(\w+)`(?: or `(\w+)`)? \|", SKILL))
    assert named and {n for pair in named for n in pair if n} <= names


@pytest.mark.skipif(not STORE.exists(), reason="needs store/rxtwin.rl")
@pytest.mark.parametrize("statement", EXAMPLES)
def test_example_is_a_read_and_returns_rows(statement):
    g = Guard(STORE, timeout_s=5.0)
    try:
        res = g.read_cypher(statement)
    finally:
        g.close()
    assert "refused" not in res and "error" not in res, res
    assert res["row_count"] > 0
