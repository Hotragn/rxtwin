"""Markdown rows for docs/qa_report.md from an adversarial sweep (adversarial.py's JSON).

    python tests/e2e/adv_report.py <adv.json>

One row per case: what was tried, what came back (the Python answer, and any surface that differs),
pass or fail, and the owner of a failure. Owners: the engine, CLI, API and MCP are relate's; a
difference only in the page's engine is relate's too (web/wasm/tools.js).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_adversarial import comparable  # noqa: E402


def said(a: dict) -> str:
    if a.get("refused"):
        return f"refused as `{a.get('query_type')}`: {str(a.get('reason') or '')[:90]}"
    if a.get("error") and not a.get("n_rows"):
        msg = str(a["error"]).splitlines()[0]
        return f"error: \"{msg[:110]}\""
    v = f"`{a['verdict']}`, " if a.get("verdict") else ""
    note = f" \"{a['note'][:90]}\"" if a.get("note") else ""
    return f"{v}{a.get('n_rows')} rows, `{(a.get('rows_sha256') or '')[:10]}...`{note}"


def rows(d: dict) -> list[str]:
    S = d["surfaces"]
    out = []
    for c in d["cases"]:
        seen = {s: comparable(S[s][c["id"]]) for s in S if c["id"] in S[s]}
        fails = []
        if len(set(seen.values())) > 1:
            base = seen.get("py")
            fails.append("differs on " + ", ".join(s for s, v in seen.items() if v != base))
        if any(S[s][c["id"]].get("traceback") or int(S[s][c["id"]].get("status", 200)) >= 500 for s in seen):
            fails.append("traceback or 5xx")
        if c.get("equal"):
            p, o = S["py"][c["id"]], S["py"][c["equal"]]
            if not (p.get("core_sha") and p.get("core_sha") == o.get("core_sha")) and seen["py"] != comparable(o):
                fails.append(f"not the same answer as `{c['equal']}`")
        got = seen.get("py", ("",))
        exp = c["expect"].split("|")
        if not c.get("equal") and exp != ["clean"]:
            kinds = {"refused": got[0] == "refused", "error": got[0] == "error", "timeout": got[0] == "timeout",
                     "read": got[0] == "rows", "same": got[0] == "rows"}
            if not any(kinds.get(e, got[0] == "rows" and len(got) > 1 and got[1] == e) for e in exp):
                fails.append("expected " + c['expect'].replace('|', ' or '))
        what = c["what"] if c["kind"] == "cypher" else f"{c['what']} (`{c['tool']}`)"
        answer = said(S["py"][c["id"]])
        diff = "; ".join(f"{s}: {said(S[s][c['id']])}" for s, v in seen.items() if s != "py" and v != seen.get("py"))
        status = "fail: " + "; ".join(fails) if fails else f"pass on {len(seen)} surfaces"
        owner = "relate" if fails else ""
        cell = (answer + (f" | other surfaces: {diff}" if diff else "")).replace("|", "/")
        out.append(f"| {c['id']} | {what} | {cell} | {status} | {owner} |")
    return out


if __name__ == "__main__":
    d = json.loads(Path(sys.argv[1]).read_text())
    print(f"Surfaces: {', '.join(d['surfaces'])}. Store sha256 unchanged: {d['store_sha256_before'] == d['store_sha256_after']}. Run {d['started']} to {d['finished']}.\n")
    print("| Case | What was tried | What came back | Result | Owner |\n|---|---|---|---|---|")
    print("\n".join(rows(d)))
