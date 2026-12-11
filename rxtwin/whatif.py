"""Take a plant offline without touching the store: the Python form of the browser's whatIf.

The graph is rebuilt in memory from the export, an Event and a HIT edge are written inside a
transaction, the probes run, and the transaction is rolled back. The probes then run again.
"""
from __future__ import annotations

import re
from pathlib import Path

from .export import export_graph, rebuild_in_memory
from .rerun import run_with_params
from .tools import ToolInputError, Tools, _date

WHATIF_EVENT = "whatif"


def _plant(duns) -> str:
    plant = re.sub(r"[\s-]", "", str(duns or ""))
    plant = plant[1:] if re.fullmatch(r"[Ss]\d+", plant) else plant
    plant = plant.zfill(9)
    if not re.fullmatch(r"\d{9}", plant):
        raise ToolInputError("duns must be a DUNS number")
    return plant


def what_if_on(conn, duns: str, on_date: str | None = None, probes: list[dict] | None = None,
               today: str | None = None) -> dict:
    """Run the what-if on an open, writable in-memory connection. Everything it writes is rolled back,
    so the same connection can serve the next call."""
    import datetime
    today = today or datetime.date.today().isoformat()
    date = _date(on_date, "today", today)
    plant = _plant(duns)
    tools = Tools(conn=conn, today=today)
    conn.autocommit = False
    during = []
    try:
        n = conn.execute(
            "MATCH (s:Site {duns: $duns}) CREATE (e:Event {id: $id, name: $name, date: date($d)})-[:HIT {from: date($d)}]->(s) "
            "RETURN count(s) AS n",
            {"duns": plant, "id": WHATIF_EVENT, "name": f"What if plant {plant} went offline on {date}", "d": date},
        ).fetchall()
        if not n or n[0]["n"] == 0:
            raise ToolInputError(f"no plant with DUNS {plant} in the store")
        for probe in probes or []:
            during.append(run_with_params(tools, probe["tool"], probe.get("args", {})))
    finally:
        conn.rollback()
        conn.autocommit = True
    after = [run_with_params(tools, p["tool"], p.get("args", {})) for p in probes or []]
    return {"event": WHATIF_EVENT, "duns": plant, "on_date": date, "during": during, "after": after, "rolled_back": True}


def what_if(duns: str, on_date: str | None = None, probes: list[dict] | None = None,
            store: str | Path | None = None, graph: dict | None = None, today: str | None = None) -> dict:
    conn = rebuild_in_memory(graph or export_graph(store))
    try:
        return what_if_on(conn, duns, on_date, probes, today)
    finally:
        conn.close()
