"""The v2 tools (rxtwin/templates_v2.json) on the real store, checked against a second implementation in plain
Python over data/csv (rxtwin/reference_v2.py), plus their input rules."""
from __future__ import annotations

import random
from pathlib import Path

import pytest

from rxtwin import templates_v2
from rxtwin.reference_v2 import ReferenceV2
from rxtwin.tools import Tools, ToolInputError

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "store" / "rxtwin.rl"
CSV = ROOT / "data" / "csv"
TODAY = "2026-12-10"
DATES = ["2023-07-19", "2024-09-26", TODAY]
MEASURES = ["totals", "products_in_force", "products_naming_a_plant", "products_naming_no_plant",
            "top_plants", "top_labelers", "top_drugs", "plants_by_country"]

pytestmark = pytest.mark.skipif(not STORE.exists() or not (CSV / "product.csv").exists(), reason="needs the real store")


@pytest.fixture(scope="module")
def tools():
    templates_v2.install()
    t = Tools(STORE, today=TODAY)
    yield t
    t.close()


@pytest.fixture(scope="module")
def ref():
    return ReferenceV2(CSV)


@pytest.mark.parametrize("on", DATES)
@pytest.mark.parametrize("measure", MEASURES)
def test_store_summary_matches_the_csv_count(tools, ref, measure, on):
    rows = tools.run("store_summary", {"measure": measure, "on_date": on, "limit": 100})["rows"]
    assert all(r["measure"] == measure and r["on_date"] == on for r in rows)
    assert [(r["key"], r["value"]) for r in rows] == ref.summary(measure, on, 100)


def test_store_summary_parts_add_up(tools):
    v = {m: tools.run("store_summary", {"measure": m})["rows"][0]["value"]
         for m in ("products_in_force", "products_naming_a_plant", "products_naming_no_plant")}
    assert v["products_naming_a_plant"] + v["products_naming_no_plant"] == v["products_in_force"], v


def test_drug_labelers_matches_the_csv_count(tools, ref):
    rng = random.Random(7)
    drugs = sorted(ref.drug)
    sample = rng.sample(drugs, 80) + ["HEPARIN|INJ", "CITRIC ACID + DEXTROSE + SODIUM CITRATE|INJ"]
    for on in DATES:
        for drug in sample:
            rows = tools.run("drug_labelers", {"drug": drug, "on_date": on, "limit": 200})["rows"]
            rows = [r for r in rows if r["drug_id"] == drug]
            want = ref.drug_labelers(drug, on)
            assert rows, drug
            if not want:
                assert [r["verdict"] for r in rows] == ["NONE_FOUND"] and rows[0]["labelers"] == 0, (drug, on)
                continue
            assert {r["labeler_id"]: r["products"] for r in rows} == want, (drug, on)
            assert all(r["labelers"] == len(want) and r["verdict"] == "FOUND" for r in rows)
            assert all(r["labeler_duns"] == ref.labeler[r["labeler_id"]]["duns"] for r in rows)
            assert all(r["ndcs"] == sorted(r["ndcs"]) and len(r["ndcs"]) == min(20, r["products"]) for r in rows)


def test_drug_labelers_by_name_and_unknown(tools):
    r = tools.run("drug_labelers", {"drug": "heparin"})
    assert "HEPARIN|INJ" in {x["drug_id"] for x in r["rows"]}
    assert {x["drug_id"] for x in tools.run("drug_labelers", {"drug": "HEPARIN|INJ"})["rows"]} == {"HEPARIN|INJ"}
    r = tools.run("drug_labelers", {"drug": "no such drug at all"})
    assert r["verdict"] == "NOT_FOUND" and len(r["rows"]) == 1


@pytest.mark.parametrize("target", [{"event": "helene-2024"}, {"event": "rocky-mount-2023"}, {"plant": "093132819"},
                                    {"plant": "S059140764", "on_date": "2024-09-26"}, {"on_date": "2023-01-01"}, {}])
def test_check_list_matches_the_csv_statuses(tools, ref, target):
    rng = random.Random(11)
    ndcs = rng.sample(sorted(ref.product), 48) + ["0942-0641", "99999-9999"]
    r = tools.run("check_list", {"ndcs": ndcs, **target})
    rows = r["rows"]
    assert [x["line"] for x in rows] == list(range(1, 51)) and [x["input"] for x in rows] == ndcs
    if "event" in target:
        ev = ref.event[target["event"]]
        on = target.get("on_date") or ev["date"]
        tduns = {ref.site[s]["duns"] for s in ref.hits[target["event"]]}
    elif "plant" in target:
        on = target.get("on_date") or TODAY
        tduns = {s["duns"] for s in ref.site.values() if s["duns"] == target["plant"].lstrip("Ss").zfill(9)}
    else:
        on, tduns = target.get("on_date") or TODAY, None
    for x in rows:
        assert x["on_date"] == on
        assert (x["status"], x["exposure"]) == ref.check_one(x["input"], on, tduns), x
        if x["ndc"]:
            assert {p["duns"] for p in x["plants"]} == ref.plants(x["ndc"], on)


