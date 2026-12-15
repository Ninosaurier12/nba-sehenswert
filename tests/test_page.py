"""Spoiler-Prüfung der gerenderten Seite in Handygröße, plus Screenshots.

Echte Daten (tests/fixtures/site_data) prüfen die Spoiler-Regeln,
erfundene Daten (tests/demo/data) liefern zeigbare Screenshots.
"""
import functools
import http.server
import re
import shutil
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
DATASETS = {"echt": ROOT / "tests/fixtures/site_data", "demo": ROOT / "tests/demo/data"}
if (ROOT / "data/index.json").exists():
    DATASETS["aktuell"] = ROOT / "data"  # die Daten, die gleich veröffentlicht werden
FORBIDDEN_WORDS = re.compile(
    r"verlängerung|overtime|\bOT\b|sieg|gewinn|verlor|endstand|punkte|bilanz|final", re.I
)
SCORE_LIKE = re.compile(r"\d+\s*[-:–]\s*\d+")


@pytest.fixture(scope="module", params=list(DATASETS))
def site(request, tmp_path_factory):
    root = tmp_path_factory.mktemp(request.param)
    for name in ("index.html", "style.css", "app.js", "scoring.js"):
        shutil.copy(ROOT / name, root)
    shutil.copytree(ROOT / "assets", root / "assets")
    shutil.copytree(DATASETS[request.param], root / "data")
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_selector("#inhalt > *")
        yield request.param, page
        browser.close()
    server.shutdown()


def overview_text(page):
    return page.inner_text("header") + "\n" + page.inner_text("#inhalt")


def test_uebersicht_ohne_spoiler(site):
    name, page = site
    assert page.query_selector_all("#inhalt a") == []  # kein Ergebnis-Link in der Übersicht
    folded = page.query_selector("details.auslassen summary")
    if folded:
        folded.click()  # auch eingeklappte Spiele prüfen
    text = overview_text(page)
    assert not FORBIDDEN_WORDS.search(text), FORBIDDEN_WORDS.search(text)
    assert not SCORE_LIKE.search(text), SCORE_LIKE.search(text)
    # Erlaubte Zahlen: Score 0-100, Anzahl, Tag/Jahr im Kopf.
    for n in re.findall(r"\d+", page.inner_text("#inhalt")):
        assert int(n) <= 100
    SHOTS.mkdir(exist_ok=True)
    page.screenshot(path=SHOTS / f"{name}-uebersicht.png", full_page=True)
    if folded:
        folded.click()


def test_detail_erst_nach_tap_mit_hinweis(site):
    name, page = site
    if not page.query_selector("#inhalt .top"):
        pytest.skip("keine bewerteten Spiele in diesen Daten")
    assert not page.is_visible("#detail")
    page.click("#inhalt .top")
    page.wait_for_timeout(400)
    assert page.is_visible("#detail")
    assert "Kann leichte Spoiler enthalten" in page.inner_text("#detail")
    assert not page.is_visible("#teilwerte")
    box = page.query_selector("#boxscore")
    game_id = page.get_attribute("#inhalt .top", "data-id")
    assert box.get_attribute("href") == f"https://www.espn.com/nba/boxscore/_/gameId/{game_id}"
    assert "zeigt das Ergebnis" in box.inner_text()
    page.screenshot(path=SHOTS / f"{name}-detail-hinweis.png")
    page.click("#zeige-teilwerte")
    assert page.is_visible("#teilwerte")
    assert not page.is_visible("#zeige-teilwerte")
    detail = page.inner_text("#detail")
    assert not SCORE_LIKE.search(detail)
    assert not re.search(r"sieg|gewinn|verlor|endstand", detail, re.I)
    page.screenshot(path=SHOTS / f"{name}-detail-teilwerte.png")
    page.click("#detail button[value=schliessen]")


def test_einstellungen_wirken_sofort(site):
    name, page = site
    if not page.query_selector("#inhalt .top"):
        pytest.skip("keine bewerteten Spiele in diesen Daten")
    before = page.inner_text("#inhalt .top .zahl")
    page.click("#oeffne-einstellungen")
    page.wait_for_timeout(400)  # Einblendung abwarten
    page.screenshot(path=SHOTS / f"{name}-einstellungen.png")
    for slider in page.query_selector_all("#regler input"):
        slider.fill("0")
    page.query_selector("#w-spektakel").fill("50")
    after = page.inner_text("#inhalt .top .zahl")
    assert after != before or before == "0"
    page.click("#standard")
    assert page.inner_text("#inhalt .top .zahl") == before
    page.click("#einstellungen button[value=schliessen]")
