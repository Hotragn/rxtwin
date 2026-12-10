"""Typed tools on the hand-written fixture store (tests/fixtures/csv).

Expected values come from the fixture's design (see tests/fixtures/README.md), not from tool output.
"""
import hashlib
import json
from pathlib import Path

import pytest

from rxtwin.build import build_store
from rxtwin.reference import Reference
from rxtwin.tools import ToolInputError, Tools, ndc_candidates, rows_sha256

CSV = Path(__file__).parent / "fixtures" / "csv"
TODAY = "2026-12-10"
FLOOD = "fixture-flood"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    path = tmp_path_factory.mktemp("fx") / "fixture.rl"
    build_store(CSV, path)
    return path


@pytest.fixture(scope="module")
def tools(store):
    t = Tools(store, today=TODAY)
    yield t
    t.close()


@pytest.fixture(scope="module")
def ref():
    return Reference(CSV)


def verdict(tools, a, b, on=None):
    return tools.check_backup(a, b, on)["verdict"]


# Verdicts, one per fixture case.
@pytest.mark.parametrize("a,b,on,expected", [
    ("0001-0001", "0002-0002", None, "SAME_PLANT"),         # different labeler, same plant (the Fenwal shape)
    ("0001-0001", "00003-001", None, "SAME_REGISTRANT"),     # other plant, same registrant
    ("0001-0001", "0004-0004", None, "UNKNOWN"),             # candidate label names only a packer
    ("0004-0004", "0001-0001", None, "UNKNOWN"),
    ("0001-0001", "0005-0005", None, "NO_SHARED_SOURCE"),
    ("0001-0001", "0006-0006", "2024-01-01", "SAME_PLANT"),  # label version 1 named the North Plant
    ("0001-0001", "0006-0006", "2024-06-01", "NO_SHARED_SOURCE"),  # version 2 starts that day
    ("0001-0001", "0006-0006", None, "NO_SHARED_SOURCE"),
    ("0001-0001", "0009-0012", None, "NO_SHARED_SOURCE"),    # unregistered plant: no shared site, no known registrant
    ("0001-0001", "9999-9999", None, "NOT_FOUND"),
])
def test_check_backup_verdicts(tools, a, b, on, expected):
    assert verdict(tools, a, b, on) == expected


def test_same_plant_path_names_the_shared_site_and_both_labels(tools):
    res = tools.check_backup("0001-0001", "0002-0002")
    keys = [[n["key"] for n in r["nodes"]] for r in res["rows"]]
    assert keys == [["0001-0001", "S012345678", "0002-0002"]] * 2
    setids = sorted(r["rels"][1]["setid"] for r in res["rows"])
    assert setids == ["set-brand-a", "set-brand-b"]  # one product, two labels in force
    assert {r["candidate_labeler"] for r in res["rows"]} == {"Brandco"}


def test_same_registrant_path_goes_through_the_registrant(tools):
    rows = tools.check_backup("0001-0001", "00003-001")["rows"]
    assert [n["key"] for n in rows[0]["nodes"]] == ["0001-0001", "S012345678", "R001000001", "S023648251", "00003-001"]


def test_unknown_says_which_label_names_no_factory(tools):
    rows = tools.check_backup("0001-0001", "0004-0004")["rows"]
    assert [(r["fact"], r["side"]) for r in rows if r["fact"] == "NO_FACTORY_ON_LABEL"] == [("NO_FACTORY_ON_LABEL", "candidate")]


def test_check_backup_list_matches_single_checks(tools):
    pairs = [["0001-0001", "0002-0002"], ["0001-0001", "00003-001"], ["0001-0001", "0004-0004"], ["0001-0001", "nope"]]
    res = tools.check_backup_list(pairs)
    assert res["verdicts"] == {"0": "SAME_PLANT", "1": "SAME_REGISTRANT", "2": "UNKNOWN", "3": "NOT_FOUND"}
    single = tools.check_backup("0001-0001", "00003-001")
    assert [dict(r, pair=0) for r in res["rows"] if r["pair"] == 1] == single["rows"]


def test_who_makes(tools):
    named = tools.who_makes("0002-0002")
    assert named["status"] == "NAMED"
    assert {r["site_duns"] for r in named["rows"]} == {"012345678"}
    assert tools.who_makes("0004-0004")["status"] == "LABEL_NAMES_NO_FACTORY"
    assert tools.who_makes("0004-0011")["status"] == "LABEL_NAMES_NO_FACTORY"
    assert tools.who_makes("1234-5678")["status"] == "NOT_FOUND"
    assert {r["site_duns"] for r in tools.who_makes("0006-0006", "2024-01-01")["rows"]} == {"012345678"}


def test_duns_keeps_leading_zero(tools):
    rows = tools.who_makes("00003-001")["rows"]
    assert rows[0]["site_duns"] == "023648251"


