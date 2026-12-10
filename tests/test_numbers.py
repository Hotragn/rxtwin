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
    entry["appears"][0]["text"] = "matched more than 39,250 drugs we made up"
    errors = numbers.check(reg)
    assert any("no longer prints" in err for err in errors)
