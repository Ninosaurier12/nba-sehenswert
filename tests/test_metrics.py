"""Metriken an echten Fixtures und an konstruierten Mini-Spielen.

Bewusst ohne konkrete Endstände echter Spiele: Die Tests prüfen Kategorien,
damit weder Code noch Testausgabe etwas verraten.
"""
import json
from pathlib import Path

import pytest

from metrics import game_metrics

FIXTURES = Path(__file__).parent / "fixtures"


def load(kind):
    (path,) = FIXTURES.glob(f"summary_{kind}_*.json")
    return json.loads(path.read_text())


def header_margin(summary):
    scores = [int(c["score"]) for c in summary["header"]["competitions"][0]["competitors"]]
    return abs(scores[0] - scores[1]), sum(scores)


@pytest.mark.parametrize("kind", ["knapp", "blowout", "verlaengerung", "comeback"])
def test_endstand_passt_zum_kopf(kind):
    s = load(kind)
    m = game_metrics(s)
    assert (m["final_margin"], m["total_points"]) == header_margin(s)


def test_knappes_spiel():
    m = game_metrics(load("knapp"))
    assert m["final_margin"] <= 3
    assert m["clutch_max_margin"] <= 5
    assert m["overtime_periods"] == 0


def test_blowout():
    m = game_metrics(load("blowout"))
    assert m["final_margin"] >= 20
    assert m["clutch_lead_changes"] == 0
    assert m["overtime_periods"] == 0


def test_verlaengerung():
    m = game_metrics(load("verlaengerung"))
    assert m["overtime_periods"] >= 1


def test_comeback():
    m = game_metrics(load("comeback"))
    assert m["comeback"] >= 15
    assert m["final_margin"] <= 3


@pytest.mark.parametrize("kind", ["knapp", "blowout", "verlaengerung", "comeback"])
def test_plausible_werte(kind):
    m = game_metrics(load(kind))
    assert 150 <= m["total_points"] <= 320
    assert 10 <= m["top_points"] <= 80
    assert m["comeback"] >= 0 and m["lead_changes"] >= m["clutch_lead_changes"]


def play(home, away, period=1, clock="10:00"):
    return {"homeScore": home, "awayScore": away,
            "period": {"number": period}, "clock": {"displayValue": clock}}


def mini(plays, players=()):
    keys = ["points", "rebounds", "assists", "steals", "blocks"]
    return {"plays": plays, "boxscore": {"players": [{"statistics": [
        {"keys": keys, "athletes": [{"stats": [str(v) for v in p]} for p in players]}]}]}}


def test_fuehrungswechsel_gleichstaende_und_comeback():
    # Heim 2:0, Gleichstand, Gast führt 2:7, Heim dreht auf 9:7 (Sieg)
    m = game_metrics(mini([play(2, 0), play(2, 2), play(2, 7), play(9, 7, 4, "1:00")]))
    assert m["ties"] == 1
    assert m["lead_changes"] == 2          # Heim->Gast (über Gleichstand), Gast->Heim
    assert m["clutch_lead_changes"] == 1   # nur der letzte in den letzten 5 Minuten
    assert m["clutch_max_margin"] == 5     # Abstand beim Eintritt in die Schlussphase
    assert m["comeback"] == 5
    assert m["final_margin"] == 2 and m["overtime_periods"] == 0


def test_schlussphase_ist_letzte_verlaengerung():
    plays = [play(100, 100, 4, "0.0"), play(130, 100, 5, "4:59"), play(110, 112, 6, "2:00")]
    m = game_metrics(mini(plays))
    assert m["overtime_periods"] == 2
    assert m["clutch_max_margin"] == 30    # Eintritt in Periode 6 mit +30, dann -2
    assert m["clutch_lead_changes"] == 1


def test_triple_double_und_top_points():
    m = game_metrics(mini([play(0, 2)], players=[(41, 3, 2, 0, 0), (12, 10, 11, 0, 0)]))
    assert m["top_points"] == 41
    assert m["triple_double"] is True
    m = game_metrics(mini([play(0, 2)], players=[(30, 10, 9, 0, 0)]))
    assert m["triple_double"] is False
