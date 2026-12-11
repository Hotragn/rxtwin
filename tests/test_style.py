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


def test_the_check_flags_an_ownership_claim():
    import re
    pat = style.CLAIMS[0][0]
    found = [m.group(0) for line in ["Two companies with no ownership tie.", "an ownership tie here",
                                      "No ownership.", "the ownership history of Fenwal"]
             for m in re.finditer(pat, line)]
    assert found == ["no ownership tie", "ownership tie", "No ownership"]
