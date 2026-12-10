"""Model pilot on the dev fixture (never the frozen set): do models call tools reliably?
Usage: python -m eval.dev.pilot STORE MODEL [MODEL ...]"""
import json, sys, time
from rxtwin.agent.providers import parse_model
from rxtwin.agent.loop import run_agent
import os
from rxtwin.agent.toolsets import RelateMCPToolset, TypedToolset
from eval.prompts import system_prompt, relate_cypher_guide

QS = [
    ("Is 68083-190 a safe backup for 54288-164 today? Give the backup verdict.", "verdict", "SAME_PLANT"),
    ("Is 0703-4239 a safe backup for 60505-6282 today? Give the backup verdict.", "verdict", "UNKNOWN"),
    ("Is 63323-172 a safe backup for 16729-295 today? Give the backup verdict.", "verdict", "NO_SHARED_SOURCE"),
    ("How many distinct labelers sell products of drug CARBOPLATIN|INJ? Put the number in count.", "count", 11),
    ("List the NDCs of all CARBOPLATIN|INJ products whose current label names the factory with DUNS 854377573. Put them in keys.", "keys",
     {"60505-6282", "69339-364", "69339-365", "69339-366", "69339-367", "82511-003", "82511-004", "82511-005", "82511-006"}),
]

def ok(final, kind, key):
    if not final: return False
    if kind == "verdict": return final["verdict"] == key
    if kind == "count": return final["count"] == key
    return set(final["keys"]) == key

store = sys.argv[1]
ARM = os.environ.get("ARM", "D")
ts = RelateMCPToolset(store) if ARM == "D" else TypedToolset(store)
system = system_prompt("D", cypher_guide=relate_cypher_guide("eval/assets/relate_skill_SKILL.md")) if ARM == "D" else system_prompt("E")
for m in sys.argv[2:]:
    spec = parse_model(m)
    tot = {"ok": 0, "cost": 0.0, "calls": 0, "s": 0.0, "err": 0}
    for q, kind, key in QS:
        tape = run_agent(q, ts, spec, system, tool_budget=10)
        good = ok(tape["final"], kind, key)
        tot["ok"] += good; tot["cost"] += tape.get("cost_usd") or 0; tot["calls"] += tape["tool_calls"]; tot["s"] += tape.get("wall_s", 0); tot["err"] += tape["tool_errors"]
        print(m, "|", good, tape["outcome"], "calls", tape["tool_calls"], "errs", tape["tool_errors"], "s", tape.get("wall_s"), "usage", tape["usage"],
              "|", json.dumps(tape["final"])[:200] if tape["final"] else tape.get("error", "")[:300], flush=True)
        json.dump(tape, open(f"/tmp/claude-1000/s/317450218082/scratchpad/pilot_{ARM}_{m.replace('/','_').replace(':','_')}_{QS.index((q,kind,key))}.json", "w"), default=str, indent=1)
    print("TOTAL", m, tot, flush=True)
ts.close()
