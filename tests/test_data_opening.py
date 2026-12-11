"""The opening case must hold in the data: both Fenwal ACD-A labels (500 mL set 22805f0d, 1000 mL set ab19b011)
were in force on 2024-09-26 with version 6, and both name Baxter's North Cove DUNS 059140764 as the factory."""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NDC, NC = "0942-0641", "S059140764"
BAG_500, BAG_1000 = "22805f0d-ba58-41ea-b245-19980abcda22", "ab19b011-0a51-4f04-9881-d9fc7cae95ae"


def made_at_rows():
    with open(os.path.join(ROOT, "data", "csv", "made_at.csv"), newline="") as f:
        r = csv.reader(f)
        next(r)
        return [x for x in r if x[0] == NDC]


def test_made_at_has_the_1000_ml_v6_row_ending_where_v7_starts():
    rows = made_at_rows()
    v6 = [r for r in rows if r[1] == NC and r[4] == BAG_1000 and r[5] == "6"]
    v7 = [r for r in rows if r[1] == NC and r[4] == BAG_1000 and r[5] == "7"]
    assert len(v6) == 1 and len(v7) == 1, rows
    assert v6[0][2].startswith("2022-"), v6[0]       # from: v6's DailyMed published date
    assert v6[0][3] == v7[0][2], (v6[0], v7[0])      # to: v7's from
    assert v6[0][2] <= "2024-09-26" < v6[0][3]       # in force on the Helene date


def test_500_ml_v6_names_north_cove_on_the_event_date():
    v6 = [r for r in made_at_rows() if r[1] == NC and r[4] == BAG_500 and r[5] == "6"]
    assert len(v6) == 1 and v6[0][2] <= "2024-09-26" < v6[0][3], v6


def test_check_against_event_says_same_plant_with_both_v6_edges():
    from rxtwin.tools import Tools
    r = Tools(today="2026-12-10").check_against_event(NDC, "helene-2024", "2024-09-26")
    assert r["verdict"] == "SAME_PLANT", r
    edges = {(x["setid"], x["version"]) for row in r["rows"] for x in row["rels"] if x["type"] == "MADE_AT"}
    assert {(BAG_500, 6), (BAG_1000, 6)} <= edges, edges
