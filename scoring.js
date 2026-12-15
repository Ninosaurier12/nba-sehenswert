// Bewertung eines Spiels aus seinen Rohmetriken.
// Hier liegt alles, was du anpassen willst: Standardgewichte, Kurven, Sterne.

export const DEFAULT_WEIGHTS = {
  schlussphase: 30,
  knappheit: 20,
  fuehrungswechsel: 15,
  comeback: 15,
  verlaengerung: 10,
  einzelleistung: 10,
  spektakel: 0,
};

// Bonus-Kategorien ziehen nie nach unten: Ihr Gewicht ist die Zahl der
// Zusatzpunkte, die sie höchstens bringen. Alle anderen bilden den Kern.
export const BONUS = ["verlaengerung", "einzelleistung", "spektakel"];

// Reihenfolge, Namen und spoilerfreie Erklärungen für die Einstellungen.
export const CATEGORIES = [
  ["schlussphase", "Schlussphase", "Wie eng es in den letzten fünf Minuten zuging."],
  ["knappheit", "Knappheit", "Wie nah die Teams am Ende beieinander lagen."],
  ["fuehrungswechsel", "Führungswechsel", "Wie oft die Führung wechselte oder es Gleichstand gab."],
  ["comeback", "Comeback", "Ob ein Team einen größeren Rückstand aufholen musste."],
  ["verlaengerung", "Verlängerung", "Bonus: bis zu so viele Zusatzpunkte, falls die reguläre Spielzeit nicht reichte."],
  ["einzelleistung", "Einzelleistung", "Bonus: bis zu so viele Zusatzpunkte für eine herausragende Einzelleistung."],
  ["spektakel", "Spektakel", "Bonus: bis zu so viele Zusatzpunkte, je mehr Punkte insgesamt fielen."],
];

const clamp = (x) => Math.max(0, Math.min(100, x));
// Linear von (x0, y0) nach (x1, y1), außerhalb festgehalten.
const lerp = (x, x0, y0, x1, y1) =>
  x <= x0 ? y0 : x >= x1 ? y1 : y0 + ((x - x0) / (x1 - x0)) * (y1 - y0);

// Jede Kategorie auf 0 bis 100.
export function normalize(m) {
  return {
    knappheit: lerp(m.final_margin, 3, 100, 20, 0),
    schlussphase: clamp(lerp(m.clutch_max_margin, 5, 80, 15, 0) + 10 * m.clutch_lead_changes),
    fuehrungswechsel: clamp(((m.lead_changes + m.ties) / 25) * 100),
    verlaengerung: m.overtime_periods >= 2 ? 100 : m.overtime_periods === 1 ? 70 : 0,
    comeback: clamp((m.comeback / 20) * 100),
    einzelleistung: clamp(
      (m.top_points <= 40 ? lerp(m.top_points, 30, 0, 40, 60) : lerp(m.top_points, 40, 60, 50, 100)) +
        (m.triple_double ? 20 : 0)
    ),
    spektakel: lerp(m.total_points, 200, 0, 250, 100),
  };
}

// Gewichteter Mittelwert der Kern-Kategorien plus Bonuspunkte, höchstens 100.
export function score(m, weights = DEFAULT_WEIGHTS) {
  const parts = normalize(m);
  let sum = 0;
  let total = 0;
  let bonus = 0;
  for (const [key, w] of Object.entries(weights)) {
    if (BONUS.includes(key)) {
      bonus += (w * parts[key]) / 100;
    } else {
      sum += w * parts[key];
      total += w;
    }
  }
  return Math.round(clamp((total ? sum / total : 0) + bonus));
}

export function stars(s) {
  return s >= 85 ? 5 : s >= 70 ? 4 : s >= 55 ? 3 : s >= 40 ? 2 : 1;
}

export const WORTH_IT = 55; // ab hier "Lohnt sich"
