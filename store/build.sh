#!/usr/bin/env bash
# Rebuild store/rxtwin.rl from data/csv/*.csv with Relate 1.6.0. Single file store, typed by --graph-type.
# Usage: bash store/build.sh [output path]   (default store/rxtwin.rl)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-store/rxtwin.rl}"
C=data/csv
# capture first: relate panics when a reader such as grep -q closes the pipe early, and pipefail turns that into a failure
RV="$(relate --version 2>/dev/null || true)"
case "$RV" in *"Relate v1.6.0"*) ;; *) echo "need Relate 1.6.0, found: ${RV%%$'\n'*}" >&2; exit 1 ;; esac

args=()
add() {  # add FLAG TAG FILE, skipping header-only files (relate import refuses them)
  if [ "$(wc -l < "$C/$3")" -gt 1 ]; then args+=("$1" "$2=$C/$3"); fi
}
add --nodes Labeler labeler.csv
add --nodes Product product.csv
add --nodes Drug drug.csv
add --nodes Site site.csv
add --nodes Registrant registrant.csv
add --nodes Event event.csv
add --nodes Source source.csv
add --relationships LABELS labels.csv
add --relationships IS is.csv
add --relationships MADE_AT made_at.csv
add --relationships OTHER_OP other_op.csv
add --relationships REGISTERED_BY registered_by.csv
add --relationships SUBSTITUTE substitute.csv
add --relationships HIT hit.csv
for t in event site product labeler; do add --relationships ABOUT "about_$t.csv"; done

REPORT="$(dirname "$OUT")/import_report.json"  # next to the output, so a test build never touches the tracked report
TMP="$(dirname "$OUT")/.build.$$.rl"
relate import --graph-type --database "$TMP" "${args[@]}" > "$REPORT"
mv -f "$TMP" "$OUT"
python3 -c "import json,sys;r=json.load(open(sys.argv[1]));print('nodes',r['nodes'],'relationships',r['relationships']);print(json.dumps(r['nodes_by_label'],sort_keys=True));print(json.dumps(r['relationships_by_type'],sort_keys=True))" "$REPORT"
echo "wrote $OUT"
