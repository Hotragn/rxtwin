"""Site-only templates (rxtwin/templates_site.json), merged into the typed-tool spec.

templates.json is frozen for the eval and defines the agents' tools (team/DECISIONS.md, Fri 00:40 and 01:20 ET),
so queries only the site needs live in a second file with the same schema. `install()` adds them to rxtwin.tools.SPEC in
this process, so Tools.run, normalize, template_id and shape_result treat them like any other tool, and
`merged_spec()` is what the JSON export embeds for the browser. A site query that the agents should have too moves into
templates.json after the eval.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from . import tools

SITE_PATH = Path(__file__).with_name("templates_site.json")
SITE = json.loads(SITE_PATH.read_text(encoding="utf-8"))
SITE_TOOLS = sorted(SITE["tools"])


def site_sha256() -> str:
    return hashlib.sha256(SITE_PATH.read_bytes()).hexdigest()


def _merge(spec: dict) -> dict:
    clash = set(SITE["tools"]) & (set(spec["tools"]) | set(spec.get("aliases", {})))
    if clash and any(spec["tools"].get(n) != SITE["tools"][n] for n in clash):
        raise RuntimeError(f"site template names clash with templates.json: {sorted(clash)}")
    spec["tools"].update(copy.deepcopy(SITE["tools"]))
    spec.setdefault("notes_by_tool", {}).update(copy.deepcopy(SITE.get("notes_by_tool", {})))
    return spec


def merged_spec() -> dict:
    """templates.json plus the site templates, as one spec (a copy)."""
    return _merge(json.loads(tools.TEMPLATES_PATH.read_text(encoding="utf-8")))


def install() -> None:
    """Make the site templates runnable through rxtwin.tools in this process. Safe to call twice."""
    _merge(tools.SPEC)
