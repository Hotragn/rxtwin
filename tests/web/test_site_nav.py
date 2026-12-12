"""Every page carries the same site nav (same items, order and names), and every link in it points at a page in web/."""

import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "web"
INNER = ["judges/index.html", "docs/index.html", "eval/index.html"]
ALL = ["index.html", "app/index.html", *INNER]
PAGES = {"": "index.html", "app/": "app/index.html", "eval/": "eval/index.html", "docs/": "docs/index.html", "judges/": "judges/index.html"}
LABELS = ["The story", "Workspace", "Three agents", "How it works", "For judges"]


def nav(page: str) -> list[tuple[str, str]]:
    """The site nav of a page as (target relative to web/, label) pairs."""
    html = (WEB / page).read_text()
    m = re.search(r'<nav class="site-nav" aria-label="Site">(.*?)</nav>', html, re.S)
    assert m, f"{page}: no site nav"
    out = []
    for href, label in re.findall(r'<a href="([^"]*)"[^>]*>([^<]*)</a>', m.group(1)):
        href = href.removeprefix("../") if page != "index.html" else href.removeprefix("./")
        out.append((href, label))
    return out


def test_every_page_has_the_same_nav():
    want = list(zip(PAGES, LABELS))
    for page in ALL:
        assert nav(page) == want, (page, nav(page))


def test_each_page_marks_itself_current():
    for page in ALL:
        html = (WEB / page).read_text()
        here = page.removesuffix("index.html")
        href = ("./" if here == "" else here) if page == "index.html" else f"../{here}"
        assert f'href="{href}" aria-current="page"' in html, page


def test_nav_targets_exist():
    for href, file in PAGES.items():
        assert (WEB / file).is_file(), f"{href} -> web/{file} is missing"


def test_generated_pages_are_current():
    """web/docs/ and web/eval/ are written by scripts/site_pages.py; they must match the copy they come from."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("site_pages", WEB.parent / "scripts" / "site_pages.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src = WEB.parent / "docs" / "site_copy.md"  # the authors' copy, git-ignored: checked where it exists
    if src.exists():
        copy = src.read_text()
        readme = (WEB.parent / "README.md").read_text()
        assert (WEB / "docs" / "index.html").read_text() == mod.docs_page(copy, readme), "rerun python3 scripts/site_pages.py"
        assert (WEB / "eval" / "index.html").read_text() == mod.eval_page(copy), "rerun python3 scripts/site_pages.py"
    faq = WEB.parent / "docs" / "faq.md"
    if faq.exists():
        assert (WEB / "faq" / "index.html").read_text() == mod.faq_page(faq.read_text()), "rerun python3 scripts/site_pages.py"