def test_check_against_event(tools):
    hit = tools.check_against_event("0002-0002", FLOOD)
    assert hit["verdict"] == "SAME_PLANT"
    assert hit["note"].startswith("This label names a plant the event hit")
    assert tools.check_against_event("00003-001", FLOOD)["verdict"] == "SAME_REGISTRANT"
    assert tools.check_against_event("0005-0005", FLOOD)["verdict"] == "NO_SHARED_SOURCE"
    assert tools.check_against_event("0004-0004", FLOOD)["verdict"] == "UNKNOWN"
    assert tools.check_against_event("0005-0005", "no-such-event")["verdict"] == "NOT_FOUND"
    # The event date (2024-09-26) is the default: Sixco had moved to its own plant by then.
    assert tools.check_against_event("0006-0006", FLOOD)["rows"][0]["on_date"] == "2024-09-26"
    assert tools.check_against_event("0006-0006", FLOOD)["verdict"] == "NO_SHARED_SOURCE"
    assert tools.check_against_event("0006-0006", FLOOD, "2024-01-01")["verdict"] == "SAME_PLANT"


def test_plant_exposure_by_duns_and_name_and_date(tools):
    today = {r["ndc"] for r in tools.plant_exposure("012345678")["rows"]}
    assert today == {"0001-0001", "0002-0002", "0008-0008", "0001-0008", "0001-0010"}
    assert {r["ndc"] for r in tools.plant_exposure("12345678")["rows"]} == today  # zero padded
    then = {r["ndc"] for r in tools.plant_exposure("north plant", "2024-01-01")["rows"]}
    assert then == today | {"0006-0006"}


def test_label_history_shows_the_change(tools):
    rows = tools.label_history("0006-0006")["rows"]
    assert [(r["version"], r["from"], r["to"], r["site_duns"]) for r in rows] == [
        (1, "2023-01-01", "2024-06-01", "012345678"), (2, "2024-06-01", "9999-12-31", "066666666")]
    roles = {r["role"] for r in tools.label_history("0004-0004")["rows"]}
    assert roles == {"other"}


def test_nearest_same_drug_first_then_substitute(tools):
    res = tools.nearest_independent_source("0001-0001", avoid_event=FLOOD)
    assert res["verdict"] == "FOUND"
    got = [(r["candidate_ndc"], r["hops"]) for r in res["rows"]]
    assert got == [("0005-0005", 3), ("0006-0006", 3), ("0009-0012", 3), ("0007-0007", 4)]
    assert res["rows"][0]["avoid_sites"] == ["S012345678"]
    assert res["rows"][0]["avoid_registrants"] == ["R001000001"]
    # Brandco (same plant) and Thirdco (same registrant) are never offered.
    assert not {"0002-0002", "00003-001"} & {c for c, _ in got}


def test_nearest_respects_the_label_in_force(tools):
    before = {r["candidate_ndc"] for r in tools.nearest_independent_source("0001-0001", "2024-01-01")["rows"]}
    assert "0006-0006" not in before  # in Jan 2024 Sixco's label still named the North Plant


def test_nearest_substitute_only_none_and_unknown(tools):
    sub = tools.nearest_independent_source("0008-0008", avoid_event=FLOOD)
    assert [(r["candidate_ndc"], r["hops"], r["same_drug"]) for r in sub["rows"]] == [("0005-0009", 4, False)]
    assert tools.nearest_independent_source("0001-0010", avoid_event=FLOOD)["verdict"] == "NONE_FOUND"
    assert tools.nearest_independent_source("0004-0011")["verdict"] == "UNKNOWN"
    assert tools.nearest_independent_source("0001-0001", avoid_event="nope")["verdict"] == "NOT_FOUND"


def test_plants_you_cant_lose(tools):
    rows = tools.plants_you_cant_lose()["rows"]
    assert [(r["drug_id"], r["site_duns"], r["labelers"]) for r in rows] == [
        ("MONODRUG|INJ", "012345678", 2), ("ALTCITRATE|INJ", "077777777", 1),
        ("LONELY|INJ", "012345678", 1), ("MONOSUB|INJ", "055555555", 1)]
    north = [r for r in rows if r["site_duns"] == "012345678"]
    assert {r["plant_drugs"] for r in north} == {2}
    down = tools.plants_you_cant_lose(avoid_event=FLOOD)["rows"]
    assert [r["drug_id"] for r in down if r["down"]] == ["MONODRUG|INJ", "LONELY|INJ"]


def test_outage_impact(tools):
    rows = tools.outage_impact(FLOOD)["rows"]
    assert {r["ndc"]: r["verdict"] for r in rows} == {
        "0001-0010": "NONE_FOUND", "0001-0001": "FOUND", "0002-0002": "FOUND", "0001-0008": "FOUND", "0008-0008": "FOUND"}
    assert rows[0]["verdict"] == "NONE_FOUND"


