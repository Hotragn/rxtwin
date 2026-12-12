"""Write the text pages of the site, web/docs/index.html, web/eval/index.html and web/faq/index.html, from the checked copy.

    python3 scripts/site_pages.py

The words come from the authors' site copy, docs/site_copy.md, kept outside the repo (the /docs/ and /eval/ sections) and from the
Limits section of README.md, so the pages say exactly what the checked text says. Edit the copy
there, then rerun this. The page frame (masthead, site nav, footer) is the same on every inner page.
Standard library only. The output is plain HTML that works with no build step.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"

NAV = [("", "The story"), ("app/", "Workspace"), ("eval/", "Three agents"), ("docs/", "How it works"), ("judges/", "For judges")]
WORDMARK_LINE = '<svg class="wm-line" viewBox="0 0 120 9" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M1 4.5H40C49 4.5 50 1.2 59 1.2H119M40 4.5C49 4.5 50 7.8 59 7.8H119"/></svg>'


def section(md: str, start: str, end: str | None) -> str:
    """The text between the heading line `start` and the next heading line `end` (or the end)."""
    lines = md.splitlines()
    i = next(n for n, line in enumerate(lines) if line.strip() == start)
    j = next((n for n in range(i + 1, len(lines)) if end and lines[n].startswith(end)), len(lines))
    return "\n".join(lines[i + 1:j]).strip()


def inline(text: str) -> str:
    """Markdown inline subset: `code`, **bold**, [text](url). Everything else is escaped."""
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)]+)\)", text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        if m.group(1) is not None:
            out.append(f"<code>{html.escape(m.group(1), quote=False)}</code>")
        elif m.group(2) is not None:
            out.append(f"<strong>{inline(m.group(2))}</strong>")
        else:
            out.append(f'<a href="{html.escape(m.group(4))}">{inline(m.group(3))}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def blocks(md: str) -> str:
    """Paragraphs and bullet lists. HTML comments (notes between sessions) are dropped."""
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    out, para, items = [], [], []

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if items:
            out.append("<ul class=\"plain-list\">" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush()
        elif s.startswith("- "):
            if para:
                flush()
            items.append(s[2:])
        elif items and line.startswith("  "):
            items[-1] += " " + s
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def subsections(md: str) -> list[tuple[str, str]]:
    """Split on '### ' headings: [(title, body markdown)]."""
    parts = re.split(r"^### (.+)$", md, flags=re.M)
    return [(parts[k].strip(), parts[k + 1].strip()) for k in range(1, len(parts), 2)]


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def page(current: str, title: str, description: str, body: str, script: str = "") -> str:
    cur = ' aria-current="page"'
    nav = "\n".join(f'        <li><a href="../{href}"{cur if href == current else ""}>{label}</a></li>' for href, label in NAV)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="color-scheme" content="light">
<link rel="preload" href="../fonts/public-sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../css/tokens.css">
<link rel="stylesheet" href="../css/site.css">
<link rel="stylesheet" href="../vendor/lenis/lenis.css">
<link rel="icon" href="../img/favicon.svg" type="image/svg+xml">
<script type="module">
  import {{ smoothScroll }} from '../js/smooth.js';
  smoothScroll();{script}
</script>
</head>
<body>
<!-- Written by scripts/site_pages.py from docs/faq.md, README.md and the authors' site copy. Edit those, then rerun it. -->
<a class="skip" href="#main">Skip to the page</a>
<header class="masthead">
  <div class="masthead-inner">
    <a class="wordmark" href="../">
      <span class="wordmark-name">RxTwin{WORDMARK_LINE}</span>
      <span class="wordmark-tag">Different company. Same plant.</span>
    </a>
    <nav class="site-nav" aria-label="Site">
      <ul>
{nav}
      </ul>
    </nav>
  </div>
</header>
<main id="main" class="inner">
{body}
</main>
<footer class="site-foot">
  <div class="site-foot-inner">
    <p class="site-foot-mark">RxTwin. Different company. Same plant.</p>
    <nav aria-label="Site, again">
      <ul>
{nav}
      </ul>
    </nav>
    <p class="site-foot-note">One Relate 1.6.0 graph of FDA labels, the plants they name and FDA's registration list. Type: Public Sans and IBM Plex Mono (SIL Open Font License). Smooth scrolling: Lenis (MIT).</p>
  </div>
</footer>
</body>
</html>
"""