def test_check_list_agrees_with_check_against_event(tools):
    ndcs = ["0942-0641", "0338-0049", "0409-4888", "63323-047", "0264-9587"]
    rows = tools.run("check_list", {"ndcs": ndcs, "event": "helene-2024"})["rows"]
    for x in rows:
        v1 = tools.run("check_against_event", {"ndc": x["input"], "event": "helene-2024"})
        assert x["exposure"] == v1["verdict"], x["input"]


def test_lookup_product_gives_the_labeler_duns(tools, ref):
    r = tools.run("lookup_product", {"text": "0942-0641"})
    top = r["rows"][0]
    assert top["ndc"] == "0942-0641" and top["labeler"] == "Fenwal, Inc." and top["labeler_duns"] == "794519020"
    assert top["label_in_force"] is True and top["plants"] >= 1
    by_duns = tools.run("lookup_product", {"text": "794519020", "limit": 50})["rows"]
    assert by_duns and all(x["labeler_duns"] == "794519020" for x in by_duns)
    for x in tools.run("lookup_product", {"text": "heparin", "limit": 50})["rows"]:
        assert x["labeler_duns"] == ref.labeler[x["labeler_id"]]["duns"]


PASTED = ["0942-0641", "09420641", "0942-0641-02", "00942-0641-02", "00942064102", "0942064102", " 0942-0641 ",
          "0942-0641,", "NDC 0942-0641", "ndc: 0942-0641-02", "0942–0641", "0942 0641 02", "'0942-0641';", "(0942-0641)."]


@pytest.mark.parametrize("text", PASTED)
def test_every_pasted_form_finds_the_product(tools, text):
    assert tools.run("who_makes", {"ndc": text})["rows"][0]["ndc"] == "0942-0641", text
    assert tools.run("check_list", {"ndcs": [text]})["rows"][0]["ndc"] == "0942-0641", text
    assert tools.run("lookup_product", {"text": text})["rows"][0]["ndc"] == "0942-0641", text


def test_a_product_with_two_labelers_is_one_row(tools):
    r = tools.run("check_list", {"ndcs": ["25021-826", "0942-0641"]})
    assert len(r["rows"]) == 2 and [x["duns"] for x in r["rows"][0]["labelers"]] == ["080579617", "796852890"]
    r = tools.run("lookup_product", {"text": "25021-826"})
    assert len(r["rows"]) == 1 and len(r["rows"][0]["labelers"]) == 2


def test_check_list_input_rules(tools):
    r = tools.run("check_list", {"ndcs": "0942-0641, 0338-0049\n0942-0641;"})
    assert r["args"]["ndcs"] == ["0942-0641", "0338-0049"] and len(r["rows"]) == 2
    with pytest.raises(ToolInputError, match="at most 50 NDCs in one call, got 51"):
        tools.run("check_list", {"ndcs": [f"0409-{i:04d}" for i in range(51)]})
    for empty in ([], "", [" ", None], ","):
        with pytest.raises(ToolInputError, match="ndcs is required"):
            tools.run("check_list", {"ndcs": empty})
    with pytest.raises(ToolInputError, match="plant must be a DUNS number"):
        tools.run("check_list", {"ndcs": ["0942-0641"], "plant": "Marion"})
    r = tools.run("check_list", {"ndcs": ["0942-0641"], "event": "no-such-event"})
    assert r["rows"][0]["exposure"] == "NOT_FOUND"


def test_store_summary_input_rules(tools):
    with pytest.raises(ToolInputError, match="measure must be one of totals"):
        tools.run("store_summary", {"measure": "everything"})
    assert tools.run("store_summary", {"measure": " TOP_PLANTS ", "limit": 2})["args"]["measure"] == "top_plants"


def test_surface_limits():
    """rxtwin/inputs.py, in front of every surface: a list is counted as sent, and a limit below 1 is refused."""
    from rxtwin import inputs
    inputs.install()
    t = Tools(STORE, today=TODAY)
    try:
        with pytest.raises(ToolInputError, match="at most 50 NDCs in one call, got 51; split the list"):
            t.run("check_list", {"ndcs": ["0942-0641"] * 51})
        with pytest.raises(ToolInputError, match="at most 50 NDCs in one call, got 51"):
            t.run("check_list", {"ndcs": ",".join(["0942-0641"] * 51)})
        assert len(t.run("check_list", {"ndcs": ["0942-0641"] * 50})["rows"]) == 1
        for bad in (0, "0", -3):
            with pytest.raises(ToolInputError, match="limit must be at least 1"):
                t.run("store_summary", {"measure": "top_labelers", "limit": bad})
            with pytest.raises(ToolInputError, match="limit must be at least 1"):
                t.run("find_product", {"text": "heparin", "limit": bad})
        assert len(t.run("store_summary", {"measure": "top_labelers", "limit": 1})["rows"]) == 1
    finally:
        t.close()
