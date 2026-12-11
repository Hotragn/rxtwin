"""`make bench`: how fast each RxTwin tool answers, and how big the store is, on this machine.

Every tool runs with fixed, realistic arguments (the page's presets) in three engines: Python through relate-db
(Tools.run: normalize, query, rows, hash), the native relate CLI (a new process per run, so its times include
start-up and opening the store), and Relate WASM in headless Chrome through web/wasm/rxtwin.js (worker round trip
included). Each gets 5 untimed warm-up runs and then 50 timed runs; we report p50 and p95 (nearest rank). The three
engines must return the same rows_sha256 for each call, or the run fails. It also records the store size, node and
edge counts, cold start to the first answer (Python and CLI), the browser's load time to the first answer, the
sizes the browser downloads, and the machine. The result goes under "relate" in web/data/metrics.json.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import platform
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import templates_v2
from .rerun import bound_params, relate_command
from .tools import DEFAULT_STORE, SPEC, Tools, rows_sha256

ROOT = Path(__file__).resolve().parents[1]
TODAY = "2026-12-10"
LIST = ["0942-0641", "0338-0049", "0409-4888", "63323-047", "0264-9587", "25021-826", "0942-9001", "0002-1200",
        "0338-0017", "0409-1966", "63323-262", "99999-9999"]
CALLS = [
    ("find_product", {"text": "heparin"}),
    ("who_makes", {"ndc": "0942-0641", "on_date": "2024-09-26"}),
    ("check_backup", {"current_ndc": "0942-0641", "candidate_ndc": "0338-0049", "on_date": "2024-09-26"}),
    ("check_backup_list", {"pairs": [["0942-0641", "0338-0049"], ["0409-4888", "63323-047"], ["0264-9587", "0338-0017"]],
                           "on_date": "2024-09-26"}),
    ("check_against_event", {"ndc": "0942-0641", "event": "helene-2024"}),
    ("plant_exposure", {"plant": "093132819", "on_date": "2023-07-19"}),
    ("nearest_independent_source", {"ndc": "0942-0641", "avoid_event": "helene-2024"}),
    ("label_history", {"ndc": "0942-0641"}),
    ("plants_you_cant_lose", {"on_date": "2024-09-26"}),
    ("outage_impact", {"event": "helene-2024"}),
    ("neighbours", {"key": "0942-0641", "on_date": "2025-11-26"}),
    ("check_list", {"ndcs": LIST, "event": "helene-2024"}),
    ("store_summary", {"measure": "top_plants"}),
    ("store_summary", {"measure": "products_naming_no_plant"}),
    ("drug_labelers", {"drug": "heparin"}),
    ("lookup_product", {"text": "0942-0641"}),
    ("shared_plant_scale", {}),
]


def pct(values: list[float], q: float) -> float:
    """Nearest-rank percentile."""
    s = sorted(values)
    return s[max(0, math.ceil(q * len(s)) - 1)]


def summary(ms: list[float]) -> dict:
    return {"p50_ms": round(statistics.median(ms), 2), "p95_ms": round(pct(ms, 0.95), 2), "runs": len(ms)}


def machine() -> dict:
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.processor()) if Path("/proc/cpuinfo").exists() else platform.processor()
    mem = next((int(line.split()[1]) // 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemTotal")), None) if Path("/proc/meminfo").exists() else None
    relate = subprocess.run(["relate", "--version"], capture_output=True, text=True).stdout.strip().splitlines()[0]
    return {"cpu": cpu, "cores": os.cpu_count(), "ram_mb": mem, "os": platform.platform(), "python": platform.python_version(),
            "relate_cli": relate, "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def bench_python(tools: Tools, calls, warmup: int, runs: int) -> list[dict]:
    out = []
    for name, args in calls:
        for _ in range(warmup):
            r = tools.run(name, args)
        ms = []
        for _ in range(runs):
            t = time.perf_counter()
            r = tools.run(name, args)
            ms.append((time.perf_counter() - t) * 1000)
        out.append({"tool": name, "rows": len(r["rows"]), "rows_sha256": r["rows_sha256"], **summary(ms)})
    return out


def bench_cli(store: Path, calls, warmup: int, runs: int) -> list[dict]:
    out = []
    for name, args in calls:
        target, params = bound_params(name, args, TODAY)
        cmd = shlex.split(relate_command("\n".join(SPEC["tools"][target]["cypher"]), params, str(store)))
        wall, engine = [], []
        for i in range(warmup + runs):
            t = time.perf_counter()
            p = subprocess.run(cmd, capture_output=True, text=True, check=True)
            w = (time.perf_counter() - t) * 1000
            body = json.loads(p.stdout)
            if i >= warmup:
                wall.append(w)
                engine.append(body["timings"]["elapsed_ms"])
        out.append({"tool": name, "rows": len(body["data"]), "rows_sha256": rows_sha256(body["data"]),
                    "process": summary(wall), "engine": summary(engine)})
    return out


def bench_wasm(calls, warmup: int, runs: int) -> dict | None:
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None or not (ROOT / "tests" / "wasm" / "node_modules" / "puppeteer-core").exists():
        return None
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "calls.json"
        path.write_text(json.dumps([{"tool": n, "args": a} for n, a in calls]))
        p = subprocess.run(["node", str(ROOT / "tests" / "wasm" / "bench.mjs"), str(path), str(warmup), str(runs), TODAY],
                           capture_output=True, text=True, timeout=3600, env={**os.environ, "CHROME": chrome})
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-2000:])
    raw = json.loads(p.stdout)
    raw["calls"] = [{"tool": c["tool"], "rows": c["rows"], "rows_sha256": c["rows_sha256"], **summary(c["ms"])} for c in raw["calls"]]
    return raw


def cold_start(store: Path, n: int = 5) -> dict:
    """Process start to the first answer (who_makes for 0942-0641), in a new process each time."""
    py = [sys.executable, "-c", f"from rxtwin.tools import Tools; Tools({str(store)!r}).who_makes('0942-0641')"]
    target, params = bound_params("who_makes", {"ndc": "0942-0641"}, TODAY)
    cli = shlex.split(relate_command("\n".join(SPEC["tools"][target]["cypher"]), params, str(store)))
    res = {}
    for name, cmd in (("python", py), ("cli", cli)):
        ms = []
        for _ in range(n):
            t = time.perf_counter()
            subprocess.run(cmd, capture_output=True, check=True, cwd=ROOT)
            ms.append((time.perf_counter() - t) * 1000)
        res[name] = {"median_ms": round(statistics.median(ms), 1), "runs": n}
    return res


def sizes(store: Path) -> dict:
    def wire(p: Path) -> dict:
        b = p.read_bytes()
        return {"bytes": len(b), "gzip_bytes": len(gzip.compress(b, 9))}
    graph = json.loads((ROOT / "web" / "data" / "graph.json").read_text())
    return {"store_bytes": store.stat().st_size, "nodes": graph["counts"]["nodes"], "relationships": graph["counts"]["relationships"],
            "graph_json": wire(ROOT / "web" / "data" / "graph.json"),
            "relate_wasm": wire(ROOT / "web" / "wasm" / "vendor" / "relate-wasm" / "relate_bg.wasm")}


def run(store: Path, warmup: int, runs: int) -> dict:
    templates_v2.install()
    calls = [(n, a) for n, a in CALLS if n in SPEC["tools"] or n in SPEC["aliases"]]
    tools = Tools(store, today=TODAY)
    try:
        py = bench_python(tools, calls, warmup, runs)
    finally:
        tools.close()
    cli = bench_cli(store, calls, warmup, runs)
    wasm = bench_wasm(calls, warmup, runs)
    for i, (name, _) in enumerate(calls):
        hashes = {py[i]["rows_sha256"], cli[i]["rows_sha256"]} | ({wasm["calls"][i]["rows_sha256"]} if wasm else set())
        if len(hashes) != 1:
            raise RuntimeError(f"{name}: engines disagree: {hashes}")
    m = machine()
    if wasm:
        m["browser"] = wasm["browser_version"]
    return {"method": __doc__.strip().split("\n\n")[1].replace("\n", " "), "today": TODAY, "warmup": warmup, "runs": runs,
            "machine": m, "footprint": sizes(store), "cold_start": cold_start(store),
            "browser_load": wasm["load"] if wasm else None,
            "tools": [{"tool": name, "args": args, "rows": py[i]["rows"], "rows_sha256": py[i]["rows_sha256"],
                       "python": {k: py[i][k] for k in ("p50_ms", "p95_ms", "runs")},
                       "cli_process": cli[i]["process"], "cli_engine": cli[i]["engine"],
                       "wasm": {k: wasm["calls"][i][k] for k in ("p50_ms", "p95_ms", "runs")} if wasm else None}
                      for i, (name, args) in enumerate(calls)]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rxtwin.bench", description=__doc__.split("\n")[0])
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    ap.add_argument("--warmup", type=int, default=5)
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--out", default=str(ROOT / "web" / "data" / "metrics.json"), help="JSON file; the result goes under its 'relate' key")
    a = ap.parse_args(argv)
    res = run(Path(a.store), a.warmup, a.runs)
    out = Path(a.out)
    body = json.loads(out.read_text()) if out.exists() else {}
    body["relate"] = res
    out.write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n")
    w = max(len(t["tool"]) for t in res["tools"])
    print(f"{'tool'.ljust(w)}  rows  python p50/p95  cli process p50/p95  cli engine p50/p95  wasm p50/p95 (ms)")
    for t in res["tools"]:
        wz = f"{t['wasm']['p50_ms']}/{t['wasm']['p95_ms']}" if t["wasm"] else "skipped"
        print(f"{t['tool'].ljust(w)}  {t['rows']:>4}  {t['python']['p50_ms']}/{t['python']['p95_ms']}  "
              f"{t['cli_process']['p50_ms']}/{t['cli_process']['p95_ms']}  {t['cli_engine']['p50_ms']}/{t['cli_engine']['p95_ms']}  {wz}")
    print(json.dumps({k: res[k] for k in ("footprint", "cold_start", "browser_load", "machine")}, indent=1))
    print(f"wrote {out} (key 'relate'); every call gave the same rows_sha256 in each engine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
