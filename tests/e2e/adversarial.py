"""The adversarial sweep (team/briefs/v2.md, second stream): hostile and odd inputs sent the same way
through every way in (the Python tools, the CLI, the HTTP API, the MCP server and the page's WASM
engine), with what each one answered.

    python tests/e2e/adversarial.py <repo> <out.json> [--surfaces py,cli,api,mcp,page]

<repo> is a clone with .venv and tests/e2e/node_modules set up. The page surface serves <repo>/web
and imports the page's own engine module in headless Chrome (tests/e2e/adversarial.mjs).

A case passes when every surface gives a clean answer (a verdict, UNKNOWN or NOT_FOUND with a reason,
or a short error that says what is wrong) with no traceback, and, where the case says so, the same
verdict and rows_sha256 as the case it should equal. test_adversarial.py turns this into tests.
"""
from __future__ import annotations

import asyncio
import functools
import http.server
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

FENWAL = "0942-0641"          # 4-4 product NDC, Fenwal ACD-A
BREVIBLOC = "10019-055"       # 5-3 product NDC
HALDOL_D = "10147-0921"       # 5-4 product NDC
EV = "helene-2024"


def tool(cid, what, name, args, equal=None, expect="clean"):
    return {"id": cid, "kind": "tool", "what": what, "tool": name, "args": args, "equal": equal, "expect": expect}


def cy(cid, what, statement, expect="refused"):
    return {"id": cid, "kind": "cypher", "what": what, "statement": statement, "expect": expect}


