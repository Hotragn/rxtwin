"""Draw the README diagrams in the RxTwin identity: docs/img/architecture.svg, schema.svg, fenwal-path.svg.

    python3 docs/diagrams/make_diagrams.py

Each SVG sits on its own label-stock panel, so it reads on GitHub's light and dark themes. Text is
real SVG text in Public Sans and IBM Plex Mono with system fallbacks (GitHub shows an SVG as an
image, which cannot load web fonts). Boxes wobble a little, like the path diagram on the page.
The facts on fenwal-path.svg were read from store/rxtwin.rl (store v2); see docs/diagrams/README.md.
"""

from __future__ import annotations

import random
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "img"
WEB_OUT = Path(__file__).resolve().parents[2] / "web" / "img" / "diagrams"

# web/css/tokens.css
PAPER, CARD, INK, INK2, INK3 = "#F6F4EE", "#FFFDF8", "#17191C", "#464B52", "#5F646B"
RULE, RULE2 = "#C9C1AF", "#ACA38F"
RED, RED_INK, RED_WASH = "#B42318", "#8F1C13", "#F8E4DF"
VIOLET, GREEN = "#5B3A86", "#33594A"
SANS = "'Public Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


class Svg:
    def __init__(self, w: int, h: int, title: str, desc: str, seed: int):
        self.w, self.h = w, h
        self.rng = random.Random(seed)
        self.parts: list[str] = []
        self.title, self.desc = title, desc

    def j(self, a: float = 1.1) -> float:
        return self.rng.uniform(-a, a)

    def add(self, s: str) -> None:
        self.parts.append(s)

    def box(self, x, y, w, h, *, fill=CARD, stroke=INK, sw=1.5, dash=None):
        """A rectangle drawn by hand: corners off by a pixel, sides bowed a little."""
        c = [(x + self.j(), y + self.j()), (x + w + self.j(), y + self.j()), (x + w + self.j(), y + h + self.j()), (x + self.j(), y + h + self.j())]
        d = f"M{c[0][0]:.1f},{c[0][1]:.1f}"
        for i in range(4):
            a, b = c[i], c[(i + 1) % 4]
            mx, my = (a[0] + b[0]) / 2 + self.j(0.9), (a[1] + b[1]) / 2 + self.j(0.9)
            d += f" Q{mx:.1f},{my:.1f} {b[0]:.1f},{b[1]:.1f}"
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d} Z" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"{dash_attr}/>')

    def text(self, x, y, s, *, size=13, weight=400, fill=INK, family=SANS, anchor="start", spacing=None, halo=False, italic=False):
        extra = f' letter-spacing="{spacing}"' if spacing else ""
        if halo:
            extra += f' paint-order="stroke" stroke="{PAPER}" stroke-width="5" stroke-linejoin="round"'
        if italic:
            extra += ' font-style="italic"'
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')

    def lines(self, x, y, items, *, size=11, gap=15, **kw):
        for i, s in enumerate(items):
            self.text(x, y + i * gap, s, size=size, **kw)

    def arrow(self, pts, *, stroke=INK, sw=1.4, dash=None, head=True, head_at_start=False):
        """A slightly hand-drawn polyline with an open chevron head."""
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            mx, my = (x0 + x1) / 2 + self.j(0.6), (y0 + y1) / 2 + self.j(0.6)
            d += f" Q{mx:.1f},{my:.1f} {x1:.1f},{y1:.1f}"
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round"{dash_attr}/>')
        if head:
            self.chevron(pts[-2], pts[-1], stroke)
        if head_at_start:
            self.chevron(pts[1], pts[0], stroke)

    def chevron(self, a, b, stroke):
        import math
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        L = 9
        p1 = (b[0] - L * math.cos(ang - 0.45), b[1] - L * math.sin(ang - 0.45))
        p2 = (b[0] - L * math.cos(ang + 0.45), b[1] - L * math.sin(ang + 0.45))
        self.add(f'<path d="M{p1[0]:.1f},{p1[1]:.1f} L{b[0]:.1f},{b[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f}" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>')

    def edge_label(self, x, y, s, *, anchor="middle", fill=INK2, size=10.5):
        self.text(x, y, s, size=size, weight=600, fill=fill, family=MONO, anchor=anchor, halo=True, spacing="0.03em")

    def kicker(self, x, y, s, fill=INK3):
        self.text(x, y, s.upper(), size=10, weight=600, fill=fill, family=MONO, spacing="0.09em")

    def wordmark(self, x, y):
        """The RxTwin wordmark: name, and a pen-red line that forks under 'Twin'."""
        self.text(x, y, "RxTwin", size=17, weight=800, fill=INK, spacing="-0.03em")
        self.add(f'<path d="M{x + 1},{y + 6} H{x + 22} C{x + 27},{y + 6} {x + 28},{y + 3.6} {x + 33},{y + 3.6} H{x + 58} M{x + 22},{y + 6} C{x + 27},{y + 6} {x + 28},{y + 8.4} {x + 33},{y + 8.4} H{x + 58}" fill="none" stroke="{RED}" stroke-width="1.3" stroke-linecap="round"/>')

    def render(self) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f'<rect x="0.75" y="0.75" width="{self.w - 1.5}" height="{self.h - 1.5}" rx="8" fill="{PAPER}" stroke="{RULE}" stroke-width="1.5"/>')
        return head + "".join(self.parts) + "</svg>\n"


