#!/usr/bin/env bash
# Build the GitHub Pages artifact exactly as .github/workflows/deploy-pages.yml would, then serve it locally and
# run qa's judge's-minute checks on it. Nothing is uploaded or published.
#
#   bash scripts/pages-dry-run.sh            (or: make pages-dry-run)
#
# 1. A fresh clone of HEAD (what actions/checkout gives the workflow: tracked files only).
# 2. The workflow's check: make web-data, then git diff --exit-code -- web/data/graph.json.
# 3. The tar command of actions/upload-pages-artifact@v5 (action.yml, Linux branch), on path: web.
# 4. The tar is unpacked under /rxtwin/, the path a project site gets on github.io, and served on a free port.
# 5. tests/e2e/minute.mjs (qa) drives Chrome through the judge's minute at that URL; the result must have the
#    Fenwal verdict live, the three presets, the explorer and console, every page loading, and no failed request
#    other than the API probe (there is no API on a static host).
# 6. qa's tests/e2e/test_judge_minute.py runs on the unpacked artifact, served at /.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-$ROOT/.venv/bin/python}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/rxtwin-pages.XXXX")"
SERVER=""
cleanup() { [ -n "$SERVER" ] && kill "$SERVER" 2>/dev/null || true; }
trap cleanup EXIT
step() { echo "== $*"; }
echo "work folder: $WORK"

step "1. fresh clone of HEAD"
git clone -q "$ROOT" "$WORK/repo"
git -C "$WORK/repo" log --oneline -1

step "2. the workflow's export check (make web-data, then git diff --exit-code)"
make -s -C "$WORK/repo" web-data PY="env PYTHONPATH=$WORK/repo $PY" > "$WORK/web-data.log" 2>&1 \
  || { cat "$WORK/web-data.log"; exit 1; }
git -C "$WORK/repo" diff --exit-code --stat -- web/data/graph.json web/data/scale.json
echo "web/data/graph.json and web/data/scale.json match the store"

step "3. the artifact, packed as actions/upload-pages-artifact@v5 packs it"
INPUT_PATH="$WORK/repo/web"
tar --dereference --hard-dereference --directory "$INPUT_PATH" -cf "$WORK/artifact.tar" \
  --exclude=.git --exclude=.github '--exclude=.[^/]*' .
echo "artifact.tar: $(du -h "$WORK/artifact.tar" | cut -f1), $(tar -tf "$WORK/artifact.tar" | grep -vc '/$') files"
tar -tf "$WORK/artifact.tar" | grep -E '^\./(index\.html|app/index\.html|eval/index\.html|docs/index\.html|judges/index\.html|data/graph\.json|data/scale\.json|wasm/vendor/relate-wasm/(relate_bg\.wasm|LICENSE))$' | sort
BIG="$(tar -tvf "$WORK/artifact.tar" | awk '$3 > 50*1024*1024 {print $6, $3}')"
[ -z "$BIG" ] || { echo "files over 50 MB: $BIG"; exit 1; }
# The page runs the templates embedded in data/graph.json: every tool in every rxtwin/templates*.json
# (templates.json, templates_site.json, templates_v2.json when it exists) must be in the artifact's copy.
mkdir -p "$WORK/check" && tar -xf "$WORK/artifact.tar" -C "$WORK/check" ./data/graph.json
"$PY" - "$WORK/check/data/graph.json" "$WORK/repo"/rxtwin/templates*.json <<'PY'
import json, sys
from pathlib import Path
have = set(json.load(open(sys.argv[1]))["templates"]["tools"])
missing = []
for f in sys.argv[2:]:
    tools = set(json.load(open(f)).get("tools", {}))
    print(f"{Path(f).name}: {len(tools)} tools, {len(tools - have)} missing from the artifact's data/graph.json")
    missing += sorted(tools - have)
sys.exit(f"not in the artifact: {missing}" if missing else 0)
PY
# Files under web/ that exist here but are not committed are not in the artifact (the workflow checks out git).
NEW="$(git -C "$ROOT" ls-files --others --exclude-standard -- web)"
if [ -n "$NEW" ]; then
  echo "not committed, so not in the artifact (commit them for Pages):"; printf '  %s\n' $NEW
else
  echo "every file under web/ in the working tree is committed"
fi

