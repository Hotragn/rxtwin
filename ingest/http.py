"""Polite cached HTTP. One rate limit per host, retries with backoff, and a file cache so a run can stop and resume.

A cached 404 is kept as <cache>.404 so we do not ask again. Every live fetch is logged to data/raw/fetch_log.jsonl
with the URL, the UTC time and the byte count, which data/SOURCES.md is built from."""
import json
import os
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

from . import paths

UA = "rxtwin-ingest/1.0 (research; cached, about 3 requests per second)"
RATE = {"dailymed.nlm.nih.gov": 4.0, "rxnav.nlm.nih.gov": 8.0}  # requests per second
_last = {}
_lock = threading.Lock()


def _wait(host):
    rps = RATE.get(host)
    if not rps:
        return
    with _lock:
        now = time.monotonic()
        nxt = _last.get(host, 0.0) + 1.0 / rps
        if nxt > now:
            time.sleep(nxt - now)
        _last[host] = time.monotonic()


def log_fetch(url, nbytes, status=200):
    os.makedirs(paths.RAW, exist_ok=True)
    with _lock, open(os.path.join(paths.RAW, "fetch_log.jsonl"), "a") as f:
        f.write(json.dumps({"url": url, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "bytes": nbytes, "status": status}) + "\n")


def get(url, cache=None, tries=5, timeout=30, refresh=False):
    """Return the body as bytes, or None for a 404 (or after every retry failed)."""
    if cache and not refresh:
        if os.path.exists(cache):
            with open(cache, "rb") as f:
                return f.read()
        if os.path.exists(cache + ".404"):
            return None
    host = urlparse(url).netloc
    last = None
    for i in range(tries):
        _wait(host)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            log_fetch(url, len(body))
            if cache:
                os.makedirs(os.path.dirname(cache), exist_ok=True)
                tmp = "%s.part.%d.%d" % (cache, os.getpid(), threading.get_ident())
                with open(tmp, "wb") as f:
                    f.write(body)
                os.replace(tmp, cache)
            return body
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                log_fetch(url, 0, 404)
                if cache:
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    open(cache + ".404", "w").close()
                return None
            time.sleep(3 * (i + 1) if e.code != 429 else 30)
        except Exception as e:  # network errors, timeouts
            last = e
            time.sleep(3 * (i + 1))
    print("FAILED", url, last, flush=True)
    return None
