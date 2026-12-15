# NBA sehenswert

Jeden Morgen spoilerfrei sehen, welche NBA-Spiele der letzten Nacht sich als
Aufzeichnung lohnen. Die Seite zeigt nur eine Bewertung von 0 bis 100 und
Sterne, nie Ergebnis, Sieger oder Bilanzen.

Adresse nach dem Einrichten: https://ninosaurier12.github.io/nba-sehenswert/

Teams erscheinen als Kürzel auf ihrer Teamfarbe. Logos gibt es bewusst nicht,
weil Repository und Seite öffentlich sind und Logos urheberrechtlich geschützt
sein können.

## So funktioniert es

1. GitHub Actions startet jeden Morgen um 08:00 und 09:30 deutscher Zeit
   (`.github/workflows/taeglich.yml`). Der zweite Lauf holt Spiele nach, die
   um 08:00 noch nicht fertig waren.
2. `build_data.py` holt die Spiele der letzten Nacht (US-Spieldatum von gestern)
   von der ESPN-Schnittstelle und berechnet pro beendetem Spiel zehn Rohmetriken
   (Abstand, Führungswechsel, Schlussphase …). Ergebnis: `data/JJJJ-MM-TT.json`
   und `data/index.json` mit den letzten 14 Tagen.
3. Die Tests prüfen Metriken, JSON und die gerenderte Seite auf Spoiler. Schlägt
   ein Test fehl, wird nichts veröffentlicht.
4. Die Seite (HTML, CSS, JavaScript ohne Framework) wird auf GitHub Pages
   veröffentlicht. Die Bewertung rechnet dein Browser aus.

## Einrichten

1. Das Repository muss öffentlich sein (Pages ist nur dann kostenlos).
2. **GitHub Pages aktivieren:** Repository → *Settings* → *Pages* → bei
   *Build and deployment* unter *Source* „GitHub Actions“ wählen. Sonst nichts.
3. **Actions erlauben:** Repository → *Settings* → *Actions* → *General* →
   „Allow all actions and reusable workflows“ und unter *Workflow permissions*
   „Read and write permissions“.
4. Einmal manuell starten (siehe unten). Danach läuft es jeden Morgen allein.

Lokal entwickeln:

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
python build_data.py              # letzte Nacht holen
python -m http.server             # Seite unter http://localhost:8000
pytest -q                         # alle Tests inkl. Spoiler-Prüfung
node --test tests/scoring.test.mjs
```

## Workflow manuell starten

Repository → *Actions* → links „Täglich“ → rechts *Run workflow*. Das Feld
„US-Spieldatum“ leer lassen für die letzte Nacht, oder ein Datum wie
`2026-12-10` eintragen, um eine bestimmte Nacht nachzuholen. Ein manueller
Start läuft immer, unabhängig von der Uhrzeit.

## Zuverlässiger Start über cron-job.org

GitHubs eigener Zeitplan startet Läufe teils viele Stunden zu spät. Deshalb
startet ein externer Cron-Dienst den Workflow zur festen Uhrzeit. GitHubs
Zeitplan bleibt als Reserve aktiv; doppelte Läufe schaden nicht.

**1. GitHub-Token anlegen** (nur für diesen einen Zweck)

1. GitHub → Profilbild → *Settings* → *Developer settings* →
   *Personal access tokens* → *Fine-grained tokens* → *Generate new token*.
2. Name: `cron-job nba-sehenswert`. Ablauf: z. B. 1 Jahr, und dir eine
   Erinnerung zum Erneuern setzen.
3. *Repository access*: „Only select repositories“ → `nba-sehenswert`.
4. *Permissions* → *Repository permissions* → **Actions: Read and write**.
   Sonst nichts.
5. *Generate token* und den Token kopieren. Er wird nur einmal angezeigt.

Der Token kann nur Workflows in diesem Repository starten und stoppen, keinen
Code ändern. Gib ihn niemandem und schreib ihn nirgends ins Repository.

**2. Zwei Cronjobs bei cron-job.org anlegen**

Konto anlegen, dann *Create cronjob*, zweimal mit diesen Werten:

| Feld | Wert |
|---|---|
| URL | `https://api.github.com/repos/Ninosaurier12/nba-sehenswert/actions/workflows/taeglich.yml/dispatches` |
| Ausführung | täglich um **08:00** (zweiter Job: **09:30**) |
| Zeitzone | `Europe/Berlin` (dann stimmt Sommer- und Winterzeit von selbst) |
| *Advanced* → Request method | `POST` |
| Header `Accept` | `application/vnd.github+json` |
| Header `Authorization` | `Bearer ` + dein Token |
| Header `X-GitHub-Api-Version` | `2022-11-28` |
| Request body | `{"ref":"main"}` |