step "4. unpack under /rxtwin/ and serve"
mkdir -p "$WORK/site/rxtwin" "$WORK/root"
tar -xf "$WORK/artifact.tar" -C "$WORK/site/rxtwin"
PORT="$("$PY" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
"$PY" -m http.server "$PORT" --bind 127.0.0.1 --directory "$WORK/site" > "$WORK/server.log" 2>&1 &
SERVER=$!
for _ in $(seq 50); do
  kill -0 "$SERVER" 2>/dev/null || { cat "$WORK/server.log"; exit 1; }
  curl -fsS -o /dev/null "http://127.0.0.1:$PORT/rxtwin/" 2>/dev/null && break
  sleep 0.2
done
BASE="http://127.0.0.1:$PORT/rxtwin/"
echo "serving $BASE"

step "5. the judge's minute at $BASE (tests/e2e/minute.mjs)"
CHROME="${CHROME:-$(command -v google-chrome || command -v chromium || true)}"
[ -n "$CHROME" ] || { echo "needs Chrome (set CHROME=/path/to/chrome)"; exit 1; }
mkdir -p "$WORK/shots"
CHROME="$CHROME" node "$ROOT/tests/e2e/minute.mjs" "$BASE" "$WORK/shots" chrome > "$WORK/minute.json" 2> "$WORK/minute.err" \
  || { tail -20 "$WORK/minute.err"; exit 1; }
"$PY" - "$WORK/minute.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
bad = []
def want(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok: bad.append(what)
f = d["first"]
want(f["status"] in (200, 304) and any(c["verdict"] == "SAME_PLANT" for c in f["results"]),
     f"first screen: Fenwal verdict SAME_PLANT ({f['first_verdict_s']} s)")
want(f["engine"]["mode"] == "live", f"first screen goes live in the browser engine ({f['engine']})")
for where in ("/", "app/"):
    ids = d["presets"][where]["ids"]
    want({"fenwal-helene", "arteriocyte-terumo", "rocky-mount"} <= set(ids), f"presets on {where}: {', '.join(ids)}")
e = d["explorer"]
def v(edges):
    return sorted(x["version"] for x in edges if x["type"] == "MADE_AT" and x["setid"].startswith("ab19b011"))
want(e["present"] and v(e["edges_2025_11_25"]) == ["6"] and v(e["edges_2025_11_26"]) == ["7"],
     f"explorer date slider: ab19b011 version {v(e['edges_2025_11_25'])} on 2025-11-25, {v(e['edges_2025_11_26'])} on 2025-11-26")
c = d["console"]
want(c["present"] and c["create"]["refused"] == "true" and c["create"]["query_type"] == "w",
     f"console refuses CREATE (query type {c['create']['query_type']})")
want(c["detach"]["refused"] == "true", "console refuses DETACH DELETE")
want(c["read"]["refused"] != "true" and c["read"]["text"] != "", "console runs a read")
want(len(c["example_runs"]) == 5 and all(r["refused"] != "true" and r["text"] for r in c["example_runs"]),
     f"console: {len(c['example_runs'])} examples run")
for page, widths in d["pages"].items():
    for w, r in widths.items():
        log = r["log"]
        want(r["status"] in (200, 304) and not (log["console"] or log["pageErrors"] or log["http"]),
             f"page {page} at {w} px: status {r['status']}, no errors, no failed requests {log['http'] or ''}")
want(not d["errors"], f"no script errors {d['errors'] or ''}")
sys.exit(1 if bad else 0)
PY

step "6. qa's tests/e2e/test_judge_minute.py on the artifact (served at /)"
T="$WORK/tree"
mkdir -p "$T/tests/e2e" "$T/store" "$T/web"
cp "$ROOT/tests/e2e/test_judge_minute.py" "$ROOT/tests/e2e/minute.mjs" "$ROOT/tests/e2e/package.json" "$T/tests/e2e/"
ln -s "$ROOT/tests/e2e/node_modules" "$T/tests/e2e/node_modules"
cp "$ROOT/pytest.ini" "$T/"
ln -s "$WORK/repo/rxtwin" "$T/rxtwin"
cp "$WORK/repo/store/rxtwin.rl" "$T/store/"
tar -xf "$WORK/artifact.tar" -C "$T/web"
(cd "$T" && PYTHONPATH="$T" QA_SHOTS="$WORK/shots-root" "$PY" -m pytest -q -p no:cacheprovider -m slow tests/e2e/test_judge_minute.py)
echo "nothing was uploaded or published"
