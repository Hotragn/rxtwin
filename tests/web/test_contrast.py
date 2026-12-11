"""Every text colour pair on the judge page passes WCAG AA (web/IDENTITY.md)."""
import pytest


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    channels = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


PAPER = "#F6F4EE"
TEXT_PAIRS = [
    ("#17191C", PAPER), ("#464B52", PAPER), ("#5F646B", PAPER), ("#5F646B", "#EEEAE0"),
    ("#5F646B", "#FFFFFF"), ("#5F646B", "#FBFAF6"),
    ("#B42318", PAPER), ("#8F1C13", "#F8E4DF"),
    ("#5B3A86", PAPER), ("#5B3A86", "#ECE5F3"),
    ("#2C5041", "#E2ECE6"), ("#33594A", PAPER),
    ("#6E4300", "#FBEBC2"), ("#6E4300", PAPER),
    ("#FFFFFF", "#B42318"),
]


@pytest.mark.parametrize("fg,bg", TEXT_PAIRS)
def test_text_pairs_pass_aa(fg, bg):
    assert ratio(fg, bg) >= 4.5, f"{fg} on {bg}: {ratio(fg, bg):.2f}"


def test_amber_line_passes_non_text_contrast():
    assert ratio("#B07A0C", PAPER) >= 3.0


def test_palette_matches_stylesheet():
    css = open("web/css/tokens.css").read().lower()  # the palette lives in the tokens file
    for hex_colour in ["#f6f4ee", "#17191c", "#c9c1af", "#b42318", "#5b3a86", "#33594a", "#f2b833"]:
        assert hex_colour in css, hex_colour
