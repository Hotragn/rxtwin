"""DailyMed fetch for every set id in scope. Resumable: every step reads and writes only the file cache, and
data/derived/versions.json is rebuilt from the files on disk, so a stop or a VM pause loses nothing.

Phases (python -m ingest.dailymed [seed|history|versions|index|all]):
 seed      copy current SPL XML from the Dec 8 kill-check cache when present (no network), and fetch the
           current XML (services/v2/spls/{setid}.xml) for set ids the cache lacks.
 history   history.json for every set id: version numbers with DailyMed published dates.
 versions  fetch the current XML again when history lists a newer version than the cached file, and fetch
           the version in force on each event date when it differs from current, through
           getFile.cfm?setid=..&type=zip&version=N (services/v2 .xml ignores ?version=; RESULT.md check 5).
 index     write versions.json from disk.
Network phases use 4 worker threads under one cap of 4 requests per second for the DailyMed host (http.py)."""
import datetime as dt
import glob
import io
import json
import os
import re
import shutil
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

from . import http, paths, scope

EVENT_DATES = ["2024-09-26", "2023-07-19"]
BASE = "https://dailymed.nlm.nih.gov/dailymed"
SEED = os.path.join(paths.ROOT, "context/killchecks/behind_the_label/data/spl")
WORKERS = 4


def pub_date(s):
    return dt.datetime.strptime(s.strip(), "%b %d, %Y").date().isoformat()


def xml_version(path):
    with open(path, "rb") as f:
        head = f.read(300000)
    m = re.search(rb'<versionNumber\s+value="(\d+)"', head)
    return int(m.group(1)) if m else None


def cur_path(sid):
    return os.path.join(paths.SPL, sid + ".xml")


def hist_path(sid, page=1):
    return os.path.join(paths.HIST, sid + (".json" if page == 1 else f"_p{page}.json"))


def read_history(sid):
    """[[version, published date], ...] from cache, or None when not fetched or DailyMed had none."""
    out, page = [], 1
    while os.path.exists(hist_path(sid, page)):
        d = json.load(open(hist_path(sid, page)))
        out += [[int(h["spl_version"]), pub_date(h["published_date"])] for h in d["data"]["history"]]
        if d["metadata"].get("total_pages", 1) <= page:
            return sorted(out)
        page += 1
    return None


def in_force(hist, date):
    vs = [v for v, d in hist if d <= date]
    return max(vs) if vs else None


def fetch_history(sid):
    page = 1
    while True:
        b = http.get(f"{BASE}/services/v2/spls/{sid}/history.json?pagesize=100&page={page}", cache=hist_path(sid, page))
        if not b:
            return
        if json.loads(b)["metadata"].get("total_pages", 1) <= page:
            return
        page += 1


def fetch_current(sid):
    return http.get(f"{BASE}/services/v2/spls/{sid}.xml", cache=cur_path(sid))


def version_path(sid, v):
    return os.path.join(paths.SPLV, f"{sid}_v{v}.xml")


def fetch_version(sid, v):
    path = version_path(sid, v)
    if os.path.exists(path) or os.path.exists(path + ".404"):
        return
    os.makedirs(paths.SPLV, exist_ok=True)
    b = http.get(f"{BASE}/getFile.cfm?setid={sid}&type=zip&version={v}")
    xs = []
    if b and b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b))
        xs = [n for n in z.namelist() if n.lower().endswith(".xml")]
    if not xs:
        open(path + ".404", "w").close()
        return
    tmp = "%s.part.%d.%d" % (path, os.getpid(), threading.get_ident())  # unique per job
    with open(tmp, "wb") as f:
        f.write(z.read(xs[0]))
    os.replace(tmp, path)  # atomic; if another job wrote it first, same bytes win


