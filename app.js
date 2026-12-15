import { BONUS, CATEGORIES, DEFAULT_WEIGHTS, normalize, score, stars, WORTH_IT } from "./scoring.js";

const STORAGE_KEY = "nba-sehenswert-gewichte";
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

let days = [];
let day = null;
let broadcasts = {};
let weights = loadWeights();

function loadWeights() {
  try {
    return { ...DEFAULT_WEIGHTS, ...JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}") };
  } catch {
    return { ...DEFAULT_WEIGHTS };
  }
}

async function getJson(url) {
  const res = await fetch(url, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  return res.json();
}

// --- Datum ------------------------------------------------------------------

function parseDay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d, 12);
}

function renderHead(iso) {
  const night = parseDay(iso);
  const morning = new Date(night);
  morning.setDate(night.getDate() + 1);
  const weekday = morning.toLocaleDateString("de-DE", { weekday: "long" });
  const from = night.getMonth() === morning.getMonth()
    ? `${night.getDate()}.`
    : night.toLocaleDateString("de-DE", { day: "numeric", month: "long" });
  const to = morning.toLocaleDateString("de-DE", { day: "numeric", month: "long", year: "numeric" });
  $("#nacht").textContent = `Nacht auf ${weekday}`;
  $("#datum").textContent = `${from} auf ${to}`;
  const i = days.indexOf(iso);
  $("#aelter").disabled = i < 0 || i >= days.length - 1;
  $("#neuer").disabled = i <= 0;
}

// --- Bausteine --------------------------------------------------------------

// Teamkürzel auf der Teamfarbe, Schrift schwarz oder weiß, je nachdem was besser lesbar ist.
function ink(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.18 ? "#10131a" : "#ffffff";
}
const logo = (t) => `<span class="kuerzel" aria-hidden="true" style="background:${esc(t.color)};color:${ink(t.color)}">${esc(t.abbr)}</span>`;
const colors = (g) => `--gast:${esc(g.away.color)};--heim:${esc(g.home.color)}`;

function starsHtml(s) {
  const n = stars(s);
  return `<span class="sterne" role="img" aria-label="${n} von 5 Sternen">${"★".repeat(n)}<span class="aus">${"★".repeat(5 - n)}</span></span>`;
}

function senderHtml(g) {
  const key = broadcasts[g.id] || broadcasts[`${day.date} ${g.away.abbr}@${g.home.abbr}`];
  if (key === "prime") return `<span class="sender prime">lief bei Prime Video</span>`;
  if (key === "sky") return `<span class="sender sky">lief bei Sky</span>`;
  return "";
}

function teamsHtml(g) {
  return `<span class="team">${logo(g.away)}<span>${esc(g.away.name)}</span></span>
    <span class="team">${logo(g.home)}<span><span class="bei">@</span> ${esc(g.home.name)}</span></span>`;
}

function topHtml(g) {
  return `<section class="top" data-id="${esc(g.id)}" style="${colors(g)}" tabindex="0" role="button" aria-label="Details zu ${esc(g.away.name)} @ ${esc(g.home.name)}">
    <h2>Heute schauen</h2>
    <div class="koerper">
      <div>${teamsHtml(g)}</div>
      <div class="wertung"><span class="zahl">${g.score}</span>${starsHtml(g.score)}</div>
    </div>
    ${senderHtml(g)}
  </section>`;
}

function rowHtml(g) {
  return `<li class="zeile" data-id="${esc(g.id)}" style="${colors(g)}" tabindex="0" role="button">
    ${teamsHtml(g)}
    <span class="wertung"><span class="zahl">${g.score}</span>${starsHtml(g.score)}</span>
    ${senderHtml(g)}
    <span class="balken"><span style="width:${g.score}%"></span></span>
  </li>`;
}

function pendingHtml(g) {
  return `<li class="zeile" style="${colors(g)}">${teamsHtml(g)}</li>`;
}

// --- Übersicht --------------------------------------------------------------

