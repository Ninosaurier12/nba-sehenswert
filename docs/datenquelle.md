# Datenquelle (Ergebnis Phase 1, Stand 2026-12-11)

## cdn.nba.com fällt aus
Alle JSON-Endpunkte unter `cdn.nba.com/static/json/` (scheduleLeagueV2,
playbyplay, boxscore, scoreboard) antworten mit 403 "Access Denied" (Akamai):
aus der Claude-Cloud, vom GitHub-Runner und aus einem normalen Browser in
Deutschland. Nur die Logos (`cdn.nba.com/logos/nba/{teamId}/primary/L/logo.svg`)
laden noch, getestet nur im Browser.

## ESPN-Schnittstelle (inoffiziell, kein Key)
Vom GitHub-Runner erreichbar (Probe-Lauf 2026-12-11: 37 von 37 Abrufen mit 200).

| Zweck | URL |
|---|---|
| Spiele eines US-Spieltags | `https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=YYYYMMDD` |
| Play-by-Play + Boxscore eines Spiels | `https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={id}` |

`dates` ist das US-Spieldatum. "Letzte Nacht" = gestern in diesem Format.

### Felder, die wir brauchen

Scoreboard, `events[]`:
- `id`: Spiel-ID für summary
- `competitions[0].status.type.name`: `STATUS_FINAL` = bewertbar, sonst "noch nicht bewertbar"
- `competitions[0].competitors[]`: `homeAway`, `team.abbreviation`, `team.displayName`,
  `team.color`, `team.alternateColor` (Hex ohne #). Teamfarben kommen also direkt mit.
- **Spoiler-Felder, die nie ins JSON dürfen:** `competitors[].score`, `.winner`,
  `.linescores`, `.records`, `.leaders`, `.statistics`, `status.period`, `status.type.detail`.

Summary:
- `plays[]`: `homeScore`, `awayScore`, `period.number`, `clock.displayValue`
  ("10:11" oder "45.2" unter einer Minute), `scoringPlay`. Daraus: final_margin,
  lead_changes, ties, clutch_*, overtime_periods (letzte Periode − 4), comeback,
  total_points.
- `boxscore.players[].statistics[0]`: `keys` (u. a. `points`, `rebounds`,
  `assists`, `steals`, `blocks`) und `athletes[].stats` in gleicher Reihenfolge.
  Daraus: top_points, triple_double. Namen werden nie übernommen.

### Sender
ESPN liefert nur US-Sender (`competitions[0].broadcasts`, `geoBroadcasts`).
"Prime Video" dort ist Prime Video USA, nicht Deutschland. Deutsche Sender
fehlen. Deshalb kommt `data/broadcasts_de.json` zum Selbstpflegen.

## Fixtures (`tests/fixtures/`)
Echte Antworten, bei summary ohne die Blöcke `news`, `article`, `videos`,
`standings` (für die Metriken irrelevant, nur Größe):
- `scoreboard_20261210.json`: ein ganzer Spieltag
- `summary_knapp_*.json`, `summary_blowout_*.json`,
  `summary_verlaengerung_*.json`, `summary_comeback_*.json`