# ------------------------------------------------------------------ 1. architecture

def architecture() -> str:
    s = Svg(1040, 700, "RxTwin architecture",
            "Four public sources (openFDA, DailyMed, the FDA establishment registration list and NLM RxClass) are fetched by "
            "python -m ingest into data/csv, imported with relate import --graph-type into one Relate 1.6.0 file, store/rxtwin.rl. "
            "One file of Cypher templates, rxtwin/templates.json, serves four surfaces: the Python CLI, the MCP server, the HTTP API "
            "and the browser, where Relate runs as WebAssembly on an export of the store. Agents and people call those surfaces.", seed=11)
    s.wordmark(28, 38)
    s.kicker(112, 38, "Architecture: one store, one set of templates, four ways in")

    # Row 1: sources, then the build pipeline.
    s.kicker(28, 84, "Public sources")
    sources = [("openFDA", "NDC directory, drug shortages"), ("DailyMed", "label XML and version history"),
               ("FDA registration list", "DECRS: sites, registrants"), ("NLM RxClass", "ATC level 4 classes")]
    for i, (name, sub) in enumerate(sources):
        y = 96 + i * 62
        s.box(28, y, 210, 50)
        s.text(40, y + 21, name, size=13.5, weight=700)
        s.text(40, y + 38, sub, size=11, fill=INK2)
        s.arrow([(238, y + 25), (262, y + 25), (262, 220), (286, 220)], head=(i == 0))
    pipe = [(286, "python -m ingest all", ["fetch, parse the label", "establishments, write", "typed CSV files"], 184),
            (494, "data/csv/", ["nodes and relationships,", "committed to the repo"], 158),
            (688, "relate import", ["--graph-type, in", "store/build.sh; typed", "keys, DUNS kept as text"], 160)]
    for x, title, sub, w in pipe:
        s.box(x, 172, w, 96)
        s.text(x + 12, 196, title, size=12.5, weight=600, family=MONO)
        s.lines(x + 12, 218, sub, size=11, fill=INK2)
    s.arrow([(470, 220), (494, 220)])
    s.arrow([(652, 220), (688, 220)])
    s.arrow([(848, 220), (870, 220)])
    s.box(870, 160, 146, 120, fill=RED_WASH, stroke=RED, sw=2.2)
    s.kicker(882, 182, "The database", fill=RED_INK)
    s.text(882, 206, "store/rxtwin.rl", size=12.5, weight=600, family=MONO)
    s.lines(882, 228, ["one Relate 1.6.0", "file, read-only", "at query time"], size=11, fill=INK2)

    # Row 2: the templates, fed by the store.
    s.arrow([(943, 280), (943, 330), (700, 330), (700, 352)])
    s.edge_label(820, 324, "every query runs one of these")
    s.box(370, 352, 330, 70)
    s.text(386, 378, "rxtwin/templates.json", size=13, weight=600, family=MONO)
    s.text(386, 400, "fixed Cypher templates, one per typed tool,", size=11, fill=INK2)
    s.text(386, 414, "same rows and rows_sha256 on every surface", size=11, fill=INK2)

    # The fork: one line from the templates to four surfaces, in pen red, like the wordmark.
    surfaces = [(28, "Python CLI", "python -m rxtwin", ["check, who, history,", "nearest, plants, outage"]),
                (288, "MCP server", "python -m rxtwin serve-mcp", ["typed tools over stdio", "for agent hosts"]),
                (548, "HTTP API", "rxtwin/api.py", ["FastAPI, read-only,", "OpenAPI at /api/docs"]),
                (808, "In the browser", "web/wasm/rxtwin.js", ["Relate as WebAssembly in a", "worker, from graph.json"])]
    cx = 535
    s.add(f'<path d="M{cx},422 V446" fill="none" stroke="{RED}" stroke-width="1.8" stroke-linecap="round"/>')
    for x, *_ in surfaces:
        mid = x + 102
        s.add(f'<path d="M{cx},446 C{cx},462 {mid},458 {mid},474 V484" fill="none" stroke="{RED}" stroke-width="1.8" stroke-linecap="round"/>')
        s.chevron((mid, 474), (mid, 486), RED)
    for x, title, cmd, sub in surfaces:
        s.box(x, 488, 204, 104)
        s.text(x + 12, 512, title, size=13.5, weight=700)
        s.text(x + 12, 532, cmd, size=11, weight=600, family=MONO, fill=INK2)
        s.lines(x + 12, 554, sub, size=11, fill=INK2)
    s.arrow([(1016, 250), (1026, 250), (1026, 470), (1012, 470), (1012, 488)], dash="4 4", stroke=INK3)
    s.edge_label(1022, 300, "export-json", anchor="end", size=9.5)

    # Row 4: who calls the surfaces.
    s.kicker(28, 626, "On top")
    callers = [(28, "the rxtwin agent loop (rxtwin/agent)"), (288, "an MCP host, such as Claude Code"),
               (548, "scripts and other services"), (808, "a judge or a buyer, no key")]
    for x, who in callers:
        s.arrow([(x + 102, 644), (x + 102, 600)], stroke=INK3)
        s.text(x + 102, 664, who, size=11.5, fill=INK, anchor="middle")
    return s.render()


