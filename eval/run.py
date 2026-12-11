"""Run arms over a question set, save one tape per run, score them.

  python -m eval.run --set test --arms C,D,E --k 3 --model groq:openai/gpt-oss-120b
  python -m eval.run --check 10                      # a judge's 10-question check with their own key (arm E)
  python -m eval.run --check 10 --arms C,E --model gemini:gemini-3.8-flash

Tapes go to eval/runs/<run_id>/tapes/<arm>/<qid>__r<k>.json and a finished tape is never run again,
so an interrupted run picks up where it stopped. Spend goes to eval/spend.csv.
"""
from __future__ import annotations

import argparse
import csv
import glob
import datetime as dt
import hashlib
import json
import os
import queue
import sys
import threading
import time
from collections import Counter

from rxtwin.agent.loop import run_agent
from rxtwin.agent.providers import STOP, STOP_REASON, ProviderError, cost_cap, cost_usd, list_cost_usd, parse_model, stop
from rxtwin.agent.toolsets import NoToolset, RelateMCPToolset, TypedToolset

from .data import TABLE_DOC, load_tables
from .prompts import relate_cypher_guide, system_prompt
from .score import score_tape

BUDGET = {"A": 0, "C": 20, "D": 10, "Dplain": 10, "E": 10}
SKILL = "eval/assets/relate_skill_SKILL.md"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_set(path):
    return [json.loads(l) for l in open(path) if l.strip()]


class ArmFactory:
    """Builds one toolset per worker thread, and the system prompt for each arm."""

    def __init__(self, store, csv_dir):
        self.store, self.csv_dir = store, csv_dir
        self._tables = None
        self._guide = relate_cypher_guide(SKILL)

    @property
    def tables(self):
        if self._tables is None:
            self._tables = load_tables(self.csv_dir)
        return self._tables

    def system(self, arm):
        if arm == "C":
            return system_prompt("C", tables_doc=TABLE_DOC)
        if arm == "D":
            return system_prompt("D", cypher_guide=self._guide)
        if arm == "Dplain":
            return system_prompt("D")
        return system_prompt(arm)

    def toolset(self, arm):
        if arm == "C":
            from .arms.sandbox import SandboxToolset
            return SandboxToolset(self.tables)
        if arm in ("D", "Dplain"):
            t = RelateMCPToolset(self.store)
            t.arm = arm
            return t
        if arm == "E":
            return TypedToolset(self.store)
        if arm == "A":
            return NoToolset()
        raise ValueError(arm)


def tape_path(run_dir, arm, qid, k):
    return os.path.join(run_dir, "tapes", arm, f"{qid}__r{k}.json")


def log_spend(rows):
    path = "eval/spend.csv"
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date_utc", "run_id", "provider", "model", "arm", "runs", "input_tokens", "output_tokens",
                        "est_cost_usd_list_price", "billed_note"])
        for r in rows:
            w.writerow(r)


