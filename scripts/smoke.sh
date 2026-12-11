#!/usr/bin/env bash
# Check a running RxTwin server: the API answers, the Fenwal check gives SAME_PLANT, a write is refused,
# and the static site is served. Works against docker run, docker compose and make serve.
# Usage: bash scripts/smoke.sh [base url]   (default http://127.0.0.1:8000)
set -uo pipefail
BASE="${1:-http://127.0.0.1:8000}"
fail=0
check() {  # check NAME EXPECTED_STATUS METHOD PATH [JSON BODY] [TEXT THE BODY MUST CONTAIN]
  local name="$1" want="$2" method="$3" path="$4" body="${5:-}" must="${6:-}" out code
  out="$(mktemp)"
  if [ -n "$body" ]; then
    code="$(curl -s -o "$out" -w '%{http_code}' -X "$method" -H 'Content-Type: application/json' --data "$body" "$BASE$path")"
  else
    code="$(curl -s -o "$out" -w '%{http_code}' -X "$method" "$BASE$path")"
  fi
  if [[ "$code" == $want ]] && { [ -z "$must" ] || grep -q -- "$must" "$out"; }; then
    echo "ok    $name ($code)"
  else
    echo "FAIL  $name: status $code, wanted $want${must:+ and the text $must}"; head -c 300 "$out"; echo; fail=1
  fi
  rm -f "$out"
}
check "health"                 200   GET  /api/health
check "tool list"              200   GET  /api/tools "" check_against_event
check "Fenwal vs Helene"       200   POST /api/tools/check_against_event '{"ndc":"0942-0641","event":"helene-2024","on_date":"2024-09-26"}' SAME_PLANT
check "write refused"          200   POST /api/cypher '{"statement":"CREATE (:Site {id:\"X\"})"}' '"refused":true'
check "API docs"               200   GET  /api/docs
check "story page"             200   GET  / "" "<html"
check "workspace page"         200   GET  /app/ "" "<html"
check "graph export"           200   GET  /data/graph.json
exit $fail
