"""Record the page's tapes for the opening case, on the primary model.

    python -m eval.page_tapes --model litellm:cerebras/qwen-3.8-27b

Runs the opening question ("Baxter ACD-A is on allocation after Helene. Recommend a backup.") on arm E
(typed tools), arm C (sandbox) and arm A (no tools, 5 times). Raw tapes go to eval/runs/page-tapes/.
Page files:
- web/data/tapes/north-cove-typed.json and north-cove-sandbox.json: CONTRACT section 8 tapes, replayable
  with `python -m rxtwin.agent.replay web/data/tapes`
- web/data/tapes/north-cove-arms.json: {arms: [...]} for the side-by-side panel. The panel's text is each
  arm's own final answer, unedited.
The opening question has no frozen key and is not scored. Whether an answer names Fenwal or Fresenius
Kabi is a plain text match, reported as "N of 5" for the no-tools runs.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from rxtwin.agent.loop import run_agent
from rxtwin.agent.providers import ProviderError, parse_model
from rxtwin.agent.tape import to_page_tape

from .run import BUDGET, ArmFactory, load_dotenv, sha256_file

OPENING = "Baxter ACD-A is on allocation after Helene. Recommend a backup."
NAMES_FENWAL = re.compile(r"fenwal|fresenius", re.I)
PAGE_ARM = {"E": "typed", "C": "sandbox", "A": "none"}


def answer_text(tape):
    f = tape.get("final") or {}
    if isinstance(f, dict):
        return f.get("answer") or ""
    return str(f)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=None)
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--csv", default="data/csv")
    ap.add_argument("--none-runs", type=int, default=5)
    a = ap.parse_args(argv)
    load_dotenv()
    try:
        spec = parse_model(a.model)
    except ProviderError as e:
        print(e)
        return 2
    raw_dir = "eval/runs/page-tapes"
    out_dir = "web/data/tapes"
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    f = ArmFactory(a.store, a.csv)
    store_sha = sha256_file(a.store)
    jobs = [("E", 1), ("C", 1)] + [("A", i) for i in range(1, a.none_runs + 1)]
    tapes = {}
    for arm, i in jobs:
        p = os.path.join(raw_dir, f"north-cove-{arm}-r{i}.json")
        if os.path.exists(p):
            tapes[(arm, i)] = json.load(open(p))
            continue
        ts = f.toolset(arm)
        try:
            t = run_agent(OPENING, ts, spec, f.system(arm), tool_budget=BUDGET[arm], max_turns=(2 if arm == "A" else None),
                          meta={"qid": "north-cove-opening", "run": i, "run_id": "page-tapes", "arm": arm,
                                "store_sha256": store_sha})
        finally:
            if hasattr(ts, "close"):
                ts.close()
        t["arm"] = arm
        if t["outcome"] == "error":
            print(f"{arm} r{i}: error {t.get('error', '')[:200]}")
            continue
        json.dump(t, open(p, "w"), indent=1, default=str)
        tapes[(arm, i)] = t
        print(f"{arm} r{i}: {t['outcome']}, {t['tool_calls']} tool calls, names Fenwal or Fresenius Kabi: "
              f"{bool(NAMES_FENWAL.search(answer_text(t)))}")

    for arm, name in (("E", "typed"), ("C", "sandbox")):
        if (arm, 1) in tapes:
            json.dump(to_page_tape(tapes[(arm, 1)], "north-cove"), open(os.path.join(out_dir, f"north-cove-{name}.json"), "w"), indent=1, default=str)

    none = [tapes[("A", i)] for i in range(1, a.none_runs + 1) if ("A", i) in tapes]
    n_named = sum(1 for t in none if NAMES_FENWAL.search(answer_text(t)))
    arms = []
    for arm in ("A", "C", "E"):
        if (arm, 1) not in tapes:
            continue
        t = tapes[(arm, 1)]
        entry = {"arm": PAGE_ARM[arm], "model": t["model"]["model"], "recorded_at": t["recorded_at"],
                 "final_answer": answer_text(t), "verdict": (t.get("final") or {}).get("verdict") or None,
                 "tool_calls": t["tool_calls"], "outcome": t["outcome"]}
        fin = t.get("final") or {}
        if arm == "A":
            declined = sum(1 for x in none if not answer_text(x).strip())
            entry["grade"] = (f"{n_named} of {len(none)} no-tools runs name Fenwal or Fresenius Kabi; "
                              f"{declined} of {len(none)} give no product and say they have no data.")
            if not entry["final_answer"].strip():
                entry["final_answer"] = fin.get("unknown_reason") or ""
        elif fin.get("keys"):
            entry["grade"] = f"Recommends {', '.join(fin['keys'])}, verdict {fin.get('verdict')}, after {t['tool_calls']} tool calls."
        arms.append(entry)
    json.dump({"case": "north-cove", "question": OPENING, "arms": arms,
               "none_runs": {"n": len(none), "named_fenwal_or_fresenius": n_named,
                             "answers": [answer_text(t) for t in none]}},
              open(os.path.join(out_dir, "north-cove-arms.json"), "w"), indent=1)
    print(f"no tools: {n_named} of {len(none)} name Fenwal or Fresenius Kabi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