**3. Testen:** Beim Job *Test run* klicken. Die Antwort muss **204** sein, und
unter *Actions* erscheint ein neuer Lauf „Täglich“. 401 heißt: Token falsch
oder abgelaufen. 403 oder 404 heißt: Token hat keine Actions-Rechte oder
nicht dieses Repository.

## Gewichte ändern

Für dich allein: Zahnrad oben rechts. Die Regler (0 bis 50) wirken sofort und
werden in deinem Browser gespeichert. „Standard wiederherstellen“ setzt sie
zurück.

Die Standardwerte und die Kurven stehen in `scoring.js`:

- `DEFAULT_WEIGHTS`: die Startgewichte (Schlussphase 30, Knappheit 20,
  Führungswechsel 15, Comeback 15, Verlängerung 10, Einzelleistung 10,
  Spektakel 0).
- `BONUS`: Verlängerung, Einzelleistung und Spektakel sind Bonus-Kategorien.
  Der Score ist der gewichtete Mittelwert der vier Kern-Kategorien, dazu
  kommen Bonuspunkte, höchstens 100 insgesamt. Bei einer Bonus-Kategorie ist
  das Gewicht die Zahl der Zusatzpunkte, die sie höchstens bringt (z. B.
  Verlängerung 10: eine Verlängerung bringt +7, zwei bringen +10). Fehlt sie,
  zieht das den Score nicht nach unten.
- `normalize()`: wie jede Rohmetrik auf 0 bis 100 umgerechnet wird. Beispiel:
  `lerp(m.final_margin, 3, 100, 20, 0)` heißt „Abstand 3 oder weniger ergibt
  100, linear fallend bis 0 bei 20“.
- `stars()`: die Sterne-Grenzen, `WORTH_IT`: ab welchem Score ein Spiel unter
  „Lohnt sich“ steht.

Nach einer Änderung `node --test tests/scoring.test.mjs` laufen lassen. Ein
Test schlägt bewusst fehl, wenn du die Kurven der Spezifikation änderst. Dann
passt du den Test mit an.

## Sender pflegen (`data/broadcasts_de.json`)

Die Datenquelle kennt keine deutschen Sender, deshalb pflegst du sie selbst.
Die Datei ist ein einfaches JSON-Objekt. Jeder Eintrag ordnet ein Spiel einem
Sender zu, erlaubt sind nur `"prime"` und `"sky"`:

```json
{
  "401937110": "prime",
  "2026-12-10 CHA@NY": "sky"
}
```

Ein Spiel kannst du auf zwei Arten angeben:

- **Spiel-ID**, z. B. `"401937110"`. Sie steht als `id` in der Tagesdatei
  `data/JJJJ-MM-TT.json`.
- **US-Spieldatum, Gast@Heim** mit den Kürzeln aus der Tagesdatei (`abbr`),
  z. B. `"2026-12-10 CHA@NY"`. Das geht auch im Voraus, bevor es eine ID gibt.

Bearbeiten: auf GitHub die Datei öffnen → Stiftsymbol → ändern → *Commit
changes*. Achte auf die Kommas zwischen den Einträgen und hinter dem letzten
Eintrag keins. Die Änderung erscheint mit dem nächsten Lauf (oder sofort nach
einem manuellen Start). Prime-Spiele bekommen ein blaues Abzeichen „lief bei
Prime Video“, Sky-Spiele den dezenten Text „lief bei Sky“. Auf die Bewertung
hat das keinen Einfluss.

## Dateien

| Datei | Zweck |
|---|---|
| `espn_source.py` | einziger Zugriff auf die Datenquelle |
| `metrics.py` | Rohmetriken eines Spiels |
| `spoiler.py` | erlaubte Felder und Spoiler-Prüfung |
| `build_data.py` | Tagesdatei und Index schreiben |
| `scoring.js` | Bewertung, Gewichte, Sterne |
| `index.html`, `style.css`, `app.js` | die Seite |
| `assets/` | Schriften (lokal, nichts wird von fremden Seiten geladen) |
| `docs/datenquelle.md` | warum ESPN und welche Felder genutzt werden |
| `tests/` | pytest, Node-Test, Fixtures und erfundene Demo-Daten |

Die Fixtures in `tests/fixtures` enthalten echte Ergebnisse. Nicht öffnen, wenn
du die Spiele noch schauen willst.
