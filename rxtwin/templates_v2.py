"""RxTwin v2 tools (rxtwin/templates_v2.json) and the input cleaning every product surface shares.

templates.json and rxtwin/tools.py are frozen with the v1 eval (team/briefs/v2.md), so the v2 tools live in a second
file with the same format and rules, and `install()` loads them into rxtwin.tools in this process, next to the site
templates. The CLI, the MCP server, the API and the browser export all call it; the v1 eval code does not.

`install()` also puts `normalize` in front of the frozen one. For the v1 tools it only cleans what a buyer pastes
(an NDC with a trailing comma, an "NDC" prefix, a Unicode dash, spaces between the digit groups) and then hands the
arguments to the frozen normalize unchanged. For the v2 tools it reads the new parameter kinds: ndc_list, duns and
choice. web/wasm/tools.js does the same in the browser, and the parity tests hold the two to the same output.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

from . import site_templates, tools

V2_PATH = Path(__file__).with_name("templates_v2.json")
V2 = json.loads(V2_PATH.read_text(encoding="utf-8"))
V2_TOOLS = sorted(V2["tools"])
NEW_KINDS = {"ndc_list", "duns", "choice"}

_DASHES = re.compile("[\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d]")
_NDC_SHAPE = re.compile(r"\d{4,5}-\d{3,4}(-\d{1,2})?|\d{8,11}")


def v2_sha256() -> str:
    return hashlib.sha256(V2_PATH.read_bytes()).hexdigest()


def clean_ndc(value) -> str:
    """An NDC as a buyer pastes it, made plain: Unicode dashes become '-', an 'NDC' or 'NDC:' prefix goes, spaces
    between digit groups become '-', other spaces go, and quotes, commas, semicolons and full stops around it go."""
    s = _DASHES.sub("-", str(value)).strip().upper()
    s = re.sub(r"^NDC\s*(?:CODE)?\s*[:#]?\s*", "", s)
    s = s.strip(" \t\r\n,;.:'\"()[]")
    s = re.sub(r"(?<=\d)\s+(?=\d)", "-", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return re.sub(r"\s+", "", s)


def _clean_text(value):
    """For a text search: clean it like an NDC only when the result is NDC-shaped, so names keep their commas."""
    if value is None or not isinstance(value, str):
        return value
    c = clean_ndc(value)
    return c if _NDC_SHAPE.fullmatch(c) else value


def _merge(spec: dict) -> dict:
    clash = set(V2["tools"]) & (set(spec["tools"]) | set(spec.get("aliases", {})))
    if clash and any(spec["tools"].get(n) != V2["tools"][n] for n in clash):
        raise RuntimeError(f"v2 template names clash with templates.json: {sorted(clash)}")
    spec["tools"].update(copy.deepcopy(V2["tools"]))
    spec.setdefault("notes_by_tool", {}).update(copy.deepcopy(V2.get("notes_by_tool", {})))
    return spec


def merged_spec() -> dict:
    """templates.json, the site templates and the v2 templates, as one spec (a copy)."""
    return _merge(site_templates.merged_spec())


_V1_NORMALIZE = getattr(tools, "_v1_normalize", tools.normalize)
tools._v1_normalize = _V1_NORMALIZE


def normalize(tool: str, args: dict, today: str | None = None) -> tuple[dict, dict]:
    spec = tools.SPEC["tools"].get(tool) or tools.SPEC["aliases"].get(tool)
    if spec is None:
        raise tools.ToolInputError(f'unknown tool "{tool}"')
    args = dict(args or {})
    kinds = {n: p["kind"] for n, p in spec["params"].items()}
    for name, kind in kinds.items():
        v = args.get(name)
        if kind in ("ndc", "ndc_text") and isinstance(v, str):
            args[name] = clean_ndc(v)
        elif kind == "text":
            args[name] = _clean_text(v)
        elif kind == "pairs" and isinstance(v, list):
            out = []
            for pair in v:
                if isinstance(pair, dict):
                    pair = {k: clean_ndc(x) if k in ("current", "candidate") and isinstance(x, str) else x for k, x in pair.items()}
                elif isinstance(pair, (list, tuple)) and len(pair) == 2:
                    pair = [clean_ndc(x) if isinstance(x, str) else x for x in pair]
                out.append(pair)
            args[name] = out
    if not NEW_KINDS & set(kinds.values()):
        return _V1_NORMALIZE(tool, args, today)
    return _normalize_v2(tool, spec, args, today)


def _normalize_v2(tool: str, spec: dict, args: dict, today: str | None) -> tuple[dict, dict]:
    import datetime
    today = today or datetime.date.today().isoformat()
    unknown = set(args) - set(spec["params"])
    if unknown:
        raise tools.ToolInputError(f"unknown argument(s) for {tool}: {', '.join(sorted(unknown))}")
    shown: dict = {}
    params: dict = {"today": today}
    for name, p in spec["params"].items():
        value = args.get(name)
        kind = p["kind"]
        if p.get("required") and (value is None or (isinstance(value, str) and not value.strip())):
            raise tools.ToolInputError(f"{name} is required")
        if kind == "date":
            shown[name] = params[name] = tools._date(value, p.get("default"), today)
        elif kind == "event":
            ev = str(value).strip().lower() if value is not None and str(value).strip() else None
            shown[name] = params[name] = ev
        elif kind == "limit":
            raw = p["default"] if value is None else value
            if isinstance(raw, bool) or not (isinstance(raw, int) or (isinstance(raw, str) and re.fullmatch(r"\s*\d+\s*", raw))):
                raise tools.ToolInputError(f"{name} must be a whole number")
            shown[name] = params[name] = max(1, min(int(raw), p["max"]))
        elif kind == "text":
            text = tools._required_text(value, name).upper()
            shown[name] = params[name] = text
            params["ndcs"] = tools.ndc_candidates(text)
        elif kind == "choice":
            text = str(value).strip().lower() if value is not None else ""
            if text not in p["choices"]:
                raise tools.ToolInputError(f'{name} must be one of {", ".join(p["choices"])}; got "{value}"')
            shown[name] = params[name] = text
        elif kind == "duns":
            if value is None or not str(value).strip():
                shown[name] = params[name] = None
                continue
            digits = re.sub(r"[\s-]", "", str(value))
            digits = digits[1:] if re.fullmatch(r"[Ss]\d+", digits) else digits
            if not re.fullmatch(r"\d{1,9}", digits):
                raise tools.ToolInputError(f'{name} must be a DUNS number (up to 9 digits), got "{value}"')
            shown[name] = params[name] = digits.zfill(9)
        elif kind == "ndc_list":
            items = value
            if isinstance(items, str):
                items = [x for x in re.split(r"[\n,;]+", items)]
            if not isinstance(items, list):
                raise tools.ToolInputError(f"{name} must be a list of NDCs")
            cleaned, seen = [], set()
            for x in items:
                if x is None or not str(x).strip():
                    continue
                c = clean_ndc(x)
                if c and c not in seen:
                    seen.add(c)
                    cleaned.append(c)
            if not cleaned:
                raise tools.ToolInputError(f"{name} is required: give at least one NDC")
            if len(cleaned) > p["max"]:
                raise tools.ToolInputError(f"at most {p['max']} NDCs in one call, got {len(cleaned)}; split the list")
            shown[name] = cleaned
            params["items"] = [{"input": c, "candidates": tools.ndc_candidates(c)} for c in cleaned]
        else:
            raise AssertionError(f"unknown parameter kind {kind}")
    return shown, params


def install() -> None:
    """Load the site and v2 templates into rxtwin.tools and put the cleaning normalize in front. Safe to call twice."""
    site_templates.install()
    _merge(tools.SPEC)
    tools.normalize = normalize