def test_find_product(tools):
    rows = tools.find_product("acd")["rows"]
    assert len(rows) == 7 and all(r["drug_id"] == "ACD-A|INJ" for r in rows)
    assert tools.find_product("0005-0009-01")["rows"][0]["ndc"] == "0005-0009"
    assert tools.find_product("fiveco", limit=1)["rows"] == [tools.find_product("fiveco")["rows"][0]]


# Normalization and the result envelope.
@pytest.mark.parametrize("text,expected", [
    ("0942-0641", "0942-0641"), (" 0942-0641 ", "0942-0641"), ("0942-0641-01", "0942-0641"),
    ("00942-0641", "0942-0641"), ("00942064101", "0942-0641"), ("0942064101", "0942-0641"),
    ("63323-0565", "63323-565"),
])
def test_ndc_candidates_include_the_store_form(text, expected):
    assert expected in ndc_candidates(text)


def test_messy_ndc_input_gives_the_same_rows(tools):
    a = tools.who_makes("0002-0002")
    b = tools.who_makes("  00002-0002-01 ")
    assert a["rows_sha256"] == b["rows_sha256"]


def test_envelope_and_hash(tools):
    res = tools.check_backup("0001-0001", "0002-0002")
    assert set(res) >= {"tool", "args", "template_id", "rows", "rows_sha256", "verdict"}
    canon = json.dumps(res["rows"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert res["rows_sha256"] == hashlib.sha256(canon.encode()).hexdigest() == rows_sha256(res["rows"])
    assert "rl-id" not in canon  # business keys only, never element ids
    assert tools.check_backup("0001-0001", "0002-0002")["rows_sha256"] == res["rows_sha256"]
    assert res["template_id"].startswith("check_backup_list@")


@pytest.mark.parametrize("call", [
    lambda t: t.check_backup("", "0001-0001"),
    lambda t: t.who_makes("0001-0001", "2024-13-40"),
    lambda t: t.run("who_makes", {"ndc": "0001-0001", "bogus": 1}),
    lambda t: t.run("drop_everything", {}),
    lambda t: t.check_backup_list([]),
])
def test_bad_input_is_refused(tools, call):
    with pytest.raises(ToolInputError):
        call(tools)


def test_tools_never_change_the_store_file(store):
    before = hashlib.sha256(store.read_bytes()).hexdigest()
    t = Tools(store, today=TODAY)
    t.check_backup("0001-0001", "0002-0002")
    t.plants_you_cant_lose()
    t.close()
    assert hashlib.sha256(store.read_bytes()).hexdigest() == before


# Cross-check against the independent plain-Python implementation, on every pair.
DATES = ["2021-06-01", "2024-01-01", "2024-09-26", TODAY]


def test_every_pair_agrees_with_reference(tools, ref):
    products = sorted(ref.product)
    for on in DATES:
        pairs = [[a, b] for a in products for b in products]
        res = tools.check_backup_list(pairs, on)
        for i, (a, b) in enumerate(pairs):
            assert res["verdicts"][str(i)] == ref.check_backup(a, b, on), (a, b, on)


def test_status_exposure_event_agree_with_reference(tools, ref):
    for on in DATES:
        for p in ref.product:
            assert tools.who_makes(p, on)["status"] == ref.who_makes_status(p, on)
            assert tools.check_against_event(p, FLOOD, on)["verdict"] == ref.check_against_event(p, FLOOD, on)
        for s in ref.site.values():
            assert {r["ndc"] for r in tools.plant_exposure(s["duns"], on)["rows"]} == ref.plant_exposure(s["duns"], on)
        assert {r["drug_id"]: "S" + r["site_duns"] for r in tools.plants_you_cant_lose(on, 500)["rows"]} == ref.plants_you_cant_lose(on)


def test_nearest_agrees_with_reference(tools, ref):
    for on in DATES:
        for p in ref.product:
            for event in (None, FLOOD):
                res = tools.nearest_independent_source(p, on, event, limit=100)
                v, found = ref.nearest(p, on, event)
                assert res["verdict"] == v, (p, on, event)
                if v == "FOUND":
                    assert {(r["candidate_ndc"], "S" + r["site_duns"], r["hops"]) for r in res["rows"]} == found


def test_outage_impact_agrees_with_reference(tools, ref):
    rows = tools.outage_impact(FLOOD)["rows"]
    expected = ref.outage_impact(FLOOD)
    assert {r["ndc"] for r in rows} == set(expected)
    for r in rows:
        v, found = expected[r["ndc"]]
        assert r["verdict"] == v
        if v == "FOUND":
            min_hops = min(h for _, _, h in found)
            assert (r["candidate_ndc"], "S" + r["candidate_site_duns"], r["hops"]) in found and r["hops"] == min_hops
