"""Rohmetriken eines beendeten Spiels aus einer ESPN-summary-Antwort.

Das Ergebnis enthält bewusst nur Zahlen ohne Teambezug: kein Sieger, kein Endstand.
"""

CLUTCH_SECONDS = 5 * 60
TRIPLE_DOUBLE_STATS = ("points", "rebounds", "assists", "steals", "blocks")


def _seconds_left(clock):
    """'10:11' oder '45.2' -> Sekunden bis Periodenende."""
    if ":" in clock:
        minutes, seconds = clock.split(":")
        return int(minutes) * 60 + float(seconds)
    return float(clock)


def _sign(x):
    return (x > 0) - (x < 0)


def game_metrics(summary):
    plays = summary["plays"]
    last_period = max(p["period"]["number"] for p in plays)
    clutch_period = max(4, last_period)

    lead_changes = ties = clutch_lead_changes = clutch_max_margin = 0
    leader = 0  # Vorzeichen des letzten führenden Teams (Heim +1, Gast -1)
    prev_diff = 0
    diffs = [0]
    for p in plays:
        diff = p["homeScore"] - p["awayScore"]
        in_clutch = (
            p["period"]["number"] == clutch_period
            and _seconds_left(p["clock"]["displayValue"]) <= CLUTCH_SECONDS
        )
        if in_clutch:
            # Abstand beim Eintritt in die Schlussphase zählt mit.
            clutch_max_margin = max(clutch_max_margin, abs(prev_diff), abs(diff))
        if diff != prev_diff:
            if diff == 0:
                ties += 1
            elif leader and _sign(diff) != leader:
                lead_changes += 1
                if in_clutch:
                    clutch_lead_changes += 1
            if diff != 0:
                leader = _sign(diff)
        prev_diff = diff
        diffs.append(diff)

    final = diffs[-1]
    winner = _sign(final)
    comeback = max(0, max(-winner * d for d in diffs))

    top_points = 0
    triple_double = False
    for team in summary["boxscore"]["players"]:
        block = team["statistics"][0]
        keys = block["keys"]
        for athlete in block["athletes"]:
            if not athlete["stats"]:
                continue
            stats = dict(zip(keys, athlete["stats"]))
            top_points = max(top_points, int(stats["points"]))
            if sum(int(stats[k]) >= 10 for k in TRIPLE_DOUBLE_STATS) >= 3:
                triple_double = True

    last = plays[-1]
    return {
        "final_margin": abs(final),
        "clutch_max_margin": clutch_max_margin,
        "clutch_lead_changes": clutch_lead_changes,
        "lead_changes": lead_changes,
        "ties": ties,
        "overtime_periods": last_period - 4,
        "comeback": comeback,
        "top_points": top_points,
        "triple_double": triple_double,
        "total_points": last["homeScore"] + last["awayScore"],
    }