FIGURES = {
    "The graph": ('img/diagrams/schema.svg', 1040, 626,
                  "The graph model: Labeler LABELS Product, Product IS Drug, Product MADE_AT Site with the dates each label version was in force, Site REGISTERED_BY Registrant, Drug SUBSTITUTE Drug, Event HIT Site, Source ABOUT the rest.",
                  "The graph model, drawn from docs/schema.md."),
    "How a question is answered": ('img/diagrams/architecture.svg', 1040, 700,
                                   "Public sources are fetched into CSV files, imported into one Relate 1.6.0 file, and one set of Cypher templates serves the Python CLI, the MCP server, the HTTP API and this browser tab.",
                                   "One store, one set of templates, four ways in."),
}


def figure(name: str) -> str:
    src, w, h, alt, cap = FIGURES[name]
    return (f'<figure class="doc-figure"><img src="../{src}" width="{w}" height="{h}" decoding="async" alt="{html.escape(alt)}">'
            f"<figcaption>{html.escape(cap)}</figcaption></figure>")


API = """<p>When the site is served by <code>make serve</code> or the Docker image, the same templates answer over HTTP from <code>rxtwin/api.py</code>, read-only. The OpenAPI page is at <code>/api/docs</code>.</p>
<ul class="plain-list">
<li><code>GET /api/health</code>: the Relate version and the hashes that tie every answer to one store.</li>
<li><code>GET /api/tools</code>: every typed tool with its argument schema and Cypher template.</li>
<li><code>POST /api/tools/{name}</code>: run one typed tool.</li>
<li><code>POST /api/cypher</code>: read-only Cypher through the same guard as the console.</li>
<li><code>POST /api/what-if</code>: take a plant offline, run probes, roll back.</li>
</ul>"""


def docs_page(copy: str, readme: str) -> str:
    body = section(copy, "## /docs/: how it works", "## ")
    limits = section(readme, "## Limits", "## ")
    out = ['<header class="page-head">\n  <h1 class="page-title">How it works</h1>\n</header>']
    toc = []
    for title, md in subsections(body):
        sid = slug(title)
        toc.append(f'<li><a href="#{sid}">{html.escape(title)}</a></li>')
        content = blocks(limits) if title == "Limits" else blocks(md)
        if title in FIGURES:
            content += "\n" + figure(title)
        out.append(f'<section class="doc-sec" id="{sid}" aria-labelledby="{sid}-h">\n  <h2 id="{sid}-h">{html.escape(title)}</h2>\n{content}\n</section>')
        if title == "The Relate features it uses":
            toc.append('<li><a href="#the-http-api">The HTTP API</a></li>')
            out.append(f'<section class="doc-sec" id="the-http-api" aria-labelledby="the-http-api-h">\n  <h2 id="the-http-api-h">The HTTP API</h2>\n{API}\n</section>')
    out.insert(1, '<nav class="doc-toc" aria-label="On this page"><ul>' + "".join(toc) + "</ul></nav>")
    return page("docs/", "RxTwin: how it works",
                "How RxTwin answers a backup question: the graph, the templates, the verdicts, the Relate features it uses, and its limits.",
                "\n".join(out))