# ------------------------------------------------------------------ 2. schema

def schema() -> str:
    s = Svg(1040, 626, "RxTwin graph model",
            "Nodes: Labeler, Product, Drug, Site, Registrant, Event, Source. Relationships: Labeler LABELS Product; Product IS Drug; "
            "Product MADE_AT Site with from, to, setid, version and ops; Product OTHER_OP Site with the same properties; "
            "Site REGISTERED_BY Registrant; Drug SUBSTITUTE Drug with basis and atc4; Event HIT Site with from; "
            "Source ABOUT Event, Site or Product. Matches docs/schema.md.", seed=23)
    s.wordmark(28, 38)
    s.kicker(112, 38, "The graph model (docs/schema.md)")

    def node(x, y, w, label, props, *, hl=False, kind=None):
        h = 40 + 15 * len(props)
        s.box(x, y, w, h, fill=RED_WASH if hl else CARD, stroke=RED if hl else INK, sw=2.2 if hl else 1.5)
        s.text(x + 12, y + 24, label, size=14.5, weight=700, fill=RED_INK if hl else INK)
        if kind:
            s.text(x + w - 12, y + 24, kind, size=9.5, weight=600, family=MONO, fill=INK3, anchor="end", spacing="0.06em")
        s.lines(x + 12, y + 44, props, size=10.5, family=MONO, fill=INK2)
        return h

    node(28, 86, 196, "Labeler", ["id, name, duns"], kind="LABEL OWNER")
    node(388, 86, 264, "Product", ["id (the NDC), name, generic,", "setid, setids, route,", "dosage_form, marketing_category,",
                                   "ndc54, label_version, label_from,", "label_to, label_setid"], kind="ONE NDC")
    node(816, 86, 196, "Drug", ["id, name, form_class,", "short, shortage_status,", "shortage_snapshot, atc4"], kind="INGREDIENTS")
    node(28, 300, 196, "Source", ["id, title, publisher, date,", "url, quote, checked"], kind="CITED RECORD")
    node(388, 430, 264, "Site", ["id, duns, name, country"], hl=True, kind="FACTORY")
    node(816, 430, 196, "Registrant", ["id, duns, name, masked"], kind="FDA REGISTRANT")
    node(28, 470, 196, "Event", ["id, name, date"], kind="PLANT LOSS")

    # LABELS
    s.arrow([(224, 112), (388, 112)])
    s.edge_label(306, 104, "LABELS")
    # IS
    s.arrow([(652, 112), (816, 112)])
    s.edge_label(734, 104, "IS")
    # SUBSTITUTE, a loop on Drug
    s.add(f'<path d="M884,172 C880,232 996,232 990,174" fill="none" stroke="{INK}" stroke-width="1.4" stroke-linecap="round"/>')
    s.chevron((991, 186), (990, 173), INK)
    s.edge_label(937, 244, "SUBSTITUTE {basis, atc4}")
    s.text(937, 260, "both directions, stored once", size=10.5, fill=INK3, anchor="middle", italic=True)
    # MADE_AT and OTHER_OP
    s.arrow([(500, 201), (500, 430)], stroke=RED, sw=2)
    s.edge_label(492, 300, "MADE_AT", anchor="end", fill=RED_INK, size=11)
    s.edge_label(492, 316, "{from, to, setid,", anchor="end", fill=RED_INK)
    s.edge_label(492, 330, "version, ops}", anchor="end", fill=RED_INK)
    s.arrow([(560, 201), (560, 430)], dash="5 4", stroke=INK2)
    s.edge_label(568, 300, "OTHER_OP", anchor="start")
    s.edge_label(568, 316, "{same properties}", anchor="start")
    s.text(568, 344, "other operations only;", size=10.5, fill=INK3, anchor="start", italic=True)
    s.text(568, 358, "no verdict uses it", size=10.5, fill=INK3, anchor="start", italic=True)
    # REGISTERED_BY
    s.arrow([(652, 456), (816, 456)])
    s.edge_label(734, 448, "REGISTERED_BY")
    # HIT
    s.arrow([(224, 496), (388, 476)])
    s.edge_label(306, 474, "HIT {from}")
    # ABOUT: Source to Event, Site and Product
    s.arrow([(224, 316), (388, 150)], stroke=INK3, dash="2 4")
    s.arrow([(224, 340), (388, 444)], stroke=INK3, dash="2 4")
    s.arrow([(126, 370), (126, 470)], stroke=INK3, dash="2 4")
    s.edge_label(300, 232, "ABOUT", fill=INK3)
    s.edge_label(306, 400, "ABOUT", fill=INK3)
    s.edge_label(132, 424, "ABOUT", anchor="start", fill=INK3)

    s.text(28, 578, "A verdict is a path: two products meet at one Site (SAME_PLANT), or their sites meet at one Registrant (SAME_REGISTRANT).",
           size=12, fill=INK)
    s.text(28, 598, "MADE_AT edges are dated by label version, so every check can be asked as of a day.", size=12, fill=INK2)
    return s.render()


