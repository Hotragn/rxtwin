"""Export the store as a list of build steps, so another Relate engine can rebuild the same graph.

Relate WASM cannot open a .rl file. The browser worker (web/wasm) runs these steps in order with
`execute(cypher, params)`, and `rebuild_in_memory` runs the very same steps in Python. Each step is one
Cypher statement plus a batch of rows. Dates travel as ISO strings and are turned back into dates by the
statement itself, so no engine-specific value encoding is involved.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import relate

from . import site_templates, templates_v2
from .tools import DEFAULT_STORE, TEMPLATES_PATH

BATCH = 2000
SCHEMA = "rxtwin.graph/v1"


def _props(values: dict, types: dict) -> dict:
    out = {}
    for k, v in values.items():
        if v is None:
            continue
        if isinstance(v, datetime.date):
            types[k] = "date"
            v = v.isoformat()
        elif isinstance(v, list) and v and all(isinstance(x, datetime.date) for x in v):
            types[k] = "date[]"
            v = [x.isoformat() for x in v]
        out[k] = v
    return out


def _assignments(var: str, types: dict) -> str:
    sets = [f"{var} = row.p"]
    for k in sorted(types):
        if types[k] == "date":
            sets.append(f"{var}.`{k}` = date(row.p.`{k}`)")
        elif types[k] == "date[]":
            sets.append(f"{var}.`{k}` = [x IN row.p.`{k}` | date(x)]")
    return "SET " + ", ".join(sets)


def export_graph(store: str | Path | None = None) -> dict:
    store = Path(store or DEFAULT_STORE)
    conn = relate.connect(str(store), read_only=True)
    try:
        labels = sorted(r["label"] for r in conn.execute("CALL db.labels() YIELD label RETURN label").fetchall())
        steps = []
        counts = {"nodes": 0, "relationships": 0}
        for label in labels:
            types: dict = {}
            rows = [{"p": _props(dict(r["p"]), types)} for r in conn.execute(
                f"MATCH (n:`{label}`) WHERE size(labels(n)) = 1 RETURN properties(n) AS p ORDER BY n.id").fetchall()]
            steps.append({"cypher": f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:`{label}`) REQUIRE n.id IS UNIQUE", "rows": None})
            for i in range(0, len(rows), BATCH):
                steps.append({"cypher": f"UNWIND $rows AS row CREATE (n:`{label}`) {_assignments('n', types)}",
                              "rows": rows[i:i + BATCH]})
            counts["nodes"] += len(rows)
        groups: dict = defaultdict(list)
        group_types: dict = defaultdict(dict)
        for r in conn.execute(
            "MATCH (a)-[r]->(b) RETURN type(r) AS t, labels(a)[0] AS la, labels(b)[0] AS lb, a.id AS s, b.id AS e, properties(r) AS p "
            "ORDER BY t, la, lb, s, e").fetchall():
            key = (r["t"], r["la"], r["lb"])
            groups[key].append({"s": r["s"], "e": r["e"], "p": _props(dict(r["p"]), group_types[key])})
        for (t, la, lb), rows in sorted(groups.items()):
            rows.sort(key=lambda x: (x["s"], x["e"], json.dumps(x["p"], sort_keys=True)))
            for i in range(0, len(rows), BATCH):
                steps.append({"cypher": f"UNWIND $rows AS row MATCH (a:`{la}` {{id: row.s}}), (b:`{lb}` {{id: row.e}}) "
                                        f"CREATE (a)-[r:`{t}`]->(b) {_assignments('r', group_types[(t, la, lb)])}",
                              "rows": rows[i:i + BATCH]})
            counts["relationships"] += len(rows)
        version = conn.execute("CALL dbms.components() YIELD name, versions WHERE name = 'Relate' RETURN versions[0] AS v").fetchall()[0]["v"]
    finally:
        conn.close()
    body = {"schema": SCHEMA, "relate_version": version,
            "store_sha256": hashlib.sha256(store.read_bytes()).hexdigest(),
            "templates_sha256": hashlib.sha256(TEMPLATES_PATH.read_bytes()).hexdigest(),
            "site_sha256": site_templates.site_sha256(), "v2_sha256": templates_v2.v2_sha256(),
            "counts": counts, "templates": templates_v2.merged_spec(), "steps": steps}
    body["graph_sha256"] = hashlib.sha256(json.dumps(steps, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return body


def write_export(out: str | Path, store: str | Path | None = None) -> dict:
    body = export_graph(store)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return body


def rebuild_in_memory(graph: dict | str | Path):
    """Run the export's steps on a fresh in-memory store and return the writable connection."""
    if not isinstance(graph, dict):
        graph = json.loads(Path(graph).read_text(encoding="utf-8"))
    conn = relate.connect(":memory:")
    for step in graph["steps"]:
        conn.execute(step["cypher"], {"rows": step["rows"]} if step["rows"] is not None else {})
    return conn
