"""The agent loop: one question, one toolset, one model, a tool budget, a structured final answer.

The model ends by calling `submit_answer`. Every step is written to a tape (see tape.py).
The loop never computes a verdict itself: verdicts come from the tools, the model only reports them.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time

from .providers import CALL_CONTEXT, ModelSpec, ProviderError, backoff_wait_s, cost_usd, open_session

VERDICTS = ["SAME_PLANT", "SAME_REGISTRANT", "NO_SHARED_SOURCE", "UNKNOWN", "NOT_APPLICABLE"]

SUBMIT_TOOL = {
    "name": "submit_answer",
    "description": ("Submit your final answer and stop. Call this exactly once, after you have the evidence. "
                    "Fill the field the question asks for. If the data cannot answer the question, leave the answer "
                    "fields empty and explain why in unknown_reason."),
    "parameters": {
        "type": "object",
        "properties": {
            "answer": {"type": "string", "description": "Your answer in one or two plain sentences."},
            "verdict": {"type": "string", "enum": VERDICTS,
                        "description": "For a backup check: the verdict. Otherwise NOT_APPLICABLE."},
            "keys": {"type": "array", "items": {"type": "string"},
                     "description": "The answer as identifiers when the question asks for them (NDCs, DUNS numbers). Empty list otherwise."},
            "count": {"type": "integer", "description": "The number, when the question asks for a number. -1 otherwise."},
            "cited_keys": {"type": "array", "items": {"type": "string"},
                           "description": "Identifiers (NDCs, DUNS numbers) from your tool results that support the answer."},
            "unknown_reason": {"type": "string",
                               "description": "Empty if you answered. If the data cannot answer, the reason in one sentence."},
        },
        "required": ["answer", "verdict", "keys", "count", "cited_keys", "unknown_reason"],
    },
}

TRUNCATE = 5000     # characters of each tool result the model sees, the same for every arm


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _norm_answer(a: dict) -> dict:
    def strs(x):
        if isinstance(x, str):
            x = [x]
        return [str(v).strip() for v in (x or []) if str(v).strip()]
    count = a.get("count")
    try:
        count = int(count) if count is not None and str(count).strip() != "" else -1
    except (TypeError, ValueError):
        count = -1
    v = str(a.get("verdict") or "NOT_APPLICABLE").strip().upper()
    return {"answer": str(a.get("answer") or "").strip(), "verdict": v, "keys": strs(a.get("keys")),
            "count": count, "cited_keys": strs(a.get("cited_keys")),
            "unknown_reason": str(a.get("unknown_reason") or "").strip()}


def run_agent(question: str, toolset, spec: ModelSpec, system: str, *, tool_budget: int = 10,
              wall_limit_s: float = 300.0, max_turns: int | None = None, meta: dict | None = None) -> dict:
    """Run one question. Returns a tape dict (see tape.py for the fields)."""
    tools = list(toolset.schemas()) + [SUBMIT_TOOL]
    max_turns = max_turns or tool_budget + 4
    tape = {
        "tape_version": 1,
        "question": question,
        "arm": toolset.arm,
        "toolset": toolset.describe(),
        "model": {"provider": spec.provider, "model": spec.model, "options": spec.options},
        "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "system_sha256": sha256_text(system),
        "tools_sha256": sha256_text(json.dumps(tools, sort_keys=True)),
        "tool_budget": tool_budget,
        "steps": [],
        "final": None,
        "outcome": None,         # answered | capped_budget | capped_time | capped_turns | no_submit | error
        "usage": {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0},
        "tool_calls": 0,
        "tool_errors": 0,
        **(meta or {}),
    }
    for k in ("run_id", "arm", "qid"):
        setattr(CALL_CONTEXT, k, (meta or {}).get(k, ""))
    CALL_CONTEXT.run = (meta or {}).get("run", 1)     # runs after the first are new samples, not cache replays
    t0 = time.monotonic()
    w0 = backoff_wait_s()          # provider backoff sleeps are not the agent's time
    try:
        sess = open_session(spec, system, question, tools)
    except ProviderError as e:
        tape["outcome"], tape["error"] = "error", str(e)
        return tape
    nudged = False
    for turn_no in range(max_turns):
        if time.monotonic() - t0 - (backoff_wait_s() - w0) > wall_limit_s:
            tape["outcome"] = "capped_time"
            break
        try:
            turn = sess.step()
        except ProviderError as e:
            # provider_limit: a request above the provider's per-request cap. It is a finished, failed run
            # (saved and scored), unlike a plain error, which is retried on the next invocation.
            tape["outcome"] = "provider_limit" if str(e).startswith("provider_limit") else "error"
            tape["error"] = str(e)
            break
        for k in tape["usage"]:
            tape["usage"][k] += turn.usage.get(k, 0) or 0
        tape["steps"].append({"type": "model", "turn": turn_no, "text": turn.text, "usage": turn.usage,
                              "stop": turn.stop, "latency_s": round(turn.latency_s, 2),
                              "calls": [{"id": c.id, "name": c.name, "args": c.args} for c in turn.tool_calls]})
        if not turn.tool_calls:
            if nudged:
                tape["outcome"] = "no_submit"
                tape["final"] = _norm_answer({"answer": turn.text})
                break
            nudged = True
            sess.add_user("Call submit_answer now with your final answer.")
            continue
        results = []
        submitted = None
        for call in turn.tool_calls:
            if call.name == "submit_answer":
                submitted = _norm_answer(call.args)
                results.append((call, json.dumps({"ok": True})))
                continue
            if tape["tool_calls"] >= tool_budget:
                content = json.dumps({"error": "tool budget used up; call submit_answer now"})
                tape["steps"].append({"type": "tool", "turn": turn_no, "tool": call.name, "args_raw": call.args,
                                      "refused": "budget"})
                results.append((call, content))
                continue
            tape["tool_calls"] += 1
            ts = time.monotonic()
            try:
                res = toolset.call(call.name, call.args)
            except Exception as e:      # a tool bug must not kill the run; it is recorded as an error
                res = {"tool": call.name, "error": f"{type(e).__name__}: {e}", "rows": []}
            ms = round((time.monotonic() - ts) * 1000, 1)
            if res.get("error"):
                tape["tool_errors"] += 1
            shown = json.dumps(res, sort_keys=True, default=str)
            truncated = len(shown) > TRUNCATE
            if truncated:
                shown = shown[:TRUNCATE] + " ...[truncated]"
            tape["steps"].append({"type": "tool", "turn": turn_no, "tool": call.name, "args_raw": call.args,
                                  "result": res, "ms": ms, "truncated_for_model": truncated})
            results.append((call, shown))
        sess.add_tool_results(results)
        if submitted is not None:
            tape["final"] = submitted
            tape["outcome"] = "answered"
            break
    else:
        tape["outcome"] = "capped_budget" if tape["tool_calls"] >= tool_budget else "capped_turns"
    tape["wall_s"] = round(time.monotonic() - t0, 2)
    tape["backoff_wait_s"] = round(backoff_wait_s() - w0, 2)
    tape["cost_usd"] = cost_usd(spec.model, tape["usage"])
    return tape
