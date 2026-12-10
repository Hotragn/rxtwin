"""verify replays saved openFDA and DailyMed responses for Fenwal ACD-A (0942-0641), fetched live on 2026-12-10."""
from pathlib import Path

from rxtwin.verify import Fetcher, manufacture_duns, parse_spl, verify

LIVE = Path(__file__).parent / "fixtures" / "live" / "0942-0641"
SETIDS = ["22805f0d-ba58-41ea-b245-19980abcda22", "ab19b011-0a51-4f04-9881-d9fc7cae95ae"]


def store_like(duns="059140764", labeler="Fenwal, Inc.", versions=(6, 7)):
    return {"status": "NAMED", "rows": [
        {"ndc": "0942-0641", "labeler": labeler, "site_duns": duns, "setid": s, "version": v}
        for s, v in zip(SETIDS, versions)]}


def test_parse_saved_fenwal_labels():
    v7 = parse_spl((LIVE / f"spl_{SETIDS[1]}.xml").read_bytes())
    assert (v7["setid"], v7["version"], v7["effective"], v7["labeler"]) == (SETIDS[1], 7, "2025-11-25", "Fenwal, Inc.")
    assert manufacture_duns(v7, "0942-0641") == ["059140764"]
    assert manufacture_duns(v7, "0000-0000") == []
    v6 = parse_spl((LIVE / f"spl_{SETIDS[0]}.xml").read_bytes())
    assert v6["version"] == 6 and manufacture_duns(v6, "0942-0641") == ["059140764"]


def test_verify_offline_matches_a_correct_store():
    res = verify("0942-0641", store_like(), Fetcher(LIVE, offline=True))
    assert res["verified"] is True
    assert [h["hop"] for h in res["hops"]] == ["labeler", "factory", "factory"]
    assert {h["setid"] for h in res["hops"][1:]} == set(SETIDS)


def test_verify_offline_catches_a_wrong_factory_or_labeler():
    assert verify("0942-0641", store_like(duns="023648251"), Fetcher(LIVE, offline=True))["verified"] is False
    assert verify("0942-0641", store_like(labeler="Baxter"), Fetcher(LIVE, offline=True))["verified"] is False


def test_verify_says_when_the_label_changed_since_the_build():
    res = verify("0942-0641", store_like(duns="023648251", versions=(5, 6)), Fetcher(LIVE, offline=True))
    details = {h["setid"]: h["detail"] for h in res["hops"][1:]}
    assert details[SETIDS[1]].startswith("label changed since the store was built")


def test_a_live_run_writes_outside_the_repo_unless_save_is_given():
    from rxtwin.verify import LIVE_DIR, response_folder
    live = response_folder("0942-0641")
    assert LIVE_DIR not in live.parents and live.exists() and not any(live.iterdir())
    live.rmdir()
    assert response_folder("0942-0641", save=True) == LIVE_DIR / "0942-0641"
    assert response_folder("0942-0641", offline=True) == LIVE_DIR / "0942-0641"
    assert response_folder("0942-0641", "x/y", offline=True) == Path("x/y")
