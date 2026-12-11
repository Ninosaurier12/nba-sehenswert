"""Alle Zugriffe auf die inoffizielle ESPN-Schnittstelle. Siehe docs/datenquelle.md."""
import json
import logging
import time
import urllib.request

BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
log = logging.getLogger(__name__)


def _get(url, retries=3, timeout=20):
    """JSON holen. Gibt None zurück, wenn alle Versuche scheitern."""
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except Exception as exc:
            log.warning("Versuch %d/%d fehlgeschlagen: %s (%s)", attempt, retries, url, exc)
            if attempt < retries:
                time.sleep(2 * attempt)
    log.error("Aufgegeben: %s", url)
    return None


def scoreboard(day):
    """Alle Spiele eines US-Spieltags (datetime.date)."""
    return _get(f"{BASE}/scoreboard?dates={day:%Y%m%d}")


def summary(event_id):
    """Play-by-Play und Boxscore eines Spiels."""
    return _get(f"{BASE}/summary?event={event_id}")