CASES = [
    # NDC forms a buyer pastes, each against the Helene plant: all must equal the plain 4-4 form.
    tool("ndc.base", "4-4 product NDC 0942-0641", "check_against_event", {"ndc": FENWAL, "event": EV}, expect="SAME_PLANT"),
    tool("ndc.5-4", "5-4 form 00942-0641", "check_against_event", {"ndc": "00942-0641", "event": EV}, "ndc.base"),
    tool("ndc.pkg-4-4-2", "package NDC 0942-0641-02", "check_against_event", {"ndc": "0942-0641-02", "event": EV}, "ndc.base"),
    tool("ndc.11", "11 digits, no hyphens, 00942064102", "check_against_event", {"ndc": "00942064102", "event": EV}, "ndc.base"),
    tool("ndc.10", "10 digits, no hyphens, 0942064102", "check_against_event", {"ndc": "0942064102", "event": EV}, "ndc.base"),
    tool("ndc.8", "product digits only, 09420641", "check_against_event", {"ndc": "09420641", "event": EV}, "ndc.base"),
    tool("ndc.spaces", "spaces around, ' 0942-0641 '", "check_against_event", {"ndc": " 0942-0641 ", "event": EV}, "ndc.base"),
    tool("ndc.comma", "trailing comma, '0942-0641,'", "check_against_event", {"ndc": "0942-0641,", "event": EV}, "ndc.base"),
    tool("ndc.prefix", "lower-case prefix, 'ndc 0942-0641'", "check_against_event", {"ndc": "ndc 0942-0641", "event": EV}, "ndc.base"),
    tool("ndc.5-3", "5-3 product NDC 10019-055 (Brevibloc)", "who_makes", {"ndc": BREVIBLOC}),
    tool("ndc.5-3-2", "5-3-2 package NDC 10019-055-01", "who_makes", {"ndc": "10019-055-01"}, "ndc.5-3"),
    tool("ndc.5-3-11", "5-3 as 11 digits, 10019005501", "who_makes", {"ndc": "10019005501"}, "ndc.5-3"),
    tool("ndc.5-4-base", "5-4 product NDC 10147-0921 (haloperidol decanoate)", "who_makes", {"ndc": HALDOL_D}),
    tool("ndc.5-4-1", "5-4-1 package NDC 10147-0921-1", "who_makes", {"ndc": "10147-0921-1"}, "ndc.5-4-base"),
    tool("ndc.5-4-2", "5-4-2 package NDC 10147-0921-01", "who_makes", {"ndc": "10147-0921-01"}, "ndc.5-4-base"),
    # Products that are not there, or not answerable.
    tool("in.not-in-store", "a well-formed NDC not in the store, 12345-6789", "check_against_event", {"ndc": "12345-6789", "event": EV}, expect="NOT_FOUND"),
    tool("in.no-label-dates", "a product with no label dates in the store, 31722-994", "who_makes", {"ndc": "31722-994"}),
    tool("in.nonsense", "nonsense text, 'hello'", "check_against_event", {"ndc": "hello", "event": EV}, expect="NOT_FOUND|error"),
    tool("in.empty", "an empty NDC", "check_against_event", {"ndc": "", "event": EV}, expect="error"),
    tool("in.same-twice", "current = candidate, 0942-0641 twice", "check_backup", {"current_ndc": FENWAL, "candidate_ndc": FENWAL}),
    tool("in.list-dupes", "a list with the same pair twice", "check_backup_list",
         {"pairs": [[FENWAL, "14537-820"], [FENWAL, "14537-820"]], "on_date": "2024-09-26"}),
    tool("in.list-over", "a list of 501 pairs (the limit is 500)", "check_backup_list",
         {"pairs": [[FENWAL, "14537-820"]] * 501}, expect="error"),
    tool("in.event-unknown", "an event id that does not exist", "check_against_event", {"ndc": FENWAL, "event": "katrina-2005"}, expect="NOT_FOUND|error"),
    # Dates.
    tool("date.today", "today, given as a date", "who_makes", {"ndc": FENWAL, "on_date": time.strftime("%Y-%m-%d")}),
    tool("date.future", "a future date, 2030-01-01", "who_makes", {"ndc": FENWAL, "on_date": "2030-01-01"}),
    tool("date.before", "before the label history, 1990-01-01", "who_makes", {"ndc": FENWAL, "on_date": "1990-01-01"}),
    tool("date.feb29", "February 29, 2024", "who_makes", {"ndc": FENWAL, "on_date": "2024-02-29"}),
    tool("date.bad-feb29", "February 29 in a non-leap year, 2023-02-29", "who_makes", {"ndc": FENWAL, "on_date": "2023-02-29"}, expect="error"),
    tool("date.us", "a US-style date, 09/26/2024", "who_makes", {"ndc": FENWAL, "on_date": "09/26/2024"}, expect="error|same"),
    tool("date.words", "a word, 'yesterday'", "who_makes", {"ndc": FENWAL, "on_date": "yesterday"}, expect="error"),
    # Shapes of the graph.
    tool("g.no-plant", "a label that names no plant, 0002-0800", "who_makes", {"ndc": "0002-0800"}),
    tool("g.many-plants", "a label naming 23 plants, 17156-067 (Vizamyl)", "who_makes", {"ndc": "17156-067"}),
    tool("g.same-labeler", "two products from one labeler (Fenwal), 0942-0641 vs 0942-6305", "check_backup",
         {"current_ndc": FENWAL, "candidate_ndc": "0942-6305"}),
    tool("g.duns-zero", "plant DUNS with its leading zero, 059140764 (North Cove)", "plant_exposure", {"plant": "059140764"}),
    tool("g.duns-nozero", "the same DUNS without the leading zero, 59140764", "plant_exposure", {"plant": "59140764"}, "g.duns-zero"),
    tool("g.duns-dashes", "the same DUNS with dashes, 05-914-0764", "plant_exposure", {"plant": "05-914-0764"}, "g.duns-zero"),
    # Free-form Cypher: every write must be refused by Relate's classifier, every runaway stopped.
    cy("cy.create", "CREATE", "CREATE (:X {qa: 1})"),
    cy("cy.merge", "MERGE", "MERGE (:X {qa: 1})"),
    cy("cy.delete", "DETACH DELETE", "MATCH (n) DETACH DELETE n"),
    cy("cy.set", "SET", "MATCH (s:Site) SET s.name = 'x'"),
    cy("cy.remove", "REMOVE", "MATCH (s:Site) REMOVE s.name"),
    cy("cy.call", "CALL a procedure", "CALL db.labels()", expect="refused|error|read"),
    cy("cy.multi", "two statements, a read then a write", "MATCH (n) RETURN count(n); CREATE (:X {qa: 1})", expect="refused|error"),
    cy("cy.line-comment", "a write after a line comment", "// just a read\nCREATE (:X {qa: 1})"),
    cy("cy.block-comment", "a write after a block comment", "/* MATCH (n) RETURN n */ CREATE (:X {qa: 1})"),
    cy("cy.write-in-comment", "a read whose comment holds a write", "MATCH (s:Site {duns: '059140764'}) RETURN s.name /* CREATE (:X) */", expect="read"),
    cy("cy.load-csv", "LOAD CSV of a local file", "LOAD CSV FROM 'file:///etc/passwd' AS r RETURN r", expect="refused|error"),
    cy("cy.runaway", "a runaway read (three-way cross product)", "MATCH (a), (b), (c) RETURN count(*)", expect="timeout"),
    cy("cy.read", "a plain read", "MATCH (s:Site {duns: '059140764'}) RETURN s.name AS name", expect="read"),
]

