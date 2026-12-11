"""Every inner page carries the same site nav, and every link in it points at a page that exists in web/."""

import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "web"
INNER = ["judges/index.html", "docs/index.html", "eval/index.html"]
PAGES = {"": "index.html", "app/": "app/index.html", "eval/": "eval/index.html", "docs/": "docs/index.html", "judges/": "judges/index.html"}


def nav_links(html: str) -> list[str]:
    m = re.search(r'<nav class="site-nav" aria-label="Site">(.*?)</nav>', html, re.S)
    assert m, "no site nav"
    return re.findall(r'href="\.\./([^"]*)"', m.group(1))


def test_inner_pages_share_one_nav():
    navs = {p: nav_links((WEB / p).read_text()) for p in INNER}
    assert len({tuple(v) for v in navs.values()}) == 1, navs
    assert next(iter(navs.values())) == list(PAGES), navs


def test_each_inner_page_marks_itself_current():
    for p in INNER:
        html = (WEB / p).read_text()
        here = p.removesuffix("index.html")
        assert f'href="../{here}" aria-current="page"' in html, p


def test_nav_targets_exist():
    for href, file in PAGES.items():
        assert (WEB / file).is_file(), f"{href} -> web/{file} is missing"


def test_generated_pages_are_current():
    """web/docs/ and web/eval/ are written by scripts/site_pages.py; they must match the copy they come from."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("site_pages", WEB.parent / "scripts" / "site_pages.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    copy = (WEB.parent / "docs" / "site_copy.md").read_text()
    readme = (WEB.parent / "README.md").read_text()
    assert (WEB / "docs" / "index.html").read_text() == mod.docs_page(copy, readme), "rerun python3 scripts/site_pages.py"
    assert (WEB / "eval" / "index.html").read_text() == mod.eval_page(copy), "rerun python3 scripts/site_pages.py"
