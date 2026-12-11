"""docs/STYLE.md: no dash characters, banned words or wrong spellings in any shipped text."""
from docs import style


def test_shipped_text_has_no_dashes_or_banned_words():
    live, _ = style.findings()
    hard = [f"{rel}:{n}: {what}" for rel, n, what, _ in live if not what.startswith("TERM")]
    assert hard == []


def test_the_check_sees_a_planted_problem():
    text = style.strip_quotes_and_code("A powerful tool — really. He said \"a robust plan\".\n", ".md")
    assert [m.group(1) for m in style.WORD.finditer(text)] == ["powerful"]
    assert "—" in text