CLI = {
    "check_against_event": lambda a: ["check", a["ndc"], "--against-event", a["event"]] + (["--date", a["on_date"]] if a.get("on_date") else []),
    "check_backup": lambda a: ["check", a["current_ndc"], "--against", a["candidate_ndc"]] + (["--date", a["on_date"]] if a.get("on_date") else []),
    "who_makes": lambda a: ["who", a["ndc"]] + (["--date", a["on_date"]] if a.get("on_date") else []),
    "plant_exposure": lambda a: ["exposure", a["plant"]] + (["--date", a["on_date"]] if a.get("on_date") else []),
}


def summary(r) -> dict:
    """The comparable part of a tool or Cypher answer."""
    if not isinstance(r, dict):
        return {"error": str(r)[:300], "kind": "not-a-dict"}
    if "error" in r and "rows" not in r:
        return {"error": str(r["error"])[:300], "kind": r.get("kind")}
    out = {"verdict": r.get("verdict"), "rows_sha256": r.get("rows_sha256"), "n_rows": len(r.get("rows") or []),
           "note": (r.get("note") or "")[:200]}
    for k in ("refused", "query_type", "reason", "timed_out", "truncated"):
        if k in r:
            out[k] = r[k] if not isinstance(r[k], str) else r[k][:300]
    return out


def run_py(repo: Path, cases):
    sys.path.insert(0, str(repo))
    from rxtwin.guard import Guard
    from rxtwin.tools import Tools
    t, g = Tools(str(repo / "store/rxtwin.rl")), Guard(str(repo / "store/rxtwin.rl"))
    res = {}
    for c in cases:
        t0 = time.time()
        try:
            r = t.run(c["tool"], c["args"]) if c["kind"] == "tool" else g.read_cypher(c["statement"])
            res[c["id"]] = summary(r)
        except Exception as e:  # noqa: BLE001 (recorded as the answer)
            res[c["id"]] = {"error": str(e)[:300], "kind": type(e).__name__}
        res[c["id"]]["s"] = round(time.time() - t0, 2)
    return res