def load_dotenv(path=".env"):
    """Read KEY=VALUE lines from .env into the environment, never overriding a variable already set.
    No values are printed or logged."""
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="test", help="dev or test (eval/sets/<set>.jsonl)")
    ap.add_argument("--check", type=int, default=0, help="run only the N fixed check questions (judge mode)")
    ap.add_argument("--qids", default="", help="comma-separated question ids to run")
    ap.add_argument("--arms", default=None, help="comma-separated: C, D, Dplain, E, A")
    ap.add_argument("--k", type=int, default=1, help="runs per question and arm")
    ap.add_argument("--model", default=None, help="provider:model, for example groq:openai/gpt-oss-120b")
    ap.add_argument("--option", action="append", default=[], help="model option key=value (thinking_level, reasoning_effort, effort)")
    ap.add_argument("--store", default="store/rxtwin.rl")
    ap.add_argument("--csv", default="data/csv")
    ap.add_argument("--sets", default="eval/sets", help="folder with dev.jsonl, test.jsonl, check_ids.json")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--billed-note", default="")
    ap.add_argument("--order-seed", default=None,
                    help="run questions in a fixed random order from this seed (sha256 of seed and id), so a cut-off "
                         "run is a random subset; the seed is pre-registered")
    a = ap.parse_args(argv)

    load_dotenv()
    need = [os.path.join(a.sets, "test.jsonl"), os.path.join(a.sets, "check_ids.json")] if a.check \
        else [os.path.join(a.sets, f"{a.set}.jsonl")]
    missing = [x for x in need if not os.path.exists(x)]
    if missing:
        print(f"No question set at {', '.join(missing)}. The frozen set is written by python -m eval.generate "
              f"(see docs/method.md).")
        return 2
    try:
        spec = parse_model(a.model)
    except ProviderError as e:
        print(str(e))
        return 2
    for o in a.option:
        k, _, v = o.partition("=")
        spec.options[k] = v
    if a.check:
        qs = load_set(os.path.join(a.sets, "test.jsonl"))
        ids = json.load(open(os.path.join(a.sets, "check_ids.json")))[: a.check]
        qs = [q for q in qs if q["id"] in ids]
        arms = (a.arms or "E").split(",")
        run_id = a.run_id or f"check-{spec.model.replace('/', '_')}-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    else:
        qs = load_set(os.path.join(a.sets, f"{a.set}.jsonl"))
        if a.qids:
            want = set(a.qids.split(","))
            qs = [q for q in qs if q["id"] in want]
        arms = (a.arms or "C,D,E").split(",")
        run_id = a.run_id or f"{a.set}-{spec.model.replace('/', '_')}"
    if a.order_seed:
        qs = sorted(qs, key=lambda q: hashlib.sha256(f"{a.order_seed}|{q['id']}".encode()).hexdigest())
    run_dir = os.path.join("eval", "runs", run_id)
    os.makedirs(run_dir, exist_ok=True)
    if a.check:
        os.environ.setdefault("RXTWIN_DAILY_WAIT", "0")
    if a.check and "RXTWIN_CACHE_DIR" not in os.environ:
        # the judge check calls the judge's own model: a fresh cache, never the recorded responses
        os.environ["RXTWIN_CACHE_DIR"] = os.path.join(run_dir, "cache")
    store_sha = sha256_file(a.store)
    factory = ArmFactory(a.store, a.csv)
    meta = {"run_id": run_id, "set": "check" if a.check else a.set, "store": a.store, "store_sha256": store_sha,
            "model": spec.label, "options": spec.options, "arms": arms, "k": a.k, "questions": [q["id"] for q in qs],
            "budgets": {x: BUDGET[x] for x in arms}, "order_seed": a.order_seed,
            "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    mpath = os.path.join(run_dir, "meta.json")
    if os.path.exists(mpath):                  # a resumed run keeps its first start and logs each invocation
        old = json.load(open(mpath))
        meta["started_utc"] = old.get("started_utc", meta["started_utc"])
        meta["invocations"] = old.get("invocations", []) + [{"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                                             "model": spec.label}]
        if old.get("store_sha256") and old["store_sha256"] != store_sha:
            raise SystemExit(f"{run_id}: the store changed since this run started ({old['store_sha256'][:12]} vs {store_sha[:12]})")
    else:
        meta["invocations"] = [{"utc": meta["started_utc"], "model": spec.label}]
    json.dump(meta, open(mpath, "w"), indent=1)

    jobs = queue.Queue()
    for k in range(1, a.k + 1):                 # run 1 of every question first, so a cut-off run still has run 1
        for q in qs:
            for arm in arms:
                if not os.path.exists(tape_path(run_dir, arm, q["id"], k)):
                    jobs.put((arm, q, k))
    total = jobs.qsize()
    print(f"{run_id}: {total} runs to do ({len(qs)} questions x {arms} x k={a.k}), model {spec.label}", flush=True)
    done = Counter()
    spend = Counter()          # this invocation only, errors included (they cost tokens too)
    lock = threading.Lock()

    def worker():
        sets = {}
        while True:
            if STOP.is_set():
                break
            cap = cost_cap()
            if cap and spec.label.split(":", 1)[-1].startswith(cap[0]):
                spent = list_cost_usd(cap[0])
                margin = float(os.environ.get("RXTWIN_COST_MARGIN", "0.30"))
                if spent + margin >= cap[1]:
                    stop(f"cost cap: list-price total {spent:.2f} USD plus a {margin:.2f} USD margin for runs in "
                         f"flight reaches the cap of {cap[1]:.2f} USD; no new runs")
                    break
            try:
                arm, q, k = jobs.get_nowait()
            except queue.Empty:
                break
            if arm not in sets:
                sets[arm] = factory.toolset(arm)
            ts = sets[arm]
            if hasattr(ts, "reset"):
                ts.reset()
            tape = run_agent(q["question"], ts, spec, factory.system(arm), tool_budget=BUDGET[arm],
                             max_turns=(2 if arm == "A" else None),
                             meta={"qid": q["id"], "run": k, "run_id": run_id, "arm": arm, "store_sha256": store_sha})
            tape["arm"] = arm
            p = tape_path(run_dir, arm, q["id"], k)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            sc = score_tape(q, tape)
            tape["score"] = sc
            if tape["outcome"] != "error":            # errors are retried on the next invocation
                with open(p, "w") as f:
                    json.dump(tape, f, indent=1, default=str)
            with lock:
                fresh = [st["usage"] for st in tape["steps"] if st["type"] == "model" and not st["usage"].get("cache_hit")]
                fin = sum(u.get("input_tokens", 0) for u in fresh)
                fout = sum(u.get("output_tokens", 0) + u.get("thinking_tokens", 0) for u in fresh)
                spend[(arm, "runs")] += 1
                spend[(arm, "in")] += fin          # cached responses cost nothing and are left out
                spend[(arm, "out")] += fout
                spend[(arm, "usd")] += cost_usd(spec.model, {"input_tokens": fin, "output_tokens": fout}) or 0
                done[(arm, tape["outcome"])] += 1
                n = sum(done.values())
                print(f"[{n}/{total}] {arm} {q['id']} r{k} {tape['outcome']} correct={sc['correct']} calls={tape['tool_calls']} "
                      f"{tape.get('wall_s')}s {tape.get('error', '')[:120]}", flush=True)
        for ts in sets.values():
            if hasattr(ts, "close"):
                ts.close()

    threads = [threading.Thread(target=worker) for _ in range(max(1, a.workers))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if STOP.is_set():
        n_done = len(glob.glob(os.path.join(run_dir, "tapes", "*", "*.json")))
        info = {"stopped_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "reason": "; ".join(STOP_REASON), "tapes_on_disk": n_done,
                "list_cost_usd": round(list_cost_usd(), 4)}
        json.dump(info, open(os.path.join(run_dir, "STOPPED.json"), "w"), indent=1)
        print(f"STOPPED at {info['stopped_utc']}: {info['reason']}. {n_done} tapes on disk.", flush=True)

    # score everything on disk for this run
    qmap = {q["id"]: q for q in qs}
    scores = []
    for arm in arms:
        d = os.path.join(run_dir, "tapes", arm)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            tape = json.load(open(os.path.join(d, fn)))
            q = qmap.get(tape.get("qid"))
            if not q:
                continue
            s = score_tape(q, tape)
            scores.append(s)
    with open(os.path.join(run_dir, "scores.jsonl"), "w") as f:
        for s in scores:
            f.write(json.dumps(s) + "\n")
    print("\nresult (correct / runs scored):")
    for arm in arms:
        ss = [s for s in scores if s["arm"] == arm]
        if ss:
            print(f"  {arm}: {sum(s['correct'] for s in ss)}/{len(ss)} correct, "
                  f"{sum(s['confidently_wrong'] for s in ss)} confidently wrong")
    for arm in arms:
        if spend[(arm, "runs")]:
            print(f"  this invocation, {arm}: {spend[(arm, 'runs')]} runs, {spend[(arm, 'in')]} input tokens, "
                  f"est. ${spend[(arm, 'usd')]:.4f} at list price")
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    log_spend([[now, run_id, spec.provider, spec.model, arm, spend[(arm, "runs")], spend[(arm, "in")], spend[(arm, "out")],
                round(spend[(arm, "usd")], 4), a.billed_note] for arm in arms if spend[(arm, "runs")]])


if __name__ == "__main__":
    sys.exit(main())
