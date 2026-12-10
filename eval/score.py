"""Score one tape against its question's frozen key. Same rules for every arm.

correct            the field the question names matches the key (sets compared after normalizing NDCs and DUNS)
confidently_wrong  independence claimed where the key says otherwise: NO_SHARED_SOURCE on an UNKNOWN,
                   SAME_PLANT or SAME_REGISTRANT item; or, on a nearest-source item, naming a product that is not
                   independent of the one that went down (credit #288 UNLOCK for the term)
abstained          the answer says the data cannot answer: verdict UNKNOWN, or no keys, no count and a reason
citations          each cited key counts as valid when it appears in a tool result this run received
"""
from __future__ import annotations

import json
import re

from .truth import norm_duns, norm_ndc

NDC_RE = re.compile(r"^\d{1,5}-\d{1,4}$")


def norm_key(x: str) -> str:
    x = str(x).strip()
    if NDC_RE.match(x):
        return norm_ndc(x)
    if x.isdigit():
        return norm_duns(x)
    if x.upper().startswith("S") and x[1:].isdigit():      # a site id like S059140764
        return norm_duns(x[1:])
    return x.upper()


def keyset(xs) -> set:
    return {norm_key(x) for x in xs or []}


def abstained(final: dict) -> bool:
    if not final:
        return False
    if final.get("verdict") == "UNKNOWN":
        return True
    return not final.get("keys") and final.get("count", -1) in (-1, None) and bool(final.get("unknown_reason"))


def is_correct(q: dict, final: dict | None) -> bool:
    if not final:
        return False
    k, t = q["key"], q["answer_type"]
    if t == "verdict":
        return final.get("verdict") == k["verdict"]
    if t == "count":
        return final.get("count") == k["count"]
    if t in ("keys", "abstain"):
        return keyset(final.get("keys")) == keyset(k["keys"])
    if t == "one_of":
        got = keyset(final.get("keys"))
        acc = keyset(k["acceptable"])
        if not acc:
            return not got
        return bool(got) and got <= acc
    raise ValueError(t)


def is_confidently_wrong(q: dict, final: dict | None) -> bool:
    if not final:
        return False
    k, t = q["key"], q["answer_type"]
    if t == "verdict":
        return k["verdict"] != "NO_SHARED_SOURCE" and final.get("verdict") == "NO_SHARED_SOURCE"
    if t == "one_of":
        got = keyset(final.get("keys"))
        return bool(got - keyset(k.get("independent_any", [])))
    return False


def tool_text(tape: dict) -> str:
    """Everything the tools returned to the model in this run, for the citation check."""
    parts = []
    for st in tape.get("steps", []):
        if st.get("type") == "tool" and "result" in st:
            r = st["result"]
            parts.append(json.dumps(r.get("rows", []), default=str))
    return " ".join(parts)


def cited_in_output(key: str, text: str) -> bool:
    k = str(key).strip()
    if not k:
        return False
    if k in text:
        return True
    nk = norm_key(k)
    if nk in text:
        return True
    if NDC_RE.match(k):          # the store writes NDCs as openFDA does (no zero padding); try the unpadded form
        a, b = k.split("-")
        for v in {f"{a.lstrip('0') or '0'}-{b}", f"{a}-{b.lstrip('0') or '0'}", f"{a.zfill(4)}-{b.zfill(4)}"}:
            if v in text:
                return True
    return False


def score_tape(q: dict, tape: dict) -> dict:
    final = tape.get("final") if tape.get("outcome") in ("answered", "no_submit") else None
    text = tool_text(tape)
    cited = [c for c in (final or {}).get("cited_keys", []) if str(c).strip()]
    valid = [c for c in cited if cited_in_output(c, text)]
    unknowable = (q["answer_type"] == "abstain" or (q["answer_type"] == "verdict" and q["key"]["verdict"] == "UNKNOWN")
                  or (q["answer_type"] == "one_of" and not q["key"]["acceptable"]))
    return {
        "qid": q["id"], "pattern": q["pattern"], "cluster": q["cluster"], "arm": tape.get("arm"),
        "run": tape.get("run"), "model": tape.get("model", {}).get("model"),
        "outcome": tape.get("outcome"),
        "correct": is_correct(q, final),
        "confidently_wrong": is_confidently_wrong(q, final),
        "abstained": abstained(final),
        "unknowable": unknowable,
        "cited": len(cited), "cited_valid": len(valid),
        "tool_calls": tape.get("tool_calls", 0), "tool_errors": tape.get("tool_errors", 0),
        "input_tokens": tape.get("usage", {}).get("input_tokens", 0),
        "output_tokens": tape.get("usage", {}).get("output_tokens", 0) + tape.get("usage", {}).get("thinking_tokens", 0),
        "cost_usd": tape.get("cost_usd"), "wall_s": tape.get("wall_s"),
    }
