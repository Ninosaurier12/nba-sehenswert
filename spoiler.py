"""Spoiler-Prüfung für alles, was öffentlich wird (JSON unter data/)."""

# Genau diese Rohmetriken dürfen pro Spiel veröffentlicht werden.
METRIC_KEYS = {
    "final_margin", "clutch_max_margin", "clutch_lead_changes", "lead_changes",
    "ties", "overtime_periods", "comeback", "top_points", "triple_double",
    "total_points",
}

# Schlüssel aus der ESPN-Antwort, die Endstand, Sieger, Bilanzen, Spiellänge
# oder Spieler verraten. Taucht einer davon irgendwo auf, ist es ein Spoiler.
FORBIDDEN_KEYS = {
    "score", "homeScore", "awayScore", "winner", "linescores", "records",
    "record", "leaders", "athlete", "athletes", "statistics", "plays",
    "boxscore", "period", "clock", "displayClock", "detail", "shortDetail",
    "description", "summary", "headline", "text",
}


def find_spoilers(obj, path="$"):
    """Liefert die Pfade aller verbotenen Schlüssel in einer JSON-Struktur."""
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in FORBIDDEN_KEYS:
                found.append(f"{path}.{key}")
            found += find_spoilers(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            found += find_spoilers(value, f"{path}[{i}]")
    return found
