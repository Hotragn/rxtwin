"""DevOps and reliability metrics (team/briefs/metrics.md, section 3) into the "devops" block of web/data/metrics.json.

    python scripts/metrics_devops.py [--skip-fresh-clone] [--skip-dry-run]

It measures, on this machine (recorded next to every timing):
1. GitHub Actions: the last successful ci run on master (gh run view): tests passed and skipped, numbers checked,
   runtime, and its steps.
2. A fresh clone with a scratch HOME and a clean PATH: `make relate`, `make setup`, `make demo`, `make test`,
   each timed, with its result line.
3. Deterministic rebuild: store/build.sh twice from data/csv into a temp folder; the export's graph_sha256 of both
   builds, and the sha256 of both .rl files (they differ: Relate's file bytes are not deterministic, the graph is).
4. Static deployment: the Pages artifact packed as actions/upload-pages-artifact@v5 packs it (bytes, files), and the
   result of `make pages-dry-run` (the judge's minute with no backend).

Only the "devops" key of web/data/metrics.json is replaced; other owners' blocks are kept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv" / "bin" / "python")
OUT = ROOT / "web" / "data" / "metrics.json"


def sh(cmd, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def machine() -> dict:
    cpu = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor())
    mem_kb = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemTotal"))
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    os_name = next((l.split("=", 1)[1].strip().strip('"') for l in open("/etc/os-release") if l.startswith("PRETTY_NAME=")), platform.platform())
    relate = sh(["relate", "--version"]).stdout.splitlines()[0] if shutil.which("relate") else None
    return {"cpu": cpu, "cores": os.cpu_count(), "ram_gb": round(mem_kb / 1024 / 1024, 1), "os": os_name,
            "kernel": platform.release(), "python": platform.python_version(), "relate": relate,
            "chrome": sh([chrome, "--version"]).stdout.strip() if chrome else None,
            "node": sh(["node", "--version"]).stdout.strip() if shutil.which("node") else None}


def ci() -> dict:
    runs = json.loads(sh(["gh", "run", "list", "--workflow", "ci", "--branch", "master", "--status", "success", "-L", "1",
                          "--json", "databaseId,headSha,createdAt,updatedAt,displayTitle"]).stdout or "[]")
    if not runs:
        return {"error": "no successful ci run on master found"}
    r = runs[0]
    view = json.loads(sh(["gh", "run", "view", str(r["databaseId"]), "--json", "jobs,startedAt,updatedAt,url"]).stdout)
    log = sh(["gh", "run", "view", str(r["databaseId"]), "--log"]).stdout
    tests = re.findall(r"\s((?:\d+ (?:failed|passed)(?:, )?)+[^\n]*?) in ([\d.]+)s", log)
    numbers = re.findall(r"RESULT: (\d+) checked, (\d+) pending, (\d+) failed", log)
    job = view["jobs"][0]

    def secs(a, b):
        f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
        return round((f(b) - f(a)).total_seconds())
    counts = {}
    if tests:
        for n, word in re.findall(r"(\d+) (passed|failed|skipped|deselected|errors?)", tests[-1][0]):
            counts[word] = int(n)
    return {"run_id": r["databaseId"], "url": view["url"], "commit": r["headSha"][:7], "title": r["displayTitle"],
            "started": view["startedAt"], "job_seconds": secs(job["startedAt"], job["completedAt"]),
            "tests": counts, "pytest_seconds": float(tests[-1][1]) if tests else None,
            "numbers": dict(zip(("checked", "pending", "failed"), map(int, numbers[-1]))) if numbers else None,
            "steps": [{"name": s["name"], "conclusion": s["conclusion"],
                       "seconds": secs(s["startedAt"], s["completedAt"]) if s.get("completedAt") else None}
                      for s in job["steps"]],
            "runner": "ubuntu-latest (GitHub-hosted)"}


def fresh_clone() -> dict:
    work = Path(tempfile.mkdtemp(prefix="rxtwin-fresh."))
    home = work / "home"
    home.mkdir()
    env = {"HOME": str(home), "PATH": f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}
    sh(["git", "clone", "-q", str(ROOT), str(work / "repo")], check=True)
    repo = work / "repo"
    commit = sh(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"]).stdout.strip()
    steps = []
    for target in ("relate", "setup", "demo", "test"):
        t = time.monotonic()
        p = sh(["make", target], cwd=repo, env=env)
        dt = round(time.monotonic() - t, 1)
        out = (p.stdout + p.stderr).strip().splitlines()
        last = next((l for l in reversed(out) if re.search(r"passed|failed|Relate v|SAME_PLANT|verdict", l)), out[-1] if out else "")
        steps.append({"target": f"make {target}", "exit": p.returncode, "seconds": dt, "result": last.strip()[:200]})
    clean = sh(["git", "-C", str(repo), "status", "--short"]).stdout.strip()
    shutil.rmtree(work, ignore_errors=True)
    return {"commit": commit, "home": "scratch HOME, clean PATH (no Relate installed before make relate)",
            "steps": steps, "git_status_after": clean or "clean"}


def rebuild() -> dict:
    sys.path.insert(0, str(ROOT))
    from rxtwin.export import export_graph
    work = Path(tempfile.mkdtemp(prefix="rxtwin-rebuild."))
    out = []
    for i in (1, 2):
        store = work / f"build{i}" / "rxtwin.rl"
        store.parent.mkdir()
        t = time.monotonic()
        p = sh(["bash", str(ROOT / "store" / "build.sh"), str(store)])
        if p.returncode:
            return {"error": f"store/build.sh failed: {p.stderr[-500:]}"}
        dt = round(time.monotonic() - t, 1)
        g = export_graph(store)
        out.append({"build_seconds": dt, "rl_sha256": hashlib.sha256(store.read_bytes()).hexdigest(),
                    "rl_bytes": store.stat().st_size, "graph_sha256": g["graph_sha256"]})
    committed = export_graph(ROOT / "store" / "rxtwin.rl")["graph_sha256"]
    shutil.rmtree(work, ignore_errors=True)
    return {"builds": out, "graph_sha256_equal": out[0]["graph_sha256"] == out[1]["graph_sha256"],
            "rl_bytes_equal": out[0]["rl_sha256"] == out[1]["rl_sha256"],
            "committed_store_graph_sha256": committed,
            "equal_to_committed": out[0]["graph_sha256"] == committed,
            "note": ("Two builds from the same data/csv give the same graph (graph_sha256 of the export) but different "
                     ".rl file bytes, so every hash we print for the store is the graph's, never the file's.")}


def pages(run_dry_run: bool) -> dict:
    work = Path(tempfile.mkdtemp(prefix="rxtwin-artifact."))
    sh(["git", "clone", "-q", str(ROOT), str(work / "repo")], check=True)
    tar = work / "artifact.tar"
    p = sh(["tar", "--dereference", "--hard-dereference", "--directory", str(work / "repo" / "web"), "-cf", str(tar),
            "--exclude=.git", "--exclude=.github", "--exclude=.[^/]*", "."])
    if p.returncode:
        return {"error": p.stderr}
    with tarfile.open(tar) as t:
        files = [m for m in t.getmembers() if m.isfile()]
    res = {"commit": sh(["git", "-C", str(work / "repo"), "rev-parse", "--short", "HEAD"]).stdout.strip(),
           "tar_bytes": tar.stat().st_size, "files": len(files), "content_bytes": sum(m.size for m in files),
           "largest": sorted(({"path": m.name, "bytes": m.size} for m in files), key=lambda x: -x["bytes"])[:3],
           "backend": "none: a static host serves web/, the page answers with Relate WASM in the browser"}
    shutil.rmtree(work, ignore_errors=True)
    if run_dry_run:
        t = time.monotonic()
        d = sh(["make", "pages-dry-run"], cwd=ROOT)
        lines = (d.stdout + d.stderr).splitlines()
        res["dry_run"] = {"command": "make pages-dry-run", "exit": d.returncode, "seconds": round(time.monotonic() - t, 1),
                          "ok": sum(l.startswith("ok ") for l in lines), "fail": [l for l in lines if l.startswith("FAIL")],
                          "qa_test": next((l for l in reversed(lines) if re.search(r"\d+ (passed|failed)", l)), None)}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skip-fresh-clone", action="store_true")
    ap.add_argument("--skip-dry-run", action="store_true")
    a = ap.parse_args(argv)
    block = {"measured": datetime.now(timezone.utc).isoformat(timespec="seconds"), "machine": machine(), "ci": ci(),
             "rebuild": rebuild(), "pages": pages(not a.skip_dry_run)}
    if not a.skip_fresh_clone:
        block["fresh_clone"] = fresh_clone()
    doc = json.loads(OUT.read_text()) if OUT.exists() else {}
    doc["devops"] = block
    OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(block, indent=1))


if __name__ == "__main__":
    main()
