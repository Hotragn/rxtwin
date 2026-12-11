"""python -m rxtwin: the typed tools from a terminal.

Every command prints a short readable answer. Add --json for the full tool result
(the same JSON the MCP server and the browser return, with rows_sha256).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .tools import DEFAULT_STORE, ToolInputError, Tools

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


def _print_rows(rows, columns):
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
        _print_rows([r for i, r in enumerate(rows) if i == 0 or rows[i - 1]["pair"] != r["pair"]],
                    ["pair", "current_input", "candidate_input", "current_labeler", "candidate_labeler", "verdict"])
    elif tool == "nearest_independent_source":
        if rows:
            print(f"On date: {rows[0]['on_date']}. Avoided plants: {', '.join(rows[0]['avoid_sites']) or 'none'}. "
                  f"Avoided registrants: {', '.join(rows[0]['avoid_registrants']) or 'none'}.")
        for r in rows:
            if r["candidate_ndc"]:
                print(f"  {r['hops']} hops: {format_path(r['nodes'], r['rels'])}  [{r['candidate_labeler']}]")
    elif tool == "who_makes":
        _print_rows(rows if result["status"] == "NAMED" else [], ["ndc", "labeler", "site_duns", "site_name", "registrant", "setid", "version", "from", "to"])
    elif tool == "plant_exposure":
        print(f"{len({r['ndc'] for r in rows})} products from {len({r['labeler'] for r in rows})} labelers name this plant.")
        _print_rows(rows, ["site_duns", "ndc", "product", "labeler", "setid", "version", "from", "to"])
    elif tool == "label_history":
        _print_rows(rows, ["setid", "version", "from", "to", "role", "site_duns", "site_name", "ops"])
    elif tool == "find_product":
        _print_rows(rows, ["ndc", "name", "labeler", "drug_id"])
    elif tool == "plants_you_cant_lose":
        _print_rows(rows, ["drug_id", "site_duns", "site_name", "labelers", "products", "products_no_factory", "substitutes", "plant_drugs", "down"])
    elif tool == "outage_impact":
        _print_rows(rows, ["ndc", "product", "labeler", "verdict", "candidate_ndc", "candidate_labeler", "hops"])
    elif tool == "check_list":
        if rows:
            print(f"On date: {rows[0]['on_date']}")
        _print_rows([{**r, "plants": ", ".join(p["duns"] for p in r["plants"])} for r in rows],
                    ["line", "input", "ndc", "labeler", "status", "plants"] + (["exposure"] if any(r["exposure"] for r in rows) else []))
    elif tool == "store_summary":
        _print_rows(rows, ["measure", "on_date", "key", "name", "value"])
    elif tool == "drug_labelers":
        _print_rows(rows, ["drug_id", "labelers", "labeler", "labeler_duns", "products"])
    elif tool == "lookup_product":
        _print_rows(rows, ["ndc", "name", "labeler", "labeler_duns", "drug_id", "label_in_force", "plants"])
    print(f"rows_sha256: {result['rows_sha256']}  ({result['template_id']})")


def read_pairs(path: str) -> list[list[str]]:
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.reader(fh) if r and any(c.strip() for c in r)]
    if rows and not any(ch.isdigit() for ch in rows[0][0]):
        rows = rows[1:]
    return [[r[0], r[1]] for r in rows]


def read_ndcs(items: list[str]) -> list[str]:
    """NDCs from the command line, or from one file holding them (one a line, commas also split)."""
    if len(items) == 1 and Path(items[0]).is_file():
        return [x for x in Path(items[0]).read_text(encoding="utf-8").replace(",", "\n").splitlines() if x.strip()]
    return items


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m rxtwin", description="RxTwin: different company, same plant.")
    p.add_argument("--store", default=str(DEFAULT_STORE), help="the Relate store (default: store/rxtwin.rl)")
    p.add_argument("--json", action="store_true", help="print the full tool result as JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="compare a product with a backup, or with an event's plants")
    c.add_argument("ndc")
    g = c.add_mutually_exclusive_group(required=True)
    g.add_argument("--against", metavar="NDC", help="the backup product")
    g.add_argument("--against-event", metavar="EVENT", help="an event id, e.g. helene-2024")
    c.add_argument("--date")
    b = sub.add_parser("backup-list", help="check a CSV of current,backup NDC pairs")
    b.add_argument("csv")
    b.add_argument("--date")
    w = sub.add_parser("who", help="factories a product's label names")
    w.add_argument("ndc")
    w.add_argument("--date")
    e = sub.add_parser("exposure", help="products whose label names a plant")
    e.add_argument("plant", help="DUNS or part of the plant name")
    e.add_argument("--date")
    n = sub.add_parser("nearest", help="nearest independent source")
    n.add_argument("ndc")
    n.add_argument("--date")
    n.add_argument("--avoid-event")
    n.add_argument("--limit", type=int, default=20)
    h = sub.add_parser("history", help="label versions and the sites each named")
    h.add_argument("ndc")
    f = sub.add_parser("find", help="find products by name, labeler or NDC")
    f.add_argument("text")
    f.add_argument("--limit", type=int, default=10)
    pl = sub.add_parser("plants", help="plants you can't lose: drugs with one named factory")
    pl.add_argument("--date")
    pl.add_argument("--limit", type=int, default=50)
    pl.add_argument("--avoid-event")
    o = sub.add_parser("outage", help="every product an event's plants make, and its nearest independent source")
    o.add_argument("event")
    o.add_argument("--date")
    ls = sub.add_parser("list", help="check up to 50 NDCs at once, against a date, an event or a plant (v2)")
    ls.add_argument("ndcs", nargs="+", help="NDCs, or one file with one NDC per line (commas also split)")
    ls.add_argument("--date")
    ls.add_argument("--event")
    ls.add_argument("--plant", help="a plant's DUNS")
    sm = sub.add_parser("summary", help="counts over the whole store on a date (v2)")
    sm.add_argument("measure", help="totals, products_in_force, products_naming_a_plant, products_naming_no_plant, "
                                    "top_plants, top_labelers, top_drugs or plants_by_country")
    sm.add_argument("--date")
    sm.add_argument("--limit", type=int, default=10)
    dl = sub.add_parser("labelers", help="labelers selling a drug, with product counts and DUNS (v2)")
    dl.add_argument("drug", help="a drug id such as HEPARIN|INJ, or part of an ingredient name")
    dl.add_argument("--date")
    dl.add_argument("--limit", type=int, default=50)
    lk = sub.add_parser("lookup", help="find products, with the labeler's DUNS and the drug id (v2)")
    lk.add_argument("text")
    lk.add_argument("--date")
    lk.add_argument("--limit", type=int, default=10)
    s = sub.add_parser("serve-mcp", help="run the stdio MCP server")
    s.add_argument("--store", dest="serve_store", help="the Relate store (absolute path when an agent host starts it)")
    v = sub.add_parser("verify", help="recheck a product's labeler and factories live at openFDA and DailyMed")
    v.add_argument("ndc")
    v.add_argument("--offline", action="store_true", help="replay saved responses instead of fetching")
    v.add_argument("--save", action="store_true", help="keep the live responses in tests/fixtures/live/<ndc> (default: a temp folder)")
    v.add_argument("--dir", help="folder for the responses (overrides the default; --offline reads from it)")
    wi = sub.add_parser("whatif", help="take a plant offline in a rolled-back transaction and show what breaks")
    wi.add_argument("duns")
    wi.add_argument("--date")
    x = sub.add_parser("export-json", help="export the store as build steps for the browser")
    x.add_argument("out")
    return p


def main(argv: list[str] | None = None) -> int:
    from . import templates_v2
    templates_v2.install()  # the site and v2 tools, and the NDC cleaning, for every command
    args = build_parser().parse_args(argv)
    if args.cmd == "serve-mcp":
        from .mcp_server import main as serve
        serve(args.serve_store or args.store)
        return 0
    if not Path(args.store).exists():
        print(f"Store not found: {args.store}. Build it with `make store`.", file=sys.stderr)
        return 2
    if args.cmd == "export-json":
        from .export import write_export
        body = write_export(args.out, args.store)
        print(f"wrote {args.out}: {body['counts']['nodes']} nodes, {body['counts']['relationships']} relationships, "
              f"{len(body['steps'])} steps, graph_sha256 {body['graph_sha256']}")
        return 0
    if args.cmd == "whatif":
        from .whatif import what_if
        res = what_if(args.duns, args.date, [{"tool": "outage_impact", "args": {"event": "whatif"}},
                                             {"tool": "plants_you_cant_lose", "args": {"avoid_event": "whatif", "on_date": args.date}}],
                      store=args.store)
        if args.json:
            print(json.dumps(res, indent=1, ensure_ascii=False))
            return 0
        impact, plants = res["during"]
        lost = [r for r in impact["rows"] if r["verdict"] == "NONE_FOUND"]
        print(f"What if plant {res['duns']} went offline on {res['on_date']} (rolled back afterwards):")
        print(f"{len(impact['rows'])} products name it as a factory. {len(lost)} have no independent source.")
        _print_rows(impact["rows"], ["ndc", "product", "labeler", "verdict", "candidate_ndc", "candidate_labeler", "hops"])
        print("Drugs whose only named factory is this plant:")
        _print_rows([r for r in plants["rows"] if r["down"]], ["drug_id", "labelers", "products", "substitutes"])
        return 0
    tools = Tools(args.store)
    if args.cmd == "verify":
        from .verify import Fetcher, response_folder, verify
        try:
            store_result = tools.who_makes(args.ndc)
        finally:
            tools.close()
        ndc = store_result["rows"][0]["ndc"] if store_result["rows"] else store_result["args"]["ndc"]
        folder = response_folder(ndc, args.dir, offline=args.offline, save=args.save)
        res = verify(ndc, store_result, Fetcher(folder, offline=args.offline))
        if args.json:
            print(json.dumps(res, indent=1, ensure_ascii=False))
        else:
            print(f"{ndc}: {'VERIFIED' if res['verified'] else 'NOT VERIFIED'} against live agency records"
                  f"{' (saved responses)' if args.offline else ''}")
            for h in res["hops"]:
                mark = "match" if h["match"] else "MISMATCH"
                if h["hop"] == "labeler":
                    print(f"  labeler   {mark}: store {h['store']!r}, openFDA {h['live']}")
                else:
                    print(f"  factory   {mark}: set id {h['setid']} store v{h.get('store_versions')} {h['store_duns']}, "
                          f"DailyMed v{h.get('live_version')} {h['live_duns']} ({h['detail']})")
            if args.offline:
                print(f"  replayed from {folder}")
            else:
                print(f"  responses saved in {folder}" + ("" if args.save or args.dir else " (pass --save to keep them in tests/fixtures/live)"))
        return 0 if res["verified"] else 1
    try:
        if args.cmd == "check" and args.against:
            result = tools.check_backup(args.ndc, args.against, args.date)
        elif args.cmd == "check":
            result = tools.check_against_event(args.ndc, args.against_event, args.date)
        elif args.cmd == "backup-list":
            result = tools.check_backup_list(read_pairs(args.csv), args.date)
        elif args.cmd == "who":
            result = tools.who_makes(args.ndc, args.date)
        elif args.cmd == "exposure":
            result = tools.plant_exposure(args.plant, args.date)
        elif args.cmd == "nearest":
            result = tools.nearest_independent_source(args.ndc, args.date, args.avoid_event, args.limit)
        elif args.cmd == "history":
            result = tools.label_history(args.ndc)
        elif args.cmd == "find":
            result = tools.find_product(args.text, args.limit)
        elif args.cmd == "plants":
            result = tools.plants_you_cant_lose(args.date, args.limit, args.avoid_event)
        elif args.cmd == "outage":
            result = tools.outage_impact(args.event, args.date)
        elif args.cmd == "list":
            result = tools.run("check_list", {"ndcs": read_ndcs(args.ndcs), "on_date": args.date, "event": args.event, "plant": args.plant})
        elif args.cmd == "summary":
            result = tools.run("store_summary", {"measure": args.measure, "on_date": args.date, "limit": args.limit})
        elif args.cmd == "labelers":
            result = tools.run("drug_labelers", {"drug": args.drug, "on_date": args.date, "limit": args.limit})
        elif args.cmd == "lookup":
            result = tools.run("lookup_product", {"text": args.text, "on_date": args.date, "limit": args.limit})
        else:
            raise AssertionError(args.cmd)
    except ToolInputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    finally:
        tools.close()
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        show(result)
    return 0
