"""Tools for v1 and v2 together, without changing anything v1 runs (team/briefs/v2.md, ml's contract for arm E2).

`Tools(store, today=None).run(name, args)` answers every v1 tool through rxtwin.tools.Tools itself, so a v1 call
gives exactly what v1 gives, and the v2 tools from rxtwin/templates_v2.json through the same steps (normalize,
template, rows, rows_sha256, the same result shape). Nothing global is changed: rxtwin.tools.SPEC and normalize stay
as v1 left them. `agent_specs()` gives the v2 tools' schemas in the shape rxtwin.agent.toolsets.typed_specs() uses.
"""
from __future__ import annotations

import hashlib

from . import tools as v1
from .templates_v2 import V2, V2_TOOLS, _clean_text, _normalize_v2

SHARED_NOTES = v1.SPEC["notes"]


def template_id(name: str) -> str:
    return f"{name}@{hashlib.sha256(chr(10).join(V2['tools'][name]['cypher']).encode()).hexdigest()[:12]}"


def normalize(name: str, args: dict, today: str | None = None) -> tuple[dict, dict]:
    spec = V2["tools"][name]
    args = dict(args or {})
    for pname, p in spec["params"].items():
        if p["kind"] == "text":
            args[pname] = _clean_text(args.get(pname))
    return _normalize_v2(name, spec, args, today)


def shape_result(name: str, shown: dict, rows: list[dict]) -> dict:
    """rxtwin.tools.shape_result's rules, with the v2 template id and notes."""
    result = {"tool": name, "args": shown, "template_id": template_id(name), "rows": rows, "rows_sha256": v1.rows_sha256(rows)}
    verdicts = sorted({r["verdict"] for r in rows if "verdict" in r})
    if len(verdicts) == 1:
        result["verdict"] = verdicts[0]
        result["note"] = V2.get("notes_by_tool", {}).get(name, {}).get(verdicts[0]) or SHARED_NOTES.get(verdicts[0], "")
    return result


class Tools(v1.Tools):
    """rxtwin.tools.Tools plus the v2 tools."""

    def run(self, tool: str, args: dict | None = None) -> dict:
        if tool not in V2["tools"]:
            return super().run(tool, args)
        shown, params = normalize(tool, args or {}, self.today)
        cypher = "\n".join(V2["tools"][tool]["cypher"])
        rows = [v1._plain(dict(r)) for r in self.conn.execute(cypher, params).fetchall()]
        return shape_result(tool, shown, rows)

    def check_list(self, ndcs, on_date=None, event=None, plant=None):
        return self.run("check_list", {"ndcs": ndcs, "on_date": on_date, "event": event, "plant": plant})

    def store_summary(self, measure, on_date=None, limit=10):
        return self.run("store_summary", {"measure": measure, "on_date": on_date, "limit": limit})

    def drug_labelers(self, drug, on_date=None, limit=50):
        return self.run("drug_labelers", {"drug": drug, "on_date": on_date, "limit": limit})

    def lookup_product(self, text, on_date=None, limit=10):
        return self.run("lookup_product", {"text": text, "on_date": on_date, "limit": limit})


_PARAM = {
    "text": {"type": "string", "description": "Words to search for: an NDC in any common form, a product, generic or labeler name, a labeler DUNS, or a drug id."},
    "date": {"type": "string", "description": "ISO date, for example 2024-09-26."},
    "event": {"type": "string", "description": "Event id, for example helene-2024."},
    "duns": {"type": "string", "description": "A plant's 9-digit DUNS, for example 059140764."},
    "limit": {"type": "integer", "description": "Most rows to return."},
}


def _param_schema(name: str, p: dict) -> dict:
    kind = p["kind"]
    if kind == "ndc_list":
        return {"type": "array", "items": {"type": "string"}, "maxItems": p["max"],
                "description": f"Product NDCs, up to {p['max']}, in any common form, for example [\"0942-0641\", \"0338-0049\"]."}
    if kind == "choice":
        return {"type": "string", "enum": list(p["choices"]), "description": "Which count to return."}
    if kind == "drug":
        return dict(_PARAM["text"])
    out = dict(_PARAM[kind])
    if name == "drug":
        out["description"] = "A drug id, for example HEPARIN|INJ, or part of an ingredient name, for example heparin."
    d = p.get("default")
    if kind == "date":
        out["description"] += " Default: today." if d == "today" else " Default: the event's date if an event is given, else today."
    if kind == "limit":
        out["maximum"] = p["max"]
        out["description"] += f" Default: {p['default']}, at most {p['max']}."
    return out


def agent_specs() -> list[dict]:
    """The v2 tools' schemas as [{"name", "description", "parameters"}]."""
    out = []
    for name in V2_TOOLS_ORDER:
        t = V2["tools"][name]
        props = {pname: _param_schema(pname, p) for pname, p in t["params"].items()}
        req = [pname for pname, p in t["params"].items() if p.get("required")]
        out.append({"name": name, "description": t["description"],
                    "parameters": {"type": "object", "properties": props, "required": req}})
    return out


V2_TOOLS_ORDER = [n for n in V2["tools"]]  # the file's order: check_list, store_summary, drug_labelers, lookup_product
assert sorted(V2_TOOLS_ORDER) == V2_TOOLS
