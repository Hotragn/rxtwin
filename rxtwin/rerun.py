"""The exact parameters a tool binds to its Cypher template, so anyone can rerun the same query.

rxtwin/tools.py is frozen with the eval, so this sits beside it and uses the same normalize and alias steps
as Tools.run. Every reply from the API and the browser carries them as `params`; with the reply's `cypher`
they give a command like

    relate query --database store/rxtwin.rl --read-only --json --max-rows 0 --param today='"2026-12-11"' ... '<cypher>'

whose rows hash to the reply's rows_sha256 (tests/test_rerun.py runs that command on the real store).
"""
from __future__ import annotations

import json
import shlex

from . import tools as _tools
from .tools import Tools, _plain, _resolve_alias

def bound_params(name: str, args: dict, today: str | None) -> tuple[str, dict]:
    """The template `name` runs and the parameters Tools.run binds to it."""
    shown, params = _tools.normalize(name, args or {}, today)  # looked up at call time: install() may wrap it
    target, bound = _resolve_alias(name, shown, params)
    return target, _plain(bound)

def run_with_params(tools: Tools, name: str, args: dict | None) -> dict:
    """Tools.run, plus `params`: the parameters bound to the template."""
    result = tools.run(name, args or {})
    result["params"] = bound_params(name, args or {}, tools.today)[1]
    return result

def relate_command(cypher: str, params: dict, store: str = "store/rxtwin.rl") -> str:
    """A shell command that runs `cypher` with `params` through the Relate CLI. Every value goes as JSON,
    so a date string stays a string."""
    # --max-rows 0: under an agent harness the CLI prints at most 100 rows unless told otherwise.
    parts = ["relate", "query", "--database", store, "--read-only", "--json", "--max-rows", "0"]
    for k, v in params.items():
        parts += ["--param", f"{k}={json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"]
    parts.append(cypher)
    return shlex.join(parts)
