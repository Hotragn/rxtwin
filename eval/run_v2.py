"""Run the v2 eval: the v1 harness, plus arm E2 (the nine typed tools and the tools in rxtwin/templates_v2.json).

    python -m eval.run_v2 --sets eval/sets_v2 --set v2 --arms C,D,E2 --k 1 --model litellm:cerebras/qwen-3.8-27b \
        --run-id v2-cerebras-qwen3.8-27b-k1 --order-seed rxtwin-v2-order-2026-12-11 --workers 3

Everything else is eval/run.py unchanged: the same prompts for C and D, the same budgets (E2 gets E's 10 calls),
the same wall limit, scorer, cache, spend log and cost stop. eval/run.py is a v1 file and is imported, never edited.
"""
from __future__ import annotations

import os
import sys

from rxtwin.agent.toolsets import AGENT_TOOLS, TypedToolset, typed_specs

from . import run as v1
from .prompts import ACCESS, DATA_NOTES, SKELETON

TEMPLATES_V2 = "rxtwin/templates_v2.json"


def v2_tool_names():
    """The agent tools v2 adds, in the order rxtwin/tools_v2.agent_specs() gives them."""
    from rxtwin import tools_v2
    return [t["name"] for t in tools_v2.agent_specs() if t["name"] not in AGENT_TOOLS]


class E2Toolset(TypedToolset):
    """The nine v1 tools with their v1 schemas, plus the v2 tools.

    Contract with relate (so that no v1 file changes and v1's freeze --verify stays identical):
    rxtwin/tools_v2.py provides `Tools(store, today=None)` whose `run(name, args)` answers every v1 tool exactly as
    rxtwin.tools.Tools does plus the v2 tools, and `agent_specs()` returning the v2 tools' schemas as
    [{"name", "description", "parameters"}], the shape typed_specs() returns."""
    arm = "E2"

    def __init__(self, store, today=None):
        from rxtwin import tools_v2
        from rxtwin.tools import template_id
        self.store = store
        self.tools = tools_v2.Tools(store, today=today)
        extra = [t for t in tools_v2.agent_specs() if t["name"] not in AGENT_TOOLS]
        self.specs = typed_specs(AGENT_TOOLS) + extra
        self.names = set(AGENT_TOOLS) | {t["name"] for t in extra}
        self._tid = template_id

    def describe(self):
        return {"kind": "typed", "tools": sorted(self.names), "templates": "rxtwin/templates.json + rxtwin/templates_v2.json"}


def e2_access(names):
    """E's access paragraph, word for word, plus one sentence naming the added tools (pre-registered)."""
    return ACCESS["E"] + " You also have " + ", ".join(names) + "."


class ArmFactoryV2(v1.ArmFactory):
    def system(self, arm):
        if arm == "E2":
            return SKELETON.format(access=e2_access(v2_tool_names()), notes=DATA_NOTES)
        return super().system(arm)

    def toolset(self, arm):
        if arm == "E2":
            return E2Toolset(self.store)
        return super().toolset(arm)


def main(argv=None):
    if "E2" in " ".join(argv or sys.argv) and not (os.path.exists(TEMPLATES_V2) and os.path.exists("rxtwin/tools_v2.py")):
        print(f"Arm E2 needs {TEMPLATES_V2} and rxtwin/tools_v2.py, which are not there yet.")
        return 2
    v1.ArmFactory = ArmFactoryV2
    v1.BUDGET.setdefault("E2", v1.BUDGET["E"])
    return v1.main(argv)


if __name__ == "__main__":
    sys.exit(main())