def eval_page(copy: str) -> str:
    body = section(copy, "## /eval/: three agents, one question set", "## ")
    out = ['<header class="page-head">\n  <h1 class="page-title">Three agents, one question set</h1>\n</header>']
    for title, md in subsections(body):
        sid = slug(title)
        out.append(f'<section class="doc-sec" id="{sid}" aria-labelledby="{sid}-h">\n  <h2 id="{sid}-h">{html.escape(title)}</h2>\n{blocks(md)}\n</section>')
    out.append('<section class="doc-sec" id="results" aria-labelledby="results-h">\n  <h2 id="results-h">Results</h2>\n'
               '  <div id="results-out"><p class="muted">Loading...</p></div>\n</section>')
    out.append('<section class="doc-sec" id="recorded" aria-labelledby="recorded-h">\n  <h2 id="recorded-h">The recorded runs</h2>\n'
               '<p>In the worked example, <a href="../case/#run">the agent run</a> plays back one recorded run of the opening question, and each tool call in it runs again in your tab against the hash saved in the recording. <a href="../case/#three">The same question, three agents</a> shows what each agent answered.</p>\n</section>')
    script = "\n  import { mountEvalResults } from '../js/eval-results.js';\n  mountEvalResults(document.getElementById('results-out'));"
    return page("eval/", "RxTwin: three agents, one question set",
                "One model asked the same questions three ways, graded by a script: a code sandbox, Relate's MCP server with free-form Cypher, and RxTwin's typed tools.",
                "\n".join(out), script)


def repo_links(md: str) -> str:
    """The site serves web/ only, so a link into the repository becomes its text: a path in code font."""
    def one(m: re.Match) -> str:
        text = m.group(1)
        return f"`{text}`" if re.fullmatch(r"[\w./#-]+", text) else text
    return re.sub(r"\[([^\]]+)\]\((?!https?:)[^)]+\)", one, md)


def table(lines: list[str]) -> str:
    """A markdown table (header, rule, rows) as the site's table component."""
    cells = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    head, rows = cells[0], [r for r in cells[2:]]
    th = "".join(f'<th scope="col">{inline(c)}</th>' for c in head)
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(head[0])}"><table class="rows"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def faq_page(faq: str) -> str:
    faq = repo_links(faq)
    title = faq.splitlines()[0].lstrip("# ").strip()
    intro = section(faq, faq.splitlines()[0], "## ")
    out = [f'<header class="page-head">\n  <h1 class="page-title">{html.escape(title)}</h1>\n{blocks(intro)}\n</header>']
    toc = []
    for part in re.split(r"^## ", faq, flags=re.M)[1:]:
        head, _, md = part.partition("\n")
        sid = slug(head.replace("`", ""))
        toc.append(f'<li><a href="#{sid}">{inline(head)}</a></li>')
        html_parts, buf, tab = [], [], []
        for line in md.splitlines() + [""]:
            if line.lstrip().startswith("|"):
                if buf:
                    html_parts.append(blocks("\n".join(buf)))
                    buf = []
                tab.append(line)
            else:
                if tab:
                    html_parts.append(table(tab))
                    tab = []
                buf.append(line)
        if buf:
            html_parts.append(blocks("\n".join(buf)))
        out.append(f'<section class="doc-sec" id="{sid}" aria-labelledby="{sid}-h">\n  <h2 id="{sid}-h">{inline(head)}</h2>\n' + "\n".join(html_parts) + "\n</section>")
    out.insert(1, '<nav class="doc-toc" aria-label="On this page"><ul>' + "".join(toc) + "</ul></nav>")
    return page("faq/", "RxTwin: questions a judge will ask",
                "Plain answers to the questions a judge will ask about RxTwin, each with a command to run or a file to read.",
                "\n".join(out))


def main() -> None:
    # docs/site_copy.md stays on the authors' machine (git-ignored). Without it, the committed /docs/ and /eval/
    # pages are kept as they are and only the FAQ page is rewritten.
    src = ROOT / "docs" / "site_copy.md"
    readme = (ROOT / "README.md").read_text()
    pages = []
    if src.exists():
        copy = src.read_text()
        pages += [("docs/index.html", docs_page(copy, readme)), ("eval/index.html", eval_page(copy))]
    else:
        print("docs/site_copy.md is not here: web/docs/ and web/eval/ kept as committed")
    if (ROOT / "docs" / "faq.md").exists():
        pages.append(("faq/index.html", faq_page((ROOT / "docs" / "faq.md").read_text())))
    for rel, text in pages:
        path = WEB / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"wrote web/{rel}: {len(text.encode()) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