function render() {
  const main = $("#inhalt");
  if (!day) return;
  if (!day.games.length) {
    main.innerHTML = `<p class="leer">In dieser Nacht gab es keine Spiele.</p>`;
    return;
  }
  const rated = day.games
    .filter((g) => g.status === "final")
    .map((g) => ({ ...g, score: score(g.metrics, weights) }))
    .sort((a, b) => b.score - a.score);
  const pending = day.games.filter((g) => g.status !== "final");
  const [top, ...rest] = rated;
  const worth = rest.filter((g) => g.score >= WORTH_IT);
  const skip = rest.filter((g) => g.score < WORTH_IT);

  let html = top ? topHtml(top) : "";
  if (worth.length) html += `<h2 class="abschnitt">Lohnt sich</h2><ul class="liste">${worth.map(rowHtml).join("")}</ul>`;
  if (skip.length) {
    const open = $("details.auslassen")?.open ? " open" : "";
    html += `<details class="auslassen"${open}><summary>Kannst du auslassen (${skip.length})</summary><ul class="liste">${skip.map(rowHtml).join("")}</ul></details>`;
  }
  if (pending.length) html += `<section class="offen"><h2 class="abschnitt">Noch nicht bewertbar</h2><ul class="liste">${pending.map(pendingHtml).join("")}</ul></section>`;
  main.innerHTML = html;
}

async function showDay(iso) {
  renderHead(iso);
  try {
    day = await getJson(`data/${iso}.json`);
  } catch {
    day = null;
    $("#inhalt").innerHTML = `<p class="leer">Für diese Nacht liegen noch keine Daten vor.</p>`;
    return;
  }
  render();
}

// --- Detail -----------------------------------------------------------------

function openDetail(id) {
  const g = day.games.find((x) => x.id === id);
  if (!g || g.status !== "final") return;
  const parts = normalize(g.metrics);
  $("#detail-titel").textContent = `${g.away.name} @ ${g.home.name}`;
  $("#boxscore").href = `https://www.espn.com/nba/boxscore/_/gameId/${encodeURIComponent(g.id)}`;
  $("#teilwerte").hidden = true;
  $("#zeige-teilwerte").hidden = false;
  $("#teilwerte").innerHTML = CATEGORIES.map(([key, label]) => {
    const v = Math.round(parts[key]);
    return `<li><span>${label}</span><span class="wert">${v}</span>
      <span class="balken"><span style="width:${v}%"></span></span>
      <span class="gewicht">${BONUS.includes(key) ? `Bonus bis +${weights[key]}` : `Gewicht ${weights[key]}`}</span></li>`;
  }).join("");
  $("#detail").showModal();
}

$("#zeige-teilwerte").addEventListener("click", () => {
  $("#teilwerte").hidden = false;
  $("#zeige-teilwerte").hidden = true;
});

$("#inhalt").addEventListener("click", (e) => {
  if (e.target.closest("summary")) return;
  const el = e.target.closest("[data-id]");
  if (el) openDetail(el.dataset.id);
});
$("#inhalt").addEventListener("keydown", (e) => {
  const el = e.target.closest("[data-id]");
  if (el && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    openDetail(el.dataset.id);
  }
});

// --- Einstellungen ----------------------------------------------------------

function renderSliders() {
  $("#regler").innerHTML = CATEGORIES.map(([key, label, text]) => `
    <div class="regler">
      <label for="w-${key}"><span>${label}</span><output id="o-${key}">${weights[key]}</output></label>
      <p>${text}</p>
      <input id="w-${key}" type="range" min="0" max="50" step="1" value="${weights[key]}" data-key="${key}">
    </div>`).join("");
}

$("#regler").addEventListener("input", (e) => {
  const key = e.target.dataset.key;
  weights[key] = Number(e.target.value);
  $(`#o-${key}`).textContent = weights[key];
  localStorage.setItem(STORAGE_KEY, JSON.stringify(weights));
  render();
});

$("#standard").addEventListener("click", () => {
  weights = { ...DEFAULT_WEIGHTS };
  localStorage.removeItem(STORAGE_KEY);
  renderSliders();
  render();
});

$("#oeffne-einstellungen").addEventListener("click", () => {
  renderSliders();
  $("#einstellungen").showModal();
});

// --- Navigation -------------------------------------------------------------

function step(delta) {
  const i = days.indexOf(day?.date ?? location.hash.slice(1)) + delta;
  if (i >= 0 && i < days.length) location.hash = days[i];
}
$("#aelter").addEventListener("click", () => step(1));
$("#neuer").addEventListener("click", () => step(-1));
window.addEventListener("hashchange", () => showDay(location.hash.slice(1) || days[0]));

async function start() {
  try {
    days = (await getJson("data/index.json")).days;
  } catch {
    $("#inhalt").innerHTML = `<p class="leer">Noch keine Daten vorhanden. Der erste Lauf füllt die Seite.</p>`;
    return;
  }
  broadcasts = await getJson("data/broadcasts_de.json").catch(() => ({}));
  const wanted = location.hash.slice(1);
  showDay(days.includes(wanted) ? wanted : days[0]);
}
start();