def seed(sids):
    os.makedirs(paths.SPL, exist_ok=True)
    copied = 0
    for sid in sids:
        if not os.path.exists(cur_path(sid)) and os.path.exists(os.path.join(SEED, sid + ".xml")):
            shutil.copyfile(os.path.join(SEED, sid + ".xml"), cur_path(sid))
            copied += 1
    todo = [s for s in sids if not os.path.exists(cur_path(s)) and not os.path.exists(cur_path(s) + ".404")]
    print("seeded", copied, "from the Dec 8 cache; fetching", len(todo), "missing current files", flush=True)
    pool_map(fetch_current, todo, "current")


def versions_phase(sids):
    jobs = []
    for sid in sids:
        hist = read_history(sid)
        if not hist:
            continue
        cur = max(v for v, _ in hist)
        p = cur_path(sid)
        if os.path.exists(p) and xml_version(p) != cur:
            os.replace(p, version_path(sid, xml_version(p)) if xml_version(p) else p + ".stale")
            jobs.append(("cur", sid, cur))  # the old current file is kept as a dated version
        elif not os.path.exists(p):
            jobs.append(("cur", sid, cur))
        for d in EVENT_DATES:
            v = in_force(hist, d)
            if v is not None and v != cur and not os.path.exists(version_path(sid, v)):
                jobs.append(("ver", sid, v))
    jobs = sorted(set(jobs))  # the same old version can be in force on both event dates: fetch it once
    print("version jobs:", sum(j[0] == "cur" for j in jobs), "newer current files,",
          sum(j[0] == "ver" for j in jobs), "event-date versions", flush=True)
    pool_map(lambda j: fetch_current(j[1]) if j[0] == "cur" else fetch_version(j[1], j[2]), jobs, "versions")


def pool_map(fn, items, name):
    t0 = time.time()

    def safe(x):  # one failed job is logged and skipped; the rerun picks it up from the cache
        try:
            return fn(x)
        except Exception as e:
            print("JOB FAILED", x, repr(e), flush=True)

    with ThreadPoolExecutor(WORKERS) as ex:
        for i, _ in enumerate(ex.map(safe, items)):
            if i % 250 == 0:
                print(time.strftime("%H:%M:%S"), name, i, "of", len(items), round(time.time() - t0), "s", flush=True)
    print(time.strftime("%H:%M:%S"), name, "done", len(items), round(time.time() - t0), "s", flush=True)


def index(sids):
    """versions.json from disk. Record per set id: history, current, in_force per event date, files."""
    out = {}
    for sid in sids:
        hist = read_history(sid) or []
        files = {}
        for p in glob.glob(os.path.join(paths.SPLV, sid + "_v*.xml")):
            files[str(int(re.search(r"_v(\d+)\.xml$", p).group(1)))] = os.path.relpath(p, paths.ROOT)
        p = cur_path(sid)
        cur = max((v for v, _ in hist), default=None)
        if os.path.exists(p):
            xv = xml_version(p)
            files[str(xv)] = os.path.relpath(p, paths.ROOT)
            cur = cur if cur is not None else xv
        out[sid] = {"history": hist, "current": cur,
                    "in_force": {d: in_force(hist, d) for d in EVENT_DATES} if hist else {},
                    "files": dict(sorted(files.items(), key=lambda kv: int(kv[0])))}
    tmp = os.path.join(paths.DERIVED, "versions.json.part")
    json.dump(out, open(tmp, "w"), sort_keys=True)
    os.replace(tmp, os.path.join(paths.DERIVED, "versions.json"))
    no_cur = sum(1 for r in out.values() if str(r["current"]) not in r["files"])
    print("index:", len(out), "set ids;", sum(1 for r in out.values() if r["history"]), "with history;",
          no_cur, "without the current version on disk")
    return out


def run(phase="all"):
    sids = scope.load()
    if phase in ("seed", "all"):
        seed(sids)
    if phase in ("history", "all"):
        pool_map(fetch_history, sids, "history")
    if phase in ("versions", "all"):
        versions_phase(sids)
    index(sids)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "all")
