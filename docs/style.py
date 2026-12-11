"""The writing check for every shipped file (docs/STYLE.md).

    python -m docs.style            # list every finding; exit 1 on a dash, a banned word or a wrong spelling
    python -m docs.style --strict   # also exit 1 on terminology findings (TERM: plant, label in force, dates)
    python -m docs.style --summary  # counts per file

It looks for three things a script can see: dash characters (em, en and the other Unicode dashes),
the banned words in docs/STYLE.md, and spellings the sheet replaces (for example "Rx Twin").
Text inside quotation marks is skipped, because a quote from an outside document stays word for word,
and so are code blocks and inline code, which show real commands and output.
Owner: research.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Shipped text: what a judge, a buyer or a reader of the repo sees.
INCLUDE = ["README.md", "docs/*.md", "docs/upstream/*.md", "eval/*.md", "data/SOURCES.md",
           "rxtwin/skill/*.md", "web/*.md", "web/**/*.html", "web/data/*.json", "web/data/sample/tape-*.json",
           "web/js/**/*.js", "web/wasm/*.js", "web/css/**/*.css", "rxtwin/**/*.py", "docs/img/*.svg"]
EXCLUDE_DIRS = ("web/vendor/", "web/wasm/vendor/", "node_modules/")
EXCLUDE_FILES = {"web/data/graph.json", "web/data/results.json", "web/data/manifest.json"}
# Files hashed into the eval's frozen manifest (eval/manifest.json). They cannot change until the
# eval ends, so their findings are reported as frozen, not as failures.
FROZEN = {"eval/PREREGISTRATION.md"}

DASHES = {"\u2010": "hyphen (U+2010)", "\u2011": "non-breaking hyphen", "\u2012": "figure dash",
          "\u2013": "en dash", "\u2014": "em dash", "\u2015": "horizontal bar"}
# U+2212 (minus sign) is a symbol, not a dash: the explorer's zoom-out button is labelled with it.

# Hype and self-praise (Hotragn, CTO Fri 02:00 ET) and AI filler (CLAUDE.md). Whole words, any case.
BANNED = [
    "powerful", "seamless", "seamlessly", "robust", "robustly", "cutting-edge", "cutting edge",
    "revolutionary", "revolutionize", "revolutionizes", "blazing", "blazingly", "effortless", "effortlessly",
    "game-changing", "game changer", "game-changer", "unlock", "unlocks", "unlocking", "leverage",
    "leverages", "leveraging", "we're proud", "we are proud", "proud to", "delve", "delves", "crucial",
    "showcase", "showcases", "state-of-the-art", "state of the art", "best-in-class", "world-class",
    "next-generation", "next-gen", "groundbreaking", "unparalleled", "unmatched", "supercharge",
    "elevate", "elevates", "empower", "empowers", "innovative", "lightning-fast", "magical", "stunning",
    "incredible", "amazing", "tapestry", "synergy", "holistic", "streamline", "streamlines",
    "effortlessly", "a testament to",
]
# Claims we never checked (CTO Fri 08:30 ET): nothing in the store says who owns a firm, only who
# registered a plant (docs/STYLE.md, registrant). A hard rule since Fri 10:30 ET, when ui and app
# had cleared web/: it fails like a banned word.
CLAIMS = [
    (r"(?i)\b(?:no ownership(?: ties?)?|ownership ties?)\b",
     "we never checked ownership; say what the labels and the registration list show (two labelers, one plant)"),
]
CLAIMS_HARD = True
# One spelling per thing (docs/STYLE.md). Pattern, then what to write instead.
SPELLINGS = [
    (r"\bRx ?twin\b(?<!RxTwin)", "RxTwin"),
    (r"\bRX[Tt]win\b", "RxTwin"),
    (r"\bset[-_]?ID\b|\bsetID\b|\bSet ID\b|\bset-id\b", "set id (in prose)"),
    (r"\bin-force\b", "in force"),
]

# Words and dates in prose (Markdown, HTML text, JSON copy), not in code. Pattern, then the fix.
TERMS = [
    (r"(?i)\bfactor(?:y|ies)\b(?! line)", "plant (STYLE: one word per thing)"),
    (r"(?i)\bfacilit(?:y|ies)\b", "plant"),
    (r"(?i)\bcurrent labels?\b", "the label in force today"),
    (r"\bsetids?\b", "set id"),
    (r"\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? \d{1,2}, \d{4}\b", "the month in full (September 26, 2024)"),
]
# Hotragn builds RxTwin alone: his own author sentences say "I" ("I built", "I ran the eval"); "we" is for
# explanations shared with the reader ("when we ask as of September 2024, we see"). A hint only, never a failure:
# the checker cannot tell the two "we"s apart. `python -m docs.style --hints` lists them.
VOICE_HINT = re.compile(r"\b(?:[Ww]e|[Oo]ur team)(?: also| then| first| never| did not| didn't| have| had)? "
                        r"(?:built|build|chose|choose|wrote|write|ran|run|picked|made|designed|decided|tested|"
                        r"measured|fetched|checked|froze|freeze|pre-registered|registered|found|used|added|"
                        r"dropped|kept|changed|fixed|compared|counted|recorded|spent|paid|set|stopped|"
                        r"started|read|opened|asked|tried|planned|could not|cannot|did not)\b")
# Verdict codes outside code font, in Markdown only (the page styles its stamps itself).
VERDICT = re.compile(r"(?<![`\w])(SAME_PLANT|SAME_REGISTRANT|NO_SHARED_SOURCE|NOT_FOUND|NONE_FOUND)(?![`\w])")
PROSE = (".md", ".html", ".json", ".svg")
# Proper names that contain a banned word, and the files that define the rules.
ALLOW = ["#288 UNLOCK"]
RULE_FILES = {"docs/STYLE.md"}

WORD = re.compile(r"(?i)(?<![\w-])(" + "|".join(re.escape(w) for w in sorted(BANNED, key=len, reverse=True))
                  + r")(?![\w-])")


def files() -> list[Path]:
    seen: dict[str, Path] = {}
    for pat in INCLUDE:
        for p in sorted(ROOT.glob(pat)):
            rel = p.relative_to(ROOT).as_posix()
            if p.is_file() and not rel.startswith(EXCLUDE_DIRS) and "/node_modules/" not in rel \
                    and rel not in EXCLUDE_FILES and "__pycache__" not in rel:
                seen[rel] = p
    return [seen[k] for k in sorted(seen)]


def strip_quotes_and_code(text: str, suffix: str) -> str:
    """Blank out what is not our own prose, keeping line numbers."""
    def blank(m: re.Match) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))
    if suffix == ".md":
        text = re.sub(r"(?ms)^```.*?^```", blank, text)
        text = re.sub(r"``[^\n]*?``", blank, text)
        text = re.sub(r"`[^`\n]*`", blank, text)
        text = re.sub(r"(?s)<!--.*?-->", blank, text)
    if suffix == ".html":
        text = re.sub(r"(?is)<(code|pre|kbd|samp)[^>]*>.*?</\1>", blank, text)
    # URLs are addresses, not prose.
    text = re.sub(r"https?://[^\s)\]>\"'|]+", blank, text)
    # Quotes from outside documents stay word for word.
    text = re.sub(r"“[^”\n]*”", blank, text)
    text = re.sub(r'(?<![\w=])"[^"\n]{3,}?"', blank, text) if suffix in (".md", ".html", ".json") else text
    return text


def json_copy(raw: str) -> str:
    # Reuse the copy reader of the numbers check: only reader-facing strings, one per line.
    from docs.numbers import json_strings
    return "\n".join(json_strings(json.loads(raw)))


def check_file(p: Path) -> list[tuple[str, int, str, str]]:
    rel = p.relative_to(ROOT).as_posix()
    raw = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix == ".json":
        raw = json_copy(raw)
    text = strip_quotes_and_code(raw, p.suffix)
    if p.suffix in (".html", ".svg"):
        text = re.sub(r"(?s)<[^>]*>", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    for name in ALLOW:
        text = text.replace(name, " " * len(name))
    prose = p.suffix in PROSE and rel not in RULE_FILES
    out = []
    hints = []
    for n, line in enumerate(text.split("\n"), 1):
        show = line.strip()[:120]
        for ch, name in DASHES.items():
            if ch in line:
                out.append((rel, n, name, show))
        if rel in RULE_FILES:
            continue
        for m in WORD.finditer(line):
            out.append((rel, n, f'banned word "{m.group(1)}"', show))
        for pat, want in CLAIMS:
            for m in re.finditer(pat, line):
                kind = "unchecked claim" if CLAIMS_HARD else "TERM unchecked claim"
                out.append((rel, n, f'{kind} "{m.group(0)}": {want}', show))
        for pat, want in SPELLINGS:
            for m in re.finditer(pat, line):
                out.append((rel, n, f'spelling "{m.group(0)}", write {want}', show))
        if prose:
            for pat, want in TERMS:
                if p.suffix == ".svg" and "setid" in pat:
                    continue  # the schema diagram shows property names, which are code
                for m in re.finditer(pat, line):
                    out.append((rel, n, f'TERM "{m.group(0)}", write {want}', show))
            for m in VOICE_HINT.finditer(line):
                hints.append((rel, n, f'HINT voice "{m.group(0)}": "I" if it is Hotragn\'s own act', show))
            if p.suffix == ".md":
                # Image alt text cannot hold code font, so verdicts there are left alone.
                for m in VERDICT.finditer(re.sub(r"!\[[^\]]*\]", lambda x: " " * len(x.group(0)), line)):
                    out.append((rel, n, f"TERM {m.group(1)} outside code font", show))
    HINTS.extend(hints)
    return out


HINTS: list = []


def findings() -> tuple[list, list]:
    live, frozen = [], []
    for p in files():
        for f in check_file(p):
            (frozen if f[0] in FROZEN else live).append(f)
    return live, frozen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--strict", action="store_true", help="also fail on terminology (TERM) findings")
    ap.add_argument("--hints", action="store_true", help="list voice hints (never a failure): 'we' where it may mean 'I'")
    a = ap.parse_args(argv)
    HINTS.clear()
    live, frozen = findings()
    if a.hints:
        for rel, n, what, line in HINTS:
            print(f"{rel}:{n}: {what}: {line}")
        print(f"HINTS: {len(HINTS)} voice hints (not failures)")
        return 0
    hard = [f for f in live if not f[2].startswith("TERM")]
    if a.summary:
        from collections import Counter
        for rel, n in Counter(f[0] for f in live).most_common():
            print(f"{n:5d}  {rel}")
    else:
        for rel, n, what, line in live:
            print(f"{rel}:{n}: {what}: {line}")
    for rel, n, what, line in frozen:
        print(f"FROZEN {rel}:{n}: {what} (fix after the eval ends)")
    print(f"STYLE: {len(files())} files, {len(hard)} rule findings (dashes, banned words, spellings), "
          f"{len(live) - len(hard)} terminology findings, {len(frozen)} in frozen files")
    return 1 if (live if a.strict else hard) else 0


if __name__ == "__main__":
    sys.exit(main())
