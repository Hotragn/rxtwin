"""Every number RxTwin prints, with the query or script that computes it.

The registry is docs/numbers.json. docs/numbers.md is written from it.

    python -m docs.numbers --check    recompute every value, check every place it is printed,
                                      check docs/numbers.md is current; exit 1 on any mismatch
    python -m docs.numbers --write    rewrite docs/numbers.md from the registry
    python -m docs.numbers --scan     list numbers in README.md and web/ copy with no registry entry
                                      (--check prints the same list; add --strict to fail on it)

Entry kinds:
    cypher   a read-only query on store/rxtwin.rl that returns one row with a column `v`
    tool     a typed tool from rxtwin/templates.json, with a measure over its result
    csv      a count over data/csv (the files the store is built from)
    source   a number quoted from an outside page: the quote must contain the value and
             appear in docs/sources.md (research/recheck.py checks the page itself)
    literal  a fixed fact (a label code, a file count) with a shell-free python check
    pending  waits on store v2 or the eval; it has no value and may not be printed
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "docs" / "numbers.json"
DOC = ROOT / "docs" / "numbers.md"
STORE = ROOT / "store" / "rxtwin.rl"
CSV = ROOT / "data" / "csv"

# Copy the scan reads for numbers: (file, how to read it).
SCAN = [("README.md", "md"), ("web/index.html", "html"), ("web/judges.html", "html"),
        ("web/data/cases.json", "json"), ("web/data/judges.json", "json"),
        ("docs/limits_draft.md", "md"), ("docs/devpost_draft.md", "md")]
# JSON keys whose values are not reader-facing copy.
SKIP_KEYS = {"url", "src", "source", "href", "tape", "arms", "points", "note_x", "note_y", "x", "y",
             "w", "h", "r", "path", "d", "args", "call", "hero_call", "number_from", "weight",
             "id", "checked", "site_duns", "image_setid", "marks",
             # Citations (document title and quote) are checked word for word in docs/claims.md
             # row 57 and docs/sources.md; their dates are the cited documents' own.
             "sources", "decrs_source"}


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).strip()


def fmt(v, how: str) -> str:
    if how == "comma":
        return f"{int(v):,}"
    if how == "int":
        return str(int(v))
    if how == "pct1":
        return f"{float(v):.1f}%"
    return str(v)


# ---------- reading the copy ----------

def html_text(raw: str) -> str:
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    # Decoration hidden from screen readers (the numbered section gauges) is not copy.
    t = re.sub(r'(?is)<(\w+)[^>]*aria-hidden="true"[^>]*>.*?</\1>', " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t)


def json_strings(node, key=""):
    if key.startswith("_") or key in SKIP_KEYS:
        return
    if isinstance(node, dict):
        for k, v in node.items():
            yield from json_strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from json_strings(v, key)
    elif isinstance(node, str):
        yield node


def copy_text(rel: str, how: str | None = None) -> str:
    path = ROOT / rel
    raw = path.read_text(encoding="utf-8")
    how = how or {"html": "html", "json": "json"}.get(path.suffix.lstrip("."), "md")
    if how == "html":
        return norm(html_text(raw))
    if how == "json":
        return norm("\n".join(json_strings(json.loads(raw))))
    # Markdown: HTML comments (TODO notes for the team) are not reader-facing copy.
    return norm(re.sub(r"(?s)<!--.*?-->", " ", raw))


# ---------- computing values ----------

class Ctx:
    def __init__(self):
        self._conn = None
        self._tools = None

    @property
    def conn(self):
        if self._conn is None:
            import relate
            self._conn = relate.connect(str(STORE), read_only=True)
        return self._conn

    @property
    def tools(self):
        if self._tools is None:
            sys.path.insert(0, str(ROOT))
            from rxtwin.tools import Tools
            self._tools = Tools(STORE, conn=self.conn)
        return self._tools

    def close(self):
        if self._conn is not None:
            self._conn.close()


def measure(result: dict, how: str):
    rows = result["rows"]
    if how == "rows":
        return len(rows)
    if how == "verdict":
        return result.get("verdict") or rows[0]["verdict"]
    if how.startswith("distinct:"):
        return len({r[how.split(":", 1)[1]] for r in rows})
    if how.startswith("count:"):
        col, val = how.split(":", 2)[1:]
        return sum(1 for r in rows if str(r[col]) == val)
    if how.startswith("first:"):
        return rows[0][how.split(":", 1)[1]]
    raise ValueError(f"unknown measure {how}")


def csv_rows(name: str):
    with open(CSV / name, newline="", encoding="utf-8") as fh:
        r = csv.reader(fh)
        next(r)
        yield from r


def compute(e: dict, ctx: Ctx, sources_text: str):
    kind = e["kind"]
    if kind == "cypher":
        rows = ctx.conn.execute(e["cypher"]).fetchall()
        return dict(rows[0])["v"]
    if kind == "tool":
        t = e["tool"]
        return measure(ctx.tools.run(t["name"], t.get("args", {})), t["measure"])
    if kind == "csv":
        c = e["csv"]
        rows = list(csv_rows(c["file"]))
        if "where" in c:
            col, val = c["where"]
            rows = [r for r in rows if r[col] == val]
        if "distinct" in c:
            return len({r[c["distinct"]] for r in rows})
        if "distinct_list" in c:  # a string[] column, values joined by ';'
            return len({x for r in rows for x in r[c["distinct_list"]].split(";") if x})
        return len(rows)
    if kind == "source":
        q = norm(e["source"]["quote"])
        if q not in sources_text:
            raise ValueError("quote not found in docs/sources.md")
        if e["value"] not in q:
            raise ValueError("value not in its quote")
        return e["value"]
    if kind == "literal":
        lit = e["literal"]
        if "file_contains" in lit:
            f, needle = lit["file_contains"]
            if norm(needle) not in norm((ROOT / f).read_text(encoding="utf-8", errors="replace")):
                raise ValueError(f"{f} does not contain {needle!r}")
        if "line_count" in lit:
            n = len((ROOT / lit["line_count"]).read_text(encoding="utf-8").splitlines())
            if str(n) != e["value"]:
                raise ValueError(f"{lit['line_count']} has {n} lines")
        return e["value"]
    raise ValueError(f"unknown kind {kind}")


# ---------- check ----------

def load():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def check(reg: dict) -> list[str]:
    errors = []
    sources_text = norm((ROOT / "docs" / "sources.md").read_text(encoding="utf-8"))
    texts: dict[str, str] = {}
    ctx = Ctx()
    ids = set()
    try:
        for e in reg["numbers"]:
            i = e["id"]
            if i in ids:
                errors.append(f"{i}: duplicate id")
            ids.add(i)
            if e["kind"] == "pending":
                if e.get("value") not in (None, ""):
                    errors.append(f"{i}: pending entries carry no value")
                for a in e.get("appears", []):
                    errors.append(f"{i}: pending but printed in {a['file']}")
                print(f"  PEND {i}: waits on {e.get('pending_on', '?')}")
                continue
            try:
                got = fmt(compute(e, ctx, sources_text), e.get("format", "text"))
            except Exception as ex:  # report and go on
                errors.append(f"{i}: could not compute: {ex}")
                continue
            if got != e["value"]:
                errors.append(f"{i}: registry says {e['value']!r}, recomputed {got!r}")
                continue
            bad = False
            for a in e.get("appears", []):
                if a.get("live"):
                    continue  # computed by the page from a tool result; the value check above covers it
                f = a["file"]
                if f not in texts:
                    texts[f] = copy_text(f)
                if e["value"] not in norm(a["text"]):
                    errors.append(f"{i}: appears text for {f} does not contain the value")
                    bad = True
                elif norm(a["text"]) not in texts[f]:
                    errors.append(f"{i}: {f} no longer prints {a['text']!r}")
                    bad = True
            if not bad:
                print(f"  OK   {i} = {got}")
    finally:
        ctx.close()
    if DOC.read_text(encoding="utf-8") != render(reg):
        errors.append("docs/numbers.md is out of date: run python -m docs.numbers --write")
    return errors


# ---------- scan for numbers with no entry ----------

# A number token: starts with a digit not glued to a word or id ("helene-2024" is skipped), and runs
# through joined parts, so "0942-0641-04", "2026-12-10", "07/2023" and "4B7891X" are one token each.
NUM = re.compile(r"(?<![\w.#/-])\d[\w]*(?:[-/.,:]\d[\w]*)*")


def scan(reg: dict) -> list[str]:
    covered: dict[str, list[str]] = {}
    for e in reg["numbers"]:
        for a in e.get("appears", []):
            if not a.get("live"):
                covered.setdefault(a["file"], []).append(norm(a["text"]))
    ignore = [(x.get("file"), re.compile(x["pattern"])) for x in reg.get("ignore", [])]
    found = []
    for rel, how in SCAN:
        if not (ROOT / rel).exists():
            continue
        text = copy_text(rel, how)
        spans = []
        for t in covered.get(rel, []):
            start = 0
            while (k := text.find(t, start)) >= 0:
                spans.append((k, k + len(t)))
                start = k + 1
        for f, pat in ignore:
            if f in (None, rel):
                spans += [m.span() for m in pat.finditer(text)]
        for m in NUM.finditer(text):
            if any(a <= m.start() and m.end() <= b for a, b in spans):
                continue
            found.append(f"{rel}: {m.group()}  ...{text[max(0, m.start() - 50):m.end() + 30]}...")
    return found


# ---------- docs/numbers.md ----------

def how_text(e: dict) -> str:
    k = e["kind"]
    if k == "cypher":
        return f"Cypher: `{e['cypher']}`"
    if k == "tool":
        t = e["tool"]
        return f"tool `{t['name']}` {json.dumps(t.get('args', {}), sort_keys=True)}, measure `{t['measure']}`"
    if k == "csv":
        return f"data/csv: `{json.dumps(e['csv'], sort_keys=True)}`"
    if k == "source":
        return f"quote in docs/sources.md ({e['source'].get('where', '')}): \"{e['source']['quote']}\""
    if k == "literal":
        return e["literal"].get("why", "")
    return f"pending: {e.get('pending_on', '')}"


def cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render(reg: dict) -> str:
    out = ["# Numbers", "",
           "Every number RxTwin prints, with the query or script that computes it and every place it appears.",
           "This file is written from docs/numbers.json by `python -m docs.numbers --write`. Do not edit it by hand.",
           "`make numbers` (`python -m docs.numbers --check`) recomputes every value on store/rxtwin.rl and data/csv,",
           "checks that each place still prints it, and fails on any mismatch. Pending entries have no value yet and must not be printed.",
           "", "| Id | Value | What | How it is computed | Where it appears |", "|---|---|---|---|---|"]
    for e in reg["numbers"]:
        where = "; ".join((a["file"] + (" (computed live by the page)" if a.get("live") else f": \"{a['text']}\""))
                          for a in e.get("appears", [])) or "not printed yet"
        val = e.get("value") if e["kind"] != "pending" else "pending"
        out.append(f"| {cell(e['id'])} | {cell(val)} | {cell(e['what'])} | {cell(how_text(e))} | {cell(where)} |")
    out += ["", "Numbers in README.md and web/ copy that are not numbers RxTwin claims (versions, ports, section markers)",
            "are listed under `ignore` in docs/numbers.json with the reason.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m docs.numbers")
    p.add_argument("--check", action="store_true")
    p.add_argument("--write", action="store_true")
    p.add_argument("--scan", action="store_true")
    p.add_argument("--strict", action="store_true", help="with --check, also fail on unregistered numbers")
    a = p.parse_args(argv)
    reg = load()
    if a.write:
        DOC.write_text(render(reg), encoding="utf-8")
        print(f"wrote {DOC.relative_to(ROOT)}")
    rc = 0
    if a.check:
        errors = check(reg)
        for err in errors:
            print("  FAIL " + err)
        n_pend = sum(1 for e in reg["numbers"] if e["kind"] == "pending")
        print(f"RESULT: {len(reg['numbers']) - n_pend} checked, {n_pend} pending, {len(errors)} failed")
        rc = 1 if errors else 0
    if a.scan or a.check:
        un = scan(reg)
        print(f"UNREGISTERED: {len(un)} numbers in README.md and web/ copy have no entry")
        for u in un:
            print("  " + u)
        if a.strict and un:
            rc = 1
    if not (a.check or a.write or a.scan):
        p.print_help()
    return rc


if __name__ == "__main__":
    sys.exit(main())
