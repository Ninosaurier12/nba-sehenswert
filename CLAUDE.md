# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

# Projektregeln: NBA-sehenswert

Ziel: Jeden Morgen spoilerfrei auf dem Handy sehen, welche NBA-Spiele der
letzten Nacht sich als Aufzeichnung lohnen. Nutzer wohnt in Europe/Berlin.
Bewertung neutral, keine Lieblingsteams.

## 5. Oberste Regel: keine Spoiler

Nirgends in der Übersicht und nirgends in den öffentlichen JSON-Dateien:
- Endstand, Sieger, Punktestände (auch keine Teilstände pro Team)
- Saisonbilanzen (W-L)
- Spiellänge, Hinweise auf Verlängerung
- Spielernamen mit Statistiken

Regeln dazu:
- JSON unter data/ enthält NIE Endstand oder Sieger, nur die Rohmetriken
  (final_margin, clutch_max_margin, clutch_lead_changes, lead_changes, ties,
  overtime_periods, comeback, top_points, triple_double, total_points).
  Keine teambezogenen Felder, aus denen sich der Sieger ableiten lässt.
- Teilwerte des Scores nur in der Detailansicht nach Tap, mit Hinweis
  "Kann leichte Spoiler enthalten". Auch dort keine Spielernamen, kein Sieger.
- Jede Änderung an Datenpipeline, JSON-Format oder Oberfläche muss den
  automatischen Spoiler-Test (Seite + JSON auf verbotene Felder) grün lassen.
  Der Test wird nie abgeschwächt, übersprungen oder gelockert, um grün zu werden.
- Oberfläche zusätzlich per Playwright-Screenshot in 390px Breite prüfen.
- Im Zweifel ist es ein Spoiler. Dann weglassen und nachfragen.

## 6. Projektregeln

- Arbeitsweise: erst Plan in Phasen, Freigabe abwarten, dann Code.
  Phase 1 ist immer: Datenquellen prüfen und echte Beispieldaten zeigen.
- Kleine Schritte. Nach jeder Phase: kurze Zusammenfassung, was fertig ist
  und wie man es testet.
- Vor jeder Abweichung von der Spezifikation oder jeder Ergänzung, die dort
  nicht steht: nachfragen.
- Architektur bewusst einfach: Python-Skript holt Daten und berechnet
  Rohmetriken; statische Seite (HTML/CSS/Vanilla-JS). Kein Framework, keine
  Datenbank, kein Login.
- Datenquelle ist die inoffizielle ESPN-Schnittstelle (site.api.espn.com),
  nicht cdn.nba.com: dessen JSON-Endpunkte antworten seit 2026-12 überall mit
  403 (entschieden mit Nino am 2026-12-11). Alle Zugriffe nur in
  espn_source.py (Timeouts, Retries, realistischer User-Agent, Fehler loggen
  statt abstürzen). Siehe docs/datenquelle.md.
- Beispielantworten der Quelle liegen in tests/fixtures; pytest prüft die
  Metriken daran (mindestens: knappes Spiel, Blowout, Verlängerung, großes
  Comeback).
- "Letzte Nacht" = Spiele mit US-Spieldatum von gestern. Nur Status "Final"
  wird bewertet, alle anderen erscheinen als "noch nicht bewertbar".
- Score wird im Browser berechnet. Normalisierung und Standardgewichte liegen
  zentral in scoring.js.
- Keine Teamlogos (Urheberrecht: Repo und Pages sind öffentlich, entschieden
  mit Nino am 2026-12-11). Teams erscheinen als Kürzel auf ihrer Teamfarbe.
  Nichts zur Laufzeit von fremden Seiten laden. Teamfarben dezent, Lesbarkeit
  geht vor (zu dunkle Farbe -> Zweitfarbe, siehe build_data.py).
- Streaming-Hinweis (Prime Video / Sky) beeinflusst die Bewertung nie.
- Bewusst NICHT bauen: Login, Benachrichtigungen, Vorschau auf kommende
  Spiele, Lieblingsteams, Live-Daten, Statistikseiten, League Pass.
- Oberfläche mit dem frontend-design-Skill gestalten; Design ist Teil des
  Auftrags. Mobile-first, Dark Mode Standard.
- Dokumentation für den Nutzer (README) auf Deutsch.
