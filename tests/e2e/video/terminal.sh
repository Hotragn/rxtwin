#!/bin/bash
# The video's terminal shots, recorded for real: asciinema records the command as it runs, agg draws the
# recording, FFmpeg makes a 1920x1080, 30 fps H.264 clip to cut beside record.mjs's browser clips.
#   bash tests/e2e/video/terminal.sh <clean clone with make setup done> <out dir> <minute-run-chrome.json>
# The relate command is the one the page's "Copy relate command" gives for the Fenwal preset on /app/,
# read from the judge's-minute run of the same build (presets.app/.runs.fenwal-helene[0].relate_command).
# Time: agg shortens any pause in the output to 2 s (--idle-time-limit 2), so make numbers' 18 s of work shows
# as 2 s; the last frame is held 6 s. Nothing else is changed: the text is what the commands printed.
set -euo pipefail
REPO=$(cd "$1" && pwd); OUT=$(mkdir -p "$2" && cd "$2" && pwd); RUN=$3
CMD=$(python3 -c "import json,sys; c=json.load(open(sys.argv[1]))['presets']['app/']['runs']['fenwal-helene'][0]; print(c['relate_command']); print(c['hash'], file=sys.stderr)" "$RUN" 2>"$OUT/page-hash.txt")
HASH=".venv/bin/python -c 'import sys, json; from rxtwin.tools import rows_sha256; print(\"rows_sha256\", rows_sha256([json.loads(l) for l in sys.stdin if l.startswith(\"{\")]))'"

clip() {  # name, shell text to show and run
  local name=$1 cmd=$2
  printf '%s\n' "$cmd" > "$OUT/$name.cmd"
  (cd "$REPO" && PATH="$REPO/.venv/bin:$PATH" asciinema rec -q --overwrite --cols 160 --rows 40 \
     -c "bash -c 'printf \"\\\$ %s\\n\" \"\$(cat $OUT/$name.cmd)\"; source $OUT/$name.cmd; sleep 3'" "$OUT/$name.cast")
  agg --font-size 20 --theme github-light --idle-time-limit 2 "$OUT/$name.cast" "$OUT/$name.gif"
  ffmpeg -v error -y -i "$OUT/$name.gif" -vf "tpad=stop_mode=clone:stop_duration=6,fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=white,format=yuv420p" \
    -c:v libx264 -preset medium -crf 18 -r 30 "$OUT/$name.mp4"
  echo "$OUT/$name.mp4"
}

# 1b. The same query with Relate's own command line: rows, then their hash (the page showed it in its How box).
clip 01b-relate-cli "$CMD | tee /dev/stderr | $HASH"
echo "page hash for the same call: $(cat "$OUT/page-hash.txt")"
# 5a. make numbers recomputes every number on the site and in the README.
clip 06-make-numbers "make numbers 2>&1 | tail -4"
