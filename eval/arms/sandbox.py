"""Arm C: a Python sandbox with pandas and DuckDB over the same rows as the Relate store.

The worker is a separate Python process started with `unshare -rn` (no network) and `python -I`.
It keeps its variables between calls (a persistent session per question), and each call has a time limit.
Only printed output comes back. The result has the same outer shape as the graph tools:
{tool, args, rows: [stdout], rows_sha256, error?}, so tapes and replay treat every arm the same way.
"""
from __future__ import annotations

import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import threading

from rxtwin.agent.toolsets import rows_sha256

WORKER = r'''
import sys, io, json, pickle, traceback, contextlib
proto = sys.stdout
sys.stdout = io.StringIO()
import pandas as pd, duckdb
tables = pickle.load(open(sys.argv[1], "rb"))
g = {"pd": pd, "duckdb": duckdb, "__name__": "__sandbox__"}
for name, df in tables.items():
    g[name] = df
    duckdb.register(name, df)
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 80)
proto.write(json.dumps({"ready": True}) + "\n"); proto.flush()
LIMIT = 20000
for line in sys.stdin:
    code = json.loads(line)["code"]
    buf = io.StringIO()
    err = None
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            try:
                val = eval(compile(code, "<cell>", "eval"), g)
                if val is not None:
                    print(repr(val) if not hasattr(val, "to_string") else val.to_string(max_rows=200))
            except SyntaxError:
                exec(compile(code, "<cell>", "exec"), g)
        except BaseException:
            err = traceback.format_exc(limit=3)
    out = buf.getvalue()
    if len(out) > LIMIT:
        out = out[:LIMIT] + "\n...[output cut at %d characters]" % LIMIT
    proto.write(json.dumps({"stdout": out, "error": err}) + "\n"); proto.flush()
'''

SPEC = {
    "name": "run_python",
    "description": ("Run Python code in your sandbox. pandas (pd) and duckdb are imported; the tables are loaded as "
                    "DataFrames and as DuckDB tables. Variables persist between calls. Returns what the code prints "
                    "(and the value of a final bare expression)."),
    "parameters": {"type": "object", "properties": {
        "code": {"type": "string", "description": "Python code to run."}}, "required": ["code"]},
}


class SandboxToolset:
    arm = "C"

    def __init__(self, tables: dict, call_timeout_s: float = 30.0, network_off: bool = True):
        self.dir = tempfile.mkdtemp(prefix="rxtwin_sandbox_")
        self.pkl = os.path.join(self.dir, "tables.pkl")
        with open(self.pkl, "wb") as f:
            pickle.dump(tables, f)
        with open(os.path.join(self.dir, "worker.py"), "w") as f:
            f.write(WORKER)
        self.timeout = call_timeout_s
        self.network_off = network_off and shutil.which("unshare") is not None
        self.proc = None
        self.lock = threading.Lock()

    # one worker per question: reset() is called by the runner before each question
    def reset(self):
        self._kill()
        cmd = [sys.executable, "-I", os.path.join(self.dir, "worker.py"), self.pkl]
        if self.network_off:
            cmd = ["unshare", "-rn"] + cmd
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, cwd=self.dir, bufsize=1)
        ready = self.proc.stdout.readline()
        if '"ready"' not in ready:
            raise RuntimeError("sandbox worker did not start")

    def _kill(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
        self.proc = None

    def schemas(self):
        return [SPEC]

    def describe(self):
        return {"kind": "python-sandbox", "tools": ["run_python"], "network": "off (unshare -rn)" if self.network_off else "on",
                "call_timeout_s": self.timeout}

    def call(self, name, args):
        code = str((args or {}).get("code", ""))
        a = {"code": code}
        if name != "run_python":
            return {"tool": name, "args": args, "error": f"unknown tool {name}", "rows": []}
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                self.reset()
            out = {}

            def work():
                self.proc.stdin.write(json.dumps({"code": code}) + "\n")
                self.proc.stdin.flush()
                out["line"] = self.proc.stdout.readline()

            th = threading.Thread(target=work, daemon=True)
            th.start()
            th.join(self.timeout)
            if th.is_alive() or not out.get("line"):
                self._kill()
                return {"tool": name, "args": a, "rows": [], "error": f"timed out after {self.timeout:.0f} s; the session was restarted and its variables are gone"}
            d = json.loads(out["line"])
        res = {"tool": name, "args": a, "rows": [d["stdout"]], "rows_sha256": rows_sha256([d["stdout"]])}
        if d.get("error"):
            res["error"] = d["error"]
        return res

    def close(self):
        self._kill()
        shutil.rmtree(self.dir, ignore_errors=True)
