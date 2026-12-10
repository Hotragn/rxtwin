"""python -m ingest [all|bulk|scope|dailymed|csv]   (all = fetch everything from scratch, then write data/csv)."""
import sys

from . import build_csv, dailymed, fetch_bulk, scope, sources

step = sys.argv[1] if len(sys.argv) > 1 else "all"
if step in ("all", "bulk"):
    fetch_bulk.run()
if step in ("all", "scope"):
    scope.build()
if step in ("all", "dailymed"):
    dailymed.run("all")
if step in ("all", "sources"):
    sources.run()
if step in ("all", "csv"):
    build_csv.build()
