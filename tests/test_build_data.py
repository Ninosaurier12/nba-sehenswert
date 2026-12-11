import datetime
import json
from pathlib import Path

import pytest

import build_data
from spoiler import METRIC_KEYS, find_spoilers

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"
DAY = datetime.date(2026, 12, 10)


def fixture_summary(event_id):
    paths = list(FIXTURES.glob(f"summary_*_{event_id}.json"))
    return json.loads(paths[0].read_text()) if paths else None


@pytest.fixture
def day_data():
    scoreboard = json.loads((FIXTURES / "scoreboard_20261210.json").read_text())
    return build_data.build_day(DAY, scoreboard, fixture_summary)


def test_aufbau(day_data):
    assert day_data["date"] == "2026-12-10"
    assert len(day_data["games"]) == 13
    final = [g for g in day_data["games"] if g["status"] == "final"]
    assert len(final) == 3  # nur für drei Spiele liegen summary-Fixtures vor
    for g in final:
        assert set(g["metrics"]) == METRIC_KEYS
    for g in day_data["games"]:
        assert set(g) <= {"id", "away", "home", "status", "metrics"}
        assert set(g["away"]) == set(g["home"]) == {"abbr", "name", "color"}


def test_ohne_spieldaten_noch_nicht_bewertbar(day_data):
    pending = [g for g in day_data["games"] if g["status"] == "pending"]
    assert pending and all("metrics" not in g for g in pending)


def test_nicht_beendete_spiele_werden_nicht_bewertet():
    scoreboard = json.loads((FIXTURES / "scoreboard_20261210.json").read_text())
    for e in scoreboard["events"]:
        e["competitions"][0]["status"]["type"]["name"] = "STATUS_IN_PROGRESS"
    result = build_data.build_day(DAY, scoreboard, fixture_summary)
    assert all(g["status"] == "pending" for g in result["games"])


def test_tagesdaten_ohne_spoiler(day_data):
    assert find_spoilers(day_data) == []


def test_reihenfolge_verraet_nichts(day_data):
    ids = [g["id"] for g in day_data["games"]]
    assert ids == sorted(ids)


def test_schreiben_verweigert_spoiler(tmp_path):
    with pytest.raises(ValueError):
        build_data.write_json(tmp_path / "x.json", {"games": [{"score": "101"}]})
    assert not (tmp_path / "x.json").exists()


@pytest.mark.parametrize("path", sorted((ROOT / "data").glob("*.json")), ids=lambda p: p.name)
def test_veroeffentlichte_dateien_ohne_spoiler(path):
    obj = json.loads(path.read_text())
    assert find_spoilers(obj) == []
    for g in obj.get("games", []):
        assert set(g.get("metrics", {})) <= METRIC_KEYS


def test_dunkle_teamfarbe_wird_durch_zweitfarbe_ersetzt():
    dark = build_data._accent({"color": "000000", "alternateColor": "ffffff"})
    assert dark == "#ffffff"
    assert build_data._accent({"color": "007a33", "alternateColor": "ffffff"}) == "#007a33"
    assert build_data._accent({"color": "000000"}) == "#000000"  # ohne Zweitfarbe bleibt sie
