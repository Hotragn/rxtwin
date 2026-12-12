"""The limits every way in enforces before a tool runs: the CLI, the HTTP API, the MCP server (and, in the same
words, the page's engine in web/wasm/tools.js).

The tools themselves are frozen with the evals (rxtwin/tools.py with v1, rxtwin/templates_v2.json and tools_v2.py
with v2), so these checks sit in front of them instead of inside. They refuse what a tool would otherwise quietly
reshape:
- a list longer than the tool's limit, counted as sent, before repeats are dropped (51 copies of one NDC is 51);
- a `limit` below 1, which the tools would raise to 1 without saying so.
`install()` loads the site and v2 templates (rxtwin.templates_v2.install) and puts `check` in front of normalize.
"""
from __future__ import annotations

import re

from . import templates_v2, tools
from .tools import ToolInputError


def check(tool: str, args: dict | None) -> None:
    spec = tools.SPEC["tools"].get(tool) or tools.SPEC["aliases"].get(tool)
    if spec is None:
        return  # normalize says the tool is unknown
    for name, p in spec["params"].items():
        value = (args or {}).get(name)
        if value is None:
            continue
        if p["kind"] == "ndc_list":
            items = re.split(r"[\n,;]+", value) if isinstance(value, str) else value
            if isinstance(items, list):
                n = sum(1 for x in items if x is not None and str(x).strip())
                if n > p["max"]:
                    raise ToolInputError(f"at most {p['max']} NDCs in one call, got {n}; split the list")
        elif p["kind"] == "limit":
            text = str(value).strip() if isinstance(value, (int, str)) and not isinstance(value, bool) else None
            if text is not None and re.fullmatch(r"-?\d+", text) and int(text) < 1:
                raise ToolInputError(f"{name} must be at least 1, got {value}")


def install() -> None:
    """The site and v2 templates, the NDC cleaning, and these checks, for this process. Safe to call twice."""
    templates_v2.install()
    inner = tools.normalize
    if getattr(inner, "_checks_inputs", False):
        return

    def normalize(tool: str, args: dict, today: str | None = None):
        check(tool, args)
        return inner(tool, args, today)
    normalize._checks_inputs = True
    tools.normalize = normalize
