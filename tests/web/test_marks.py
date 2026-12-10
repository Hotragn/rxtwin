"""The pen loops on the label images cross no printed pixel.

Serves the repo root, opens tests/web/marks_check.html in headless Chrome, and reads the counts the
page POSTs back. Skips when no Chrome or Chromium is installed.
"""

import http.server
import json
import queue
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHROME = next((p for p in (shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser")) if p), None)


def run_page(timeout=60):
    results = queue.Queue()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(ROOT), **k)

        def log_message(self, *a):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            self.send_response(204)
            self.end_headers()
            results.put(json.loads(body))

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/tests/web/marks_check.html"
    chrome = subprocess.Popen(
        [CHROME, "--headless", "--no-sandbox", "--disable-gpu", "--remote-debugging-port=0", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        return results.get(timeout=timeout)
    finally:
        chrome.kill()
        chrome.wait()
        server.shutdown()


@pytest.mark.skipif(CHROME is None, reason="needs Chrome or Chromium")
def test_pen_loops_cross_no_printed_pixel():
    lines = run_page()
    assert len(lines) >= 2, lines  # the v6 and v7 loops on the opening label
    for line in lines:
        fields = dict(f.split("=", 1) for f in line.split() if "=" in f)
        assert int(fields["painted"]) > 1000, line
        assert fields["dark_under_stroke"] == "0", line