# ------------------------------------------------------------------ 3. the Fenwal path

FENWAL = {  # read from store/rxtwin.rl (store v2) with relate query --read-only; see docs/diagrams/README.md
    "product": "0942-0641", "product_name": "ACD-A", "labeler": "Fenwal, Inc.",
    "setid": "ab19b011", "version": 6, "from": "2022-02-14", "to": "2025-11-26",
    "duns": "059140764", "site": "Baxter Healthcare Corporation",
    "event": "helene-2024", "event_name": "Hurricane Helene floods Baxter North Cove (Marion, NC)", "hit_from": "2024-09-26",
    "rows_sha256": "6e3385fc6afca97b7281db1397caab6f3e4b9d31dec9a694bec0761b161ca204",
}


def fenwal_path() -> str:
    f = FENWAL
    s = Svg(1040, 400, "The opening answer as a path",
            f"check_against_event for NDC {f['product']} and event {f['event']} on 2024-09-26 returns SAME_PLANT. "
            f"Product {f['product']}, {f['product_name']} from {f['labeler']}, has a MADE_AT edge from label {f['setid']} version {f['version']} "
            f"(the 1000 mL bag), dated {f['from']} to {f['to']}, to Site DUNS {f['duns']}, {f['site']}. "
            f"Event {f['event']} has a HIT edge to the same site from {f['hit_from']}.", seed=37)
    s.wordmark(28, 38)
    s.kicker(112, 38, "The opening answer, as the graph returns it")

    y, h = 150, 104
    # Product
    s.box(40, y, 250, h)
    s.kicker(54, y + 22, "Product")
    s.text(54, y + 46, f"{f['product_name']}", size=16, weight=700)
    s.text(54, y + 66, f"labeler {f['labeler']}", size=12, fill=INK2)
    s.text(54, y + 88, f"NDC {f['product']}", size=12, weight=600, family=MONO, fill=INK2)
    # Site
    s.box(420, y - 6, 250, h + 12, fill=RED_WASH, stroke=RED, sw=2.4)
    s.kicker(434, y + 18, "Factory on the label", fill=RED_INK)
    s.text(434, y + 42, "Baxter Healthcare", size=16, weight=700)
    s.text(434, y + 62, "Corporation", size=16, weight=700)
    s.text(434, y + 90, f"DUNS {f['duns']}", size=12, weight=600, family=MONO, fill=INK2)
    # Event
    s.box(800, y, 210, h, fill=RED, stroke=RED_INK, sw=1.6)
    s.text(814, y + 22, "EVENT", size=10, weight=600, family=MONO, fill="#FFFFFF", spacing="0.09em")
    s.text(814, y + 46, "Hurricane Helene", size=15, weight=700, fill="#FFFFFF")
    s.text(814, y + 66, "floods Baxter North Cove", size=12, fill="#FFFFFF")
    s.text(814, y + 88, f['event'], size=12, weight=600, family=MONO, fill="#FFFFFF")

    s.arrow([(290, y + 52), (420, y + 52)], stroke=INK, sw=1.8)
    s.edge_label(355, y + 34, f"MADE_AT v{f['version']}", size=11)
    s.edge_label(355, y + 76, f"label {f['setid']}")
    s.edge_label(355, y + 90, "the 1000 mL bag")
    s.edge_label(355, y + 110, f"{f['from']} to", fill=INK3, size=10)
    s.edge_label(355, y + 123, f"{f['to']}", fill=INK3, size=10)
    s.arrow([(800, y + 52), (670, y + 52)], stroke=INK, sw=1.8)
    s.edge_label(735, y + 34, "HIT", size=11)
    s.edge_label(735, y + 76, f"from {f['hit_from']}", fill=INK3, size=10)

    # The stamp, printed at a slight angle with a double border.
    s.add(f'<g transform="rotate(-2.5 560 92)">'
          f'<rect x="470" y="70" width="180" height="42" fill="{RED_WASH}" stroke="{RED}" stroke-width="1.6"/>'
          f'<rect x="474" y="74" width="172" height="34" fill="none" stroke="{RED}" stroke-width="1"/>'
          f'<circle cx="494" cy="91" r="7" fill="none" stroke="{RED_INK}" stroke-width="1.8"/><circle cx="494" cy="91" r="2.6" fill="{RED_INK}"/>'
          f'<text x="510" y="97" font-family="{MONO}" font-size="17" font-weight="600" fill="{RED_INK}" letter-spacing="0.06em">SAME_PLANT</text></g>')

    s.text(40, 318, 'check_against_event(ndc="0942-0641", event="helene-2024", on_date="2024-09-26")', size=12, weight=600, family=MONO)
    s.text(40, 338, f"rows_sha256 {f['rows_sha256'][:16]}..., the same from the Python CLI (make demo) and in the browser.", size=12, family=MONO, fill=INK2)
    s.text(40, 366, "The same check also returns the 500 mL bag's label (22805f0d v6), which names the same plant.", size=12, fill=INK2)
    return s.render()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    WEB_OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("architecture.svg", architecture), ("schema.svg", schema), ("fenwal-path.svg", fenwal_path)):
        svg = fn()
        (OUT / name).write_text(svg)
        print(f"wrote docs/img/{name}: {len(svg.encode()) / 1024:.1f} KB")
        # The same file for the site's /docs/ page, which serves only web/.
        (WEB_OUT / name).write_text(svg)
        print(f"wrote web/img/diagrams/{name}")


if __name__ == "__main__":
    main()
