#!/usr/bin/env bash
# Run the Dockerfile's steps on a machine without Docker, as closely as a shell can:
# stage only the files the image copies, install Relate with the same script, build a fresh venv from
# requirements.txt, make the store unwritable, start the server the way the image's CMD does, run the image's
# healthcheck command, then scripts/smoke.sh. Finally check that the store's bytes did not change.
# Usage: bash scripts/image-rehearsal.sh [port]   (default: a free port the OS picks). Leaves nothing in the repo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${1:-$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')}"
if python3 -c "import socket,sys; s=socket.socket(); sys.exit(s.connect_ex(('127.0.0.1', $PORT)) != 0)"; then
  echo "port $PORT is already in use by another program; pick another" >&2; exit 1
fi
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/rxtwin-image.XXXX")"
echo "stage: $STAGE"
step() { echo "== $*"; }

step "1. copy what the image copies (Dockerfile COPY lines)"
mkdir -p "$STAGE/srv/store"
cp "$ROOT/pyproject.toml" "$STAGE/srv/"
cp -r "$ROOT/rxtwin" "$ROOT/web" "$STAGE/srv/"
cp "$ROOT/store/rxtwin.rl" "$STAGE/srv/store/"
find "$STAGE/srv" -name __pycache__ -prune -exec rm -r {} + -o -name node_modules -prune -exec rm -r {} +
BEFORE="$(sha256sum "$STAGE/srv/store/rxtwin.rl" | cut -c1-64)"

step "2. Relate 1.6.0 with scripts/install-relate.sh (clean PATH, as in the image's first stage)"
env -i HOME="$STAGE/home" PATH=/usr/local/bin:/usr/bin:/bin bash "$ROOT/scripts/install-relate.sh" "$STAGE/opt/relate/bin"

step "3. a fresh venv from requirements.txt (the image's second stage)"
python3 -m venv "$STAGE/opt/venv"
"$STAGE/opt/venv/bin/pip" install -q --no-cache-dir -r "$ROOT/requirements.txt"

step "4. make the store and its folder unwritable (in the image they belong to root)"
chmod a-w "$STAGE/srv/store/rxtwin.rl" "$STAGE/srv/store"

step "5. start the server as the image's CMD does"
cd "$STAGE/srv"
env -i HOME="$STAGE/home" PATH="$STAGE/opt/venv/bin:$STAGE/opt/relate/bin:/usr/bin:/bin" \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE/srv" \
  RXTWIN_STORE="$STAGE/srv/store/rxtwin.rl" RXTWIN_WEB="$STAGE/srv/web" \
  uvicorn rxtwin.api:app --host 127.0.0.1 --port "$PORT" --proxy-headers > "$STAGE/server.log" 2>&1 &
PID=$!
trap 'kill $PID 2>/dev/null || true; chmod u+w "$STAGE/srv/store" "$STAGE/srv/store/rxtwin.rl" 2>/dev/null || true' EXIT
for i in $(seq 1 40); do  # only our own process counts: stop waiting the moment it exits
  kill -0 $PID 2>/dev/null || break
  curl -s -o /dev/null "http://127.0.0.1:$PORT/api/health" && break
  sleep 0.5
done
if ! kill -0 $PID 2>/dev/null; then echo "the server did not start:"; tail -20 "$STAGE/server.log"; exit 1; fi

step "6. the image's healthcheck command"
"$STAGE/opt/venv/bin/python" -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:$PORT/api/health', timeout=4).status == 200 else 1)" \
  && echo "healthcheck: healthy" || { echo "healthcheck: unhealthy"; exit 1; }

step "7. scripts/smoke.sh"
bash "$ROOT/scripts/smoke.sh" "http://127.0.0.1:$PORT"; SMOKE=$?

step "8. the store's bytes did not change"
AFTER="$(sha256sum "$STAGE/srv/store/rxtwin.rl" | cut -c1-64)"
[ "$BEFORE" = "$AFTER" ] && echo "store unchanged: ${AFTER:0:16}" || { echo "STORE CHANGED"; exit 1; }
exit $SMOKE
