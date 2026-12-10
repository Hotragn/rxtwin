"""Typed tools over a Relate store. Every tool's Cypher lives in templates.json.

The browser runner (web/wasm/tools.js) implements the same normalization and hashing,
and tests/wasm checks that both give the same rows_sha256.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path

import relate

TEMPLATES_PATH = Path(__file__).with_name("templates.json")
DEFAULT_STORE = Path(__file__).resolve().parent.parent / "store" / "rxtwin.rl"
SPEC = json.loads(TEMPLATES_PATH.read_text())


class ToolInputError(ValueError):
    """A tool argument is missing or malformed."""


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def rows_sha256(rows) -> str:
    return hashlib.sha256(canonical_json(rows).encode("utf-8")).hexdigest()


def template_id(name: str) -> str:
    text = "\n".join(SPEC["tools"][name]["cypher"])
    return f"{name}@{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}"


def ndc_candidates(text: str) -> list[str]:
    """Product NDCs in openFDA form that the input could mean, most likely first."""
    s = re.sub(r"\s+", "", str(text)).upper()
    out: list[str] = []

    def add(labeler: str, product: str) -> None:
        ndc = f"{labeler}-{product}"
        if ndc not in out:
            out.append(ndc)

    def variants(labeler: str, product: str) -> None:
        add(labeler, product)
        if len(labeler) == 5 and labeler[0] == "0":
            add(labeler[1:], product)
        if len(product) == 4 and product[0] == "0":
            add(labeler, product[1:])

    m = re.fullmatch(r"(\d{4,5})-(\d{3,4})(?:-\d{1,2})?", s)
    if m:
        variants(m.group(1), m.group(2))
    elif re.fullmatch(r"\d{8,11}", s):
        if len(s) == 11:
            variants(s[:5], s[5:9])
        elif len(s) == 10:
            add(s[:4], s[4:8])
            add(s[:5], s[5:8])
            add(s[:5], s[5:9])
        elif len(s) == 9:
            variants(s[:5], s[5:9])
        else:
            add(s[:4], s[4:8])
            add(s[:5], s[5:8])
    if s and s not in out:
        out.append(s)
    return out


def _date(value, default, today: str):
    if value is None or str(value).strip() == "":
        return today if default == "today" else None
    text = str(value).strip()
    if text.lower() == "today":
        return today
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            raise ValueError(text)
        return datetime.date.fromisoformat(text).isoformat()
    except ValueError as e:
        raise ToolInputError(f'date must be YYYY-MM-DD, got "{value}"') from e


def _required_text(value, name: str) -> str:
    if value is None or not str(value).strip():
        raise ToolInputError(f"{name} is required")
    return str(value).strip()


def normalize(tool: str, args: dict, today: str | None = None) -> tuple[dict, dict]:
    """Return (normalized args shown to the caller, parameters bound to the template)."""
    spec = SPEC["tools"].get(tool) or SPEC["aliases"].get(tool)
    if spec is None:
        raise ToolInputError(f'unknown tool "{tool}"')
    today = today or datetime.date.today().isoformat()
    args = dict(args or {})
    unknown = set(args) - set(spec["params"])
    if unknown:
        raise ToolInputError(f"unknown argument(s) for {tool}: {', '.join(sorted(unknown))}")
    shown: dict = {}
    params: dict = {"today": today}
    for name, p in spec["params"].items():
        value = args.get(name)
        kind = p["kind"]
        if p.get("required") and (value is None or (isinstance(value, str) and not value.strip())):
            raise ToolInputError(f"{name} is required")
        if kind == "text":
            text = _required_text(value, name).upper()
            shown[name] = text
            params[name] = text
            params["ndcs"] = ndc_candidates(text)
        elif kind in ("ndc", "ndc_text"):
            text = re.sub(r"\s+", "", _required_text(value, name)).upper()
            shown[name] = text
            params[name] = ndc_candidates(text)
        elif kind == "date":
            shown[name] = params[name] = _date(value, p.get("default"), today)
        elif kind == "event":
            ev = str(value).strip().lower() if value is not None and str(value).strip() else None
            shown[name] = params[name] = ev
        elif kind == "limit":
            raw = p["default"] if value is None else value
            if isinstance(raw, bool) or not (isinstance(raw, int) or (isinstance(raw, str) and re.fullmatch(r"\s*\d+\s*", raw))):
                raise ToolInputError(f"{name} must be a whole number")
            n = int(raw)
            n = max(1, min(n, p["max"]))
            shown[name] = params[name] = n
        elif kind == "duns_or_name":
            text = _required_text(value, name)
            digits = re.sub(r"[\s-]", "", text)
            digits = digits[1:] if re.fullmatch(r"[Ss]\d+", digits) else digits
            if re.fullmatch(r"\d{1,9}", digits):
                duns = digits.zfill(9)
                shown[name] = duns
                params["duns"], params["name"] = duns, None
            else:
                shown[name] = text.upper()
                params["duns"], params["name"] = None, text.upper()
        elif kind == "pairs":
            if not isinstance(value, list) or not value:
                raise ToolInputError("pairs must be a non-empty list of {current, candidate}")
            if len(value) > p["max"]:
                raise ToolInputError(f"at most {p['max']} pairs")
            pairs, shown_pairs = [], []
            for i, pair in enumerate(value):
                if isinstance(pair, dict):
                    cur, cand = pair.get("current"), pair.get("candidate")
                elif isinstance(pair, (list, tuple)) and len(pair) == 2:
                    cur, cand = pair
                else:
                    raise ToolInputError(f"pair {i} must be {{current, candidate}} or [current, candidate]")
                cur = _required_text(cur, f"pairs[{i}].current")
                cand = _required_text(cand, f"pairs[{i}].candidate")
                pairs.append({"current": ndc_candidates(cur), "candidate": ndc_candidates(cand),
                              "current_input": cur, "candidate_input": cand})
                shown_pairs.append({"current": cur, "candidate": cand})
            shown[name] = shown_pairs
            params[name] = pairs
        else:
            raise AssertionError(f"unknown parameter kind {kind}")
    return shown, params


def _resolve_alias(tool: str, shown: dict, params: dict) -> tuple[str, dict]:
    alias = SPEC["aliases"].get(tool)
    if alias is None:
        return tool, params
    target = SPEC["tools"][alias["of"]]
    bound = {"today": params["today"]}
    pairs = []
    for cur, cand in alias["pairs"]:
        pairs.append({"current": params[cur], "candidate": params[cand],
                      "current_input": shown[cur], "candidate_input": shown[cand]})
    bound["pairs"] = pairs
    for name in target["params"]:
        if name != "pairs":
            bound[name] = params[name]
    return alias["of"], bound


def _plain(value):
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


def shape_result(tool: str, shown: dict, template: str, rows: list[dict]) -> dict:
    result = {"tool": tool, "args": shown, "template_id": template_id(template),
              "rows": rows, "rows_sha256": rows_sha256(rows)}
    verdicts = sorted({r["verdict"] for r in rows if "verdict" in r})
    if tool == "who_makes":
        status = rows[0]["status"] if rows else "NOT_FOUND"
        result["status"] = status
        result["note"] = SPEC["notes"].get(status, SPEC["notes"]["NOT_FOUND"])
    elif tool == "check_backup_list":
        result["verdicts"] = {str(r["pair"]): r["verdict"] for r in rows}
    elif len(verdicts) == 1:
        result["verdict"] = verdicts[0]
        result["note"] = SPEC.get("notes_by_tool", {}).get(tool, {}).get(verdicts[0]) or SPEC["notes"].get(verdicts[0], "")
    elif not rows and tool in ("label_history", "plant_exposure", "find_product", "outage_impact"):
        result["note"] = "No rows: nothing in the store matches."
    return result


class Tools:
    """Typed tools over one Relate store, opened read-only."""

    def __init__(self, store: str | Path | None = None, conn=None, today: str | None = None):
        self.store = str(store or DEFAULT_STORE)
        self.conn = conn if conn is not None else relate.connect(self.store, read_only=True)
        self.today = today

    def close(self):
        self.conn.close()

    def run(self, tool: str, args: dict | None = None) -> dict:
        shown, params = normalize(tool, args or {}, self.today)
        template, bound = _resolve_alias(tool, shown, params)
        cypher = "\n".join(SPEC["tools"][template]["cypher"])
        rows = [_plain(dict(r)) for r in self.conn.execute(cypher, bound).fetchall()]
        return shape_result(tool, shown, template, rows)

    def find_product(self, text, limit=10):
        return self.run("find_product", {"text": text, "limit": limit})

    def who_makes(self, ndc, on_date=None):
        return self.run("who_makes", {"ndc": ndc, "on_date": on_date})

    def check_backup(self, current_ndc, candidate_ndc, on_date=None):
        return self.run("check_backup", {"current_ndc": current_ndc, "candidate_ndc": candidate_ndc, "on_date": on_date})

    def check_backup_list(self, pairs, on_date=None):
        return self.run("check_backup_list", {"pairs": pairs, "on_date": on_date})

    def check_against_event(self, ndc, event, on_date=None):
        return self.run("check_against_event", {"ndc": ndc, "event": event, "on_date": on_date})

    def plant_exposure(self, plant, on_date=None):
        return self.run("plant_exposure", {"plant": plant, "on_date": on_date})

    def nearest_independent_source(self, ndc, on_date=None, avoid_event=None, limit=20):
        return self.run("nearest_independent_source", {"ndc": ndc, "on_date": on_date, "avoid_event": avoid_event, "limit": limit})

    def label_history(self, ndc):
        return self.run("label_history", {"ndc": ndc})

    def plants_you_cant_lose(self, on_date=None, limit=50, avoid_event=None):
        return self.run("plants_you_cant_lose", {"on_date": on_date, "limit": limit, "avoid_event": avoid_event})

    def outage_impact(self, event, on_date=None):
        return self.run("outage_impact", {"event": event, "on_date": on_date})


TOOL_NAMES = sorted(list(SPEC["tools"]) + list(SPEC["aliases"]))
