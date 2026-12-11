import { test } from "node:test";
import assert from "node:assert/strict";
import { normalize, score, stars, DEFAULT_WEIGHTS } from "../scoring.js";

const base = { final_margin: 30, clutch_max_margin: 30, clutch_lead_changes: 0, lead_changes: 0,
  ties: 0, overtime_periods: 0, comeback: 0, top_points: 20, triple_double: false, total_points: 180 };

test("Blowout ohne alles ergibt 0 und einen Stern", () => {
  assert.equal(score(base), 0);
  assert.equal(stars(0), 1);
});

test("Kurven laut Spezifikation", () => {
  const n = (o) => normalize({ ...base, ...o });
  assert.equal(n({ final_margin: 3 }).knappheit, 100);
  assert.equal(n({ final_margin: 20 }).knappheit, 0);
  assert.equal(n({ clutch_max_margin: 5 }).schlussphase, 80);
  assert.equal(n({ clutch_max_margin: 5, clutch_lead_changes: 3 }).schlussphase, 100);
  assert.equal(n({ lead_changes: 20, ties: 5 }).fuehrungswechsel, 100);
  assert.equal(n({ overtime_periods: 1 }).verlaengerung, 70);
  assert.equal(n({ overtime_periods: 2 }).verlaengerung, 100);
  assert.equal(n({ comeback: 20 }).comeback, 100);
  assert.equal(n({ top_points: 40 }).einzelleistung, 60);
  assert.equal(n({ top_points: 50 }).einzelleistung, 100);
  assert.equal(n({ top_points: 40, triple_double: true }).einzelleistung, 80);
  assert.equal(n({ total_points: 250 }).spektakel, 100);
});

test("Sterne-Grenzen", () => {
  assert.deepEqual([39, 40, 54, 55, 69, 70, 84, 85].map(stars), [1, 2, 2, 3, 3, 4, 4, 5]);
});

test("Gewichte wirken, alle null ergibt 0", () => {
  const thriller = { ...base, final_margin: 2, clutch_max_margin: 4, clutch_lead_changes: 2 };
  assert.ok(score(thriller) > 40);
  const zero = Object.fromEntries(Object.keys(DEFAULT_WEIGHTS).map((k) => [k, 0]));
  assert.equal(score(thriller, zero), 0);
});
