"""Repo paths. Everything is relative to the repo root, so a fresh clone works anywhere."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
CSV = os.path.join(DATA, "csv")
DERIVED = os.path.join(DATA, "derived")
SPL = os.path.join(RAW, "spl")          # current SPL XML, <setid>.xml
HIST = os.path.join(RAW, "history")     # DailyMed history.json, <setid>.json
SPLV = os.path.join(RAW, "splv")        # older versions, <setid>_v<N>.xml
ATC = os.path.join(RAW, "atc")
SRC = os.path.join(RAW, "sources")