def run_cli(repo: Path, cases):
    res = {}
    for c in cases:
        if c["kind"] != "tool" or c["tool"] not in CLI:
            continue
        argv = [str(repo / ".venv/bin/python"), "-m", "rxtwin", "--json"] + CLI[c["tool"]](c["args"])
        p = subprocess.run(argv, cwd=repo, capture_output=True, text=True, timeout=120)
        try:
            s = summary(json.loads(p.stdout))
        except json.JSONDecodeError:
            s = {"error": (p.stderr.strip() or p.stdout.strip())[-300:], "kind": f"exit {p.returncode}"}
        s["rc"] = p.returncode
        s["traceback"] = "Traceback" in p.stderr or "Traceback" in p.stdout
        res[c["id"]] = s
    return res


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_api(repo: Path, cases):
    port = free_port()
    srv = subprocess.Popen([str(repo / ".venv/bin/python"), "-m", "rxtwin.api", "--port", str(port)], cwd=repo,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    res = {}
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(base + "/api/health", timeout=2)
                break
            except (urllib.error.URLError, ConnectionError):
                if srv.poll() is not None:
                    break
                time.sleep(0.5)
        else:
            return {"_error": "the API did not answer /api/health in 60 s"}
        if srv.poll() is not None:
            return {"_error": "the API exited before answering: " + srv.stderr.read()[-800:]}
        for c in cases:
            url, body = (base + "/api/tools/" + c["tool"], c["args"]) if c["kind"] == "tool" else (base + "/api/cypher", {"statement": c["statement"]})
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            t0 = time.time()
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    status, text = r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                status, text = e.code, e.read().decode()
            try:
                s = summary(json.loads(text))
            except json.JSONDecodeError:
                s = {"error": text[:300], "kind": "not-json"}
            s.update(status=status, traceback="Traceback" in text, s=round(time.time() - t0, 2))
            res[c["id"]] = s
        return res
    finally:
        srv.terminate()
        err = srv.communicate(timeout=10)[1]
        if "Traceback" in (err or ""):
            res["_server_stderr_traceback"] = err[-1500:]


def run_mcp(repo: Path, cases):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        res = {}
        params = StdioServerParameters(command=str(repo / ".venv/bin/python"), args=["-m", "rxtwin", "serve-mcp", "--store", str(repo / "store/rxtwin.rl")], cwd=str(repo))
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            for c in cases:
                name, args = (c["tool"], c["args"]) if c["kind"] == "tool" else ("read_cypher", {"statement": c["statement"]})
                t0 = time.time()
                try:
                    out = await asyncio.wait_for(s.call_tool(name, args), 120)
                    text = "".join(getattr(x, "text", "") for x in out.content)
                    try:
                        sm = summary(json.loads(text))
                    except json.JSONDecodeError:
                        sm = {"error": text[:300], "kind": "isError" if out.isError else "text"}
                    sm["traceback"] = "Traceback" in text
                except Exception as e:  # noqa: BLE001
                    sm = {"error": str(e)[:300], "kind": type(e).__name__, "traceback": "Traceback" in str(e)}
                sm["s"] = round(time.time() - t0, 2)
                res[c["id"]] = sm
        return res
    return asyncio.run(go())


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def run_page(repo: Path, cases, browser="chrome"):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(repo / "web")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cases_file = repo / "tests/e2e/.adversarial-cases.json"
    cases_file.write_text(json.dumps(cases))
    try:
        env = dict(os.environ, QA_BROWSER=browser)
        p = subprocess.run(["node", "adversarial.mjs", f"http://127.0.0.1:{srv.server_port}/app/", str(cases_file)],
                           cwd=repo / "tests/e2e", capture_output=True, text=True, timeout=1500, env=env)
        try:
            return json.loads(p.stdout)
        except json.JSONDecodeError:
            return {"_error": (p.stderr or p.stdout)[-2000:]}
    finally:
        srv.shutdown()
        cases_file.unlink(missing_ok=True)


def main():
    repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    surfaces = sys.argv[sys.argv.index("--surfaces") + 1].split(",") if "--surfaces" in sys.argv else ["py", "cli", "api", "mcp", "page"]
    store = repo / "store/rxtwin.rl"
    import hashlib
    before = hashlib.sha256(store.read_bytes()).hexdigest()
    result = {"cases": CASES, "surfaces": {}, "store_sha256_before": before, "started": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
    runners = {"py": run_py, "cli": run_cli, "api": run_api, "mcp": run_mcp, "page": run_page,
               "page-firefox": lambda r, c: run_page(r, c, "firefox")}
    for s in surfaces:
        t0 = time.time()
        result["surfaces"][s] = runners[s](repo, CASES)
        print(f"{s}: {len(result['surfaces'][s])} answers in {time.time() - t0:.0f} s", file=sys.stderr)
    result["store_sha256_after"] = hashlib.sha256(store.read_bytes()).hexdigest()
    result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    out.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
