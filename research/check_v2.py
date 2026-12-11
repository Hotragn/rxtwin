"""Check the v2 eval against the honesty rules in team/briefs/v2.md before and after its runs.

    .venv/bin/python -m research.check_v2 --set eval/sets/<v2 set>.jsonl [--runs 'eval/runs/<v2 run glob>']

1. v1 is untouched: the published v1 files have no change since docs/results.md was published (c9c9101); in
   docs/results.md itself only wording may change, so its numbers and table rows are compared instead,
   and `python -m eval.freeze --verify` still says the manifest matches.
2. v2 questions are on new drugs: no NDC or drug key in a v2 question belongs to a drug used by any v1
   test question (drugs come from the store, Product -[:IS]-> Drug). Plants and letters shared with v1
   are listed, not failed: the brief only rules out drugs.
3. v2 was frozen first: the commit that first added the v2 set is older than every v2 tape.
Prints PASS or FAIL per check; exits 1 on any FAIL. Owner: research.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PUBLISHED = "c9c9101"
V1_FILES = ["docs/results.md", "eval/sets/test.jsonl", "eval/manifest.json", "eval/manifest.sha256",
            "eval/PREREGISTRATION.md", "rxtwin/templates.json", "eval/runs/test-cerebras-qwen3.8-27b-k1"]
NDC = re.compile(r"^\d{4,5}-\d{3,4}$")
RESULTS = "docs/results.md"
NOTE = re.compile(r"^(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{1,2}:\d{2} ET: ")  # a dated change note
NUMBER = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?%?")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def strings(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v)
    elif isinstance(node, str):
        yield node


def drugs_of(qs, conn) -> tuple[set, set, set]:
    """Drug keys a question set touches (cluster keys and the drugs of every NDC in its params),
    plus the plants (S...) and letters it names."""
    drugs, plants, letters = set(), set(), set()
    ndcs = set()
    for q in qs:
        c = q.get("cluster", "")
        if "|" in c:
            drugs.add(c)
        elif c.startswith("site:"):
            plants.add(c[5:])
        elif c.startswith("letter:"):
            letters.add(c[7:])
        for s in strings(q.get("params", {})):
            if NDC.match(s):
                ndcs.add(s)
            elif "|" in s:
                drugs.add(s)
    if ndcs:
        rows = conn.execute("MATCH (p:Product)-[:IS]->(d:Drug) WHERE p.id IN $ids RETURN DISTINCT d.id AS d",
                            {"ids": sorted(ndcs)}).fetchall()
        drugs |= {dict(r)["d"] for r in rows}
    return drugs, plants, letters


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, help="the v2 question set (jsonl)")
    ap.add_argument("--runs", default="", help="glob of v2 run folders, once runs exist")
    a = ap.parse_args(argv)
    fails = 0

    def report(ok: bool, what: str):
        nonlocal fails
        fails += not ok
        print(("PASS " if ok else "FAIL ") + what)

    # docs/results.md may change in wording only (CTO, Fri 17:23 ET: Hotragn's voice rule, with ml's dated note);
    # its numbers, in order, and its table rows must be exactly as published. Every other v1 file must be byte for byte.
    changed = [f for f in git("diff", "--name-only", PUBLISHED, "HEAD", "--", *V1_FILES).split() if f != RESULTS]
    report(not changed, f"v1 files other than {RESULTS} unchanged since {PUBLISHED}" + (f": changed {changed}" if changed else ""))
    old, new = git("show", f"{PUBLISHED}:{RESULTS}"), git("show", f"HEAD:{RESULTS}")
    notes = [x for x in new.splitlines() if NOTE.match(x)]
    new = "\n".join(x for x in new.splitlines() if not NOTE.match(x))
    nums = NUMBER.findall(old) == NUMBER.findall(new)
    rows = [x for x in old.splitlines() if x.startswith("|")] == [x for x in new.splitlines() if x.startswith("|")]
    report(nums and rows, f"{RESULTS}: numbers {'the same' if nums else 'CHANGED'} and table rows {'the same' if rows else 'CHANGED'} as at {PUBLISHED}")
    for x in notes:
        print(f"NOTE dated note in {RESULTS}, left out of the comparison: {x[:160]}")
    fr = subprocess.run([sys.executable, "-m", "eval.freeze", "--verify"], cwd=ROOT, capture_output=True, text=True)
    line = [x for x in fr.stdout.splitlines() if "Manifest" in x]
    report(fr.returncode == 0 and bool(line) and "matches" in line[0], "eval.freeze --verify: " + (line[0] if line else fr.stdout[-200:]))

    import relate
    conn = relate.connect(os.path.join(ROOT, "store", "rxtwin.rl"), read_only=True)
    v1 = [json.loads(x) for x in open(os.path.join(ROOT, "eval", "sets", "test.jsonl"), encoding="utf-8")]
    v2 = [json.loads(x) for x in open(os.path.join(ROOT, a.set), encoding="utf-8")]
    d1, p1, l1 = drugs_of(v1, conn)
    d2, p2, l2 = drugs_of(v2, conn)
    conn.close()
    both = sorted(d1 & d2)
    report(not both, f"v2 drugs not in v1: {len(v2)} v2 questions on {len(d2)} drugs, v1 has {len(d1)}; shared {both[:10]}")
    print(f"NOTE plants shared with v1: {sorted(p1 & p2)}; letters shared with v1: {sorted(l1 & l2)}")
    ids = [q["id"] for q in v2]
    report(len(ids) == len(set(ids)) and not set(ids) & {q["id"] for q in v1}, "v2 question ids are unique and new")

    added = git("log", "--diff-filter=A", "--format=%h %cI", "--", a.set).splitlines()
    if not added:
        report(False, f"{a.set} is not committed")
    else:
        h, when = added[-1].split()
        when = dt.datetime.fromisoformat(when)
        tapes = [f for d in glob.glob(os.path.join(ROOT, a.runs)) for f in glob.glob(os.path.join(d, "tapes", "*", "*.json"))] if a.runs else []
        first = min((dt.datetime.fromisoformat(json.load(open(f))["recorded_at"]) for f in tapes), default=None)
        report(first is None or when < first,
               f"v2 set committed in {h} at {when.isoformat()}; first v2 tape {first.isoformat() if first else 'none yet'}")
    print("RESULT:", "all checks pass" if not fails else f"{fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
