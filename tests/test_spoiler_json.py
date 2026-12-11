"""Die Metriken eines Spiels dürfen nur aus den erlaubten Rohmetriken bestehen."""
import json
from pathlib import Path

import pytest

from metrics import game_metrics
from spoiler import METRIC_KEYS, find_spoilers

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("path", sorted(FIXTURES.glob("summary_*.json")), ids=lambda p: p.stem.split("_")[1])
def test_metriken_ohne_spoiler(path):
    m = game_metrics(json.loads(path.read_text()))
    assert set(m) == METRIC_KEYS
    assert all(isinstance(v, (int, bool)) for v in m.values())
    assert find_spoilers(m) == []


def test_pruefung_erkennt_spoiler():
    # Gegenprobe mit einer echten ESPN-Antwort: dort muss die Prüfung anschlagen.
    raw = json.loads((FIXTURES / "scoreboard_20261210.json").read_text())
    hits = find_spoilers(raw)
    assert any(h.endswith(".score") for h in hits)
    assert any(h.endswith(".winner") for h in hits)
