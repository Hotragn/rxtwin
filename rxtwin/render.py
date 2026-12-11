"""Plain-text answers for the terminal: what `python -m rxtwin` prints for each tool result.

The tools return JSON (rows, verdict, note, rows_sha256); this module only turns that into short tables and one-line
paths. It computes nothing.
"""
from __future__ import annotations

START_LABEL = {"MADE_AT": "Product", "OTHER_OP": "Product", "IS": "Product", "LABELS": "Labeler",
               "REGISTERED_BY": "Site", "HIT": "Event", "SUBSTITUTE": "Drug", "ABOUT": "Source"}


def format_path(nodes: list[dict], rels: list[dict]) -> str:
    """One line per path: (Label key name) -[TYPE ...]-> (Label key name)."""
    if not nodes:
        return "(no path)"
    parts = [_node(nodes[0])]
    for left, rel, right in zip(nodes, rels, nodes[1:]):
        detail = rel["type"]
        if rel.get("version") is not None:
            to = "now" if rel.get("to") == "9999-12-31" else rel.get("to")
            detail += f" label {rel.get('setid')} v{rel['version']}, {rel.get('from')} to {to}"
        forward = START_LABEL.get(rel["type"]) == left["label"]
        parts.append(f"-[{detail}]->" if forward else f"<-[{detail}]-")
        parts.append(_node(right))
    return " ".join(parts)


def _node(n: dict) -> str:
    key = n["key"]
    if n["label"] in ("Site", "Registrant") and key[:1] in ("S", "R"):
        key = "DUNS " + key[1:]
    return f"({n['label']} {key}{', ' + n['name'] if n.get('name') else ''})"


def print_rows(rows, columns):
    if not rows:
        print("  (none)")
        return
    widths = {c: max(len(c), *(len(str(r.get(c, "") if r.get(c) is not None else "")) for r in rows)) for c in columns}
    print("  " + "  ".join(c.ljust(widths[c]) for c in columns))
    for r in rows:
        print("  " + "  ".join(str(r.get(c) if r.get(c) is not None else "").ljust(widths[c]) for c in columns))


def show(result: dict) -> None:
    tool, rows = result["tool"], result["rows"]
    if "verdict" in result:
        print(f"Verdict: {result['verdict']}")
    if "status" in result:
        print(f"Status: {result['status']}")
    if result.get("note"):
        print(result["note"])
    if tool in ("check_backup", "check_against_event"):
        if rows:
            r = rows[0]
            print(f"On date: {r['on_date']}")
        for r in rows:
            print(f"  {r['fact']} ({r['side']}): {format_path(r['nodes'], r['rels'])}")
    elif tool == "check_backup_list":
        print_rows([r for i, r in enumerate(rows) if i == 0 or rows[i - 1]["pair"] != r["pair"]],
                    ["pair", "current_input", "candidate_input", "current_labeler", "candidate_labeler", "verdict"])
    elif tool == "nearest_independent_source":
        if rows:
            print(f"On date: {rows[0]['on_date']}. Avoided plants: {', '.join(rows[0]['avoid_sites']) or 'none'}. "
                  f"Avoided registrants: {', '.join(rows[0]['avoid_registrants']) or 'none'}.")
        for r in rows:
            if r["candidate_ndc"]:
                print(f"  {r['hops']} hops: {format_path(r['nodes'], r['rels'])}  [{r['candidate_labeler']}]")
    elif tool == "who_makes":
        print_rows(rows if result["status"] == "NAMED" else [], ["ndc", "labeler", "site_duns", "site_name", "registrant", "setid", "version", "from", "to"])
    elif tool == "plant_exposure":
        print(f"{len({r['ndc'] for r in rows})} products from {len({r['labeler'] for r in rows})} labelers name this plant.")
        print_rows(rows, ["site_duns", "ndc", "product", "labeler", "setid", "version", "from", "to"])
    elif tool == "label_history":
        print_rows(rows, ["setid", "version", "from", "to", "role", "site_duns", "site_name", "ops"])
    elif tool == "find_product":
        print_rows(rows, ["ndc", "name", "labeler", "drug_id"])
    elif tool == "plants_you_cant_lose":
        print_rows(rows, ["drug_id", "site_duns", "site_name", "labelers", "products", "products_no_factory", "substitutes", "plant_drugs", "down"])
    elif tool == "outage_impact":
        print_rows(rows, ["ndc", "product", "labeler", "verdict", "candidate_ndc", "candidate_labeler", "hops"])
    elif tool == "check_list":
        if rows:
            print(f"On date: {rows[0]['on_date']}")
        print_rows([{**r, "plants": ", ".join(p["duns"] for p in r["plants"])} for r in rows],
                    ["line", "input", "ndc", "labeler", "status", "plants"] + (["exposure"] if any(r["exposure"] for r in rows) else []))
    elif tool == "store_summary":
        print_rows(rows, ["measure", "on_date", "key", "name", "value"])
    elif tool == "drug_labelers":
        print_rows(rows, ["drug_id", "labelers", "labeler", "labeler_duns", "products"])
    elif tool == "lookup_product":
        print_rows(rows, ["ndc", "name", "labeler", "labeler_duns", "drug_id", "label_in_force", "plants"])
    print(f"rows_sha256: {result['rows_sha256']}  ({result['template_id']})")
