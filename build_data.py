"""Erzeugt data/YYYY-MM-DD.json für eine NBA-Nacht und data/index.json.

Aufruf: python build_data.py [--date YYYY-MM-DD]   (US-Spieldatum, Standard: gestern)
"""
import argparse
import datetime
import json
import logging
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import espn_source
from metrics import game_metrics
from spoiler import find_spoilers

DATA = Path(__file__).parent / "data"
INDEX_DAYS = 14
BACKGROUND = "131b2e"  # Seitenhintergrund aus style.css
MIN_CONTRAST = 1.6
log = logging.getLogger("build_data")


def _luminance(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _accent(team):
    """Hauptfarbe, außer sie verschwindet auf dem dunklen Hintergrund: dann die Zweitfarbe."""
    main = team.get("color", "888888")
    alt = team.get("alternateColor")
    if _contrast(main, BACKGROUND) < MIN_CONTRAST and alt and _contrast(alt, BACKGROUND) > _contrast(main, BACKGROUND):
        return "#" + alt
    return "#" + main


def _team(competitor):
    team = competitor["team"]
    return {
        "abbr": team["abbreviation"],
        "name": team["displayName"],
        "color": _accent(team),
    }


def build_day(day, scoreboard, fetch_summary):
    """Baut die spoilerfreie Tagesstruktur. fetch_summary(event_id) -> dict | None."""
    games = []
    for event in scoreboard.get("events", []):
        comp = event["competitions"][0]
        sides = {c["homeAway"]: c for c in comp["competitors"]}
        game = {"id": event["id"], "away": _team(sides["away"]), "home": _team(sides["home"]),
                "status": "pending"}
        if comp["status"]["type"]["name"].startswith("STATUS_FINAL"):
            summary = fetch_summary(event["id"])
            if summary is None:
                log.error("Keine Spieldaten für %s, bleibt 'noch nicht bewertbar'", event["id"])
            else:
                game["status"] = "final"
                game["metrics"] = game_metrics(summary)
        games.append(game)
    # Nach ID sortieren, damit die Reihenfolge nichts verrät.
    games.sort(key=lambda g: g["id"])
    return {"date": day.isoformat(), "games": games}


def write_json(path, obj):
    spoilers = find_spoilers(obj)
    if spoilers:
        raise ValueError(f"Spoiler in {path.name}: {spoilers}")
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def write_index():
    days = sorted((p.stem for p in DATA.glob("????-??-??.json")), reverse=True)
    write_json(DATA / "index.json", {"days": days[:INDEX_DAYS]})


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=datetime.date.fromisoformat)
    args = parser.parse_args()
    day = args.date or datetime.datetime.now(ZoneInfo("Europe/Berlin")).date() - datetime.timedelta(days=1)

    scoreboard = espn_source.scoreboard(day)
    if scoreboard is None:
        log.error("Spielplan für %s nicht abrufbar, nichts geschrieben", day)
        return 1
    result = build_day(day, scoreboard, espn_source.summary)
    DATA.mkdir(exist_ok=True)
    write_json(DATA / f"{day}.json", result)
    write_index()
    done = sum(g["status"] == "final" for g in result["games"])
    log.info("%s: %d Spiele, %d bewertet", day, len(result["games"]), done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
