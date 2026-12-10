"""Tapes: the record of one agent run, and the page's tape shape (CONTRACT section 8).

The loop writes a full tape (rxtwin.agent.loop.run_agent). `to_page_tape` turns it into the shape the
web page reads, `web/data/tapes/<case>-<arm>.json`:
  {case, arm, model, provider, recorded_at, question, store_sha256,
   steps: [{type: "user"|"assistant"|"tool_call", text?, tool?, args?, result?}], final_answer, ...}
Each tool_call step keeps the full tool result, `rows_sha256` included, so the page and
`python -m rxtwin.agent.replay` can re-run it and compare hashes.
"""
from __future__ import annotations


def to_page_tape(tape: dict, case: str, extra: dict | None = None) -> dict:
    steps = [{"type": "user", "text": tape["question"]}]
    for st in tape["steps"]:
        if st["type"] == "model":
            if st.get("text"):
                steps.append({"type": "assistant", "text": st["text"]})
        elif st["type"] == "tool" and "result" in st:
            r = st["result"]
            steps.append({"type": "tool_call", "tool": st["tool"], "args": r.get("args", st.get("args_raw")),
                          "result": r, "ms": st.get("ms")})
    out = {
        "case": case,
        "arm": tape["arm"],
        "model": tape["model"]["model"],
        "provider": tape["model"]["provider"],
        "recorded_at": tape["recorded_at"],
        "question": tape["question"],
        "store_sha256": tape.get("store_sha256"),
        "steps": steps,
        "final_answer": tape.get("final"),
        "outcome": tape.get("outcome"),
        "usage": tape.get("usage"),
        "tool_calls": tape.get("tool_calls"),
        "wall_s": tape.get("wall_s"),
        "system_sha256": tape.get("system_sha256"),
        "tools_sha256": tape.get("tools_sha256"),
    }
    if extra:
        out.update(extra)
    return out
