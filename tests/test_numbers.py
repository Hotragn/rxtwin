"""docs/numbers.json: every printed number recomputes, and a wrong one is caught."""
import copy

from docs import numbers


def test_every_registered_number_recomputes_and_is_printed_as_registered():
    errors = numbers.check(numbers.load())
    assert errors == []


def test_pending_entries_carry_no_value():
    for e in numbers.load()["numbers"]:
        if e["kind"] == "pending":
            assert e.get("value") in (None, ""), e["id"]
            assert not e.get("appears"), e["id"]


def test_a_wrong_value_fails_the_check():
    reg = copy.deepcopy(numbers.load())
    entry = next(e for e in reg["numbers"] if e["id"] == "store.nodes")
    entry["value"] = str(int(entry["value"]) + 1)
    errors = numbers.check(reg)
    assert any(err.startswith("store.nodes: registry says") for err in errors)


def test_a_reworded_page_fails_the_check():
    reg = copy.deepcopy(numbers.load())
    entry = next(e for e in reg["numbers"] if e["id"] == "propublica.matched")
    line = next(a for a in entry["appears"] if a["file"] == "README.md")
    line["text"] = "matched more than 39,250 drugs we made up"
    errors = numbers.check(reg)
    assert any("no longer prints" in err for err in errors)


def test_every_site_page_is_scanned():
    # New pages (/app/, /eval/, /docs/, /judges/) are copy the moment they exist.
    scanned = {rel for rel, _ in numbers.scan_files()}
    for path in (numbers.ROOT / "web").rglob("*.html"):
        rel = path.relative_to(numbers.ROOT).as_posix()
        if rel.startswith(numbers.SCAN_SKIP_DIRS):
            continue
        assert rel in scanned, rel



def test_a_stale_output_block_fails_the_check():
    reg = copy.deepcopy(numbers.load())
    entry = next(e for e in reg["numbers"] if e["id"] == "readme.demo_output")
    entry["block"]["argv"] = ["{python}", "-m", "rxtwin", "check", "0942-0641", "--against-event", "rocky-mount-2023"]
    errors = numbers.check(reg)
    assert any(err.startswith("readme.demo_output:") for err in errors)


def test_a_diagram_that_disagrees_with_its_tool_fails_the_check():
    reg = copy.deepcopy(numbers.load())
    entry = next(e for e in reg["numbers"] if e["id"] == "diagram.fenwal_path")
    entry["diagram"]["tool"]["args"] = {"ndc": "0942-0641", "event": "rocky-mount-2023"}
    errors = numbers.check(reg)
    assert any(err.startswith("diagram.fenwal_path:") for err in errors)


def test_a_port_in_a_url_is_not_a_claim():
    from docs import numbers as N
    text = "serves it at http://127.0.0.1:8000 and localhost:8766, with 93 products"
    spans = [m.span() for m in N.URL.finditer(text)]
    flagged = [m.group() for m in N.NUM.finditer(text) if not any(a <= m.start() and m.end() <= b for a, b in spans)]
    assert flagged == ["93"]


def test_relocate_follows_text_to_its_new_page(monkeypatch):
    from docs import numbers as N
    pages = {"web/index.html": "nothing here now", "web/app/index.html": "It holds 11,860 nodes today"}
    monkeypatch.setattr(N, "scan_files", lambda: [(k, "html") for k in pages])
    monkeypatch.setattr(N, "copy_text", lambda rel, how=None: pages.get(rel, ""))
    reg = {"numbers": [{"id": "x", "value": "11,860", "kind": "literal", "appears": [
        {"file": "web/index.html", "text": "It holds 11,860 nodes"},
        {"file": "web/index.html", "text": "gone for good 11,860"}]}]}
    notes = N.relocate(reg)
    assert reg["numbers"][0]["appears"] == [{"file": "web/app/index.html", "text": "It holds 11,860 nodes"}]
    assert len(notes) == 2 and "dropped" in notes[1]
