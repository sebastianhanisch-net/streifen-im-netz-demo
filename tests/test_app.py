"""End-to-end mit Streamlits AppTest: Start, jedes Preset und jeder Knopf, jeder Regler an den Rändern, Netzwechsel, Permalink, PDF."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import sin_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in query.items():
        at.query_params[name] = str(wert)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrik(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_start_zeigt_die_werte_des_beispielnetzes():
    at = _app()
    assert at.title[0].value == "🗺️ Streifen im Netz"
    assert _metrik(at, "Wert für den Betreiber je Tag") == "−6,34 Euro"
    assert _metrik(at, "Gegner holt höchstens") == "4,21 Euro"
    assert _metrik(at, "Wege in der Rechnung").isdigit()
    assert any("von 357.213 Wegfolgen" in c.value for c in at.caption)
    assert any("Fertig" in s.value for s in at.success)
    assert [t.label for t in at.tabs] == ["🔬 Schritt für Schritt", "🔬 Gierige Suche"]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    erwartet = C.PRESETS[name]
    assert at.sidebar.slider(key="laenge_slider").value == erwartet["laenge"]
    assert at.sidebar.radio(key="teams_radio").value == erwartet["teams"]


def test_jeder_regler_an_den_raendern():
    for wert in (C.LAENGE_MIN, C.LAENGE_MAX):
        at = _app()
        at.sidebar.slider(key="laenge_slider").set_value(wert).run()
        assert not at.exception
    for teams in C.TEAMS:
        at = _app()
        at.sidebar.radio(key="teams_radio").set_value(teams).run()
        assert not at.exception


def test_reglermaximum_mit_allen_netzen_am_letzten():
    at = _app(laenge=10, teams=2, netz=C.NETZE[-1])
    assert not at.exception


def test_abgeschrecktes_netz_wird_ohne_angriff_gezeigt():
    """Bei Länge 10 und zwei Teams ist genau eines der 20 Netze abgeschreckt (test_claims); die App zeigt dann Wert 0 und keinen Angriff."""
    import sin_evaluation as ev

    daten = ev.lade_tabellen()["laeufe"]["10_2"]
    saat = next(int(s) for s, e in daten.items() if e["exakt"] == 0.0)
    at = _app(teams=2, netz=saat)
    assert _metrik(at, "Wert für den Betreiber je Tag") == "0,00 Euro"
    assert _metrik(at, "Gegner holt höchstens") == "0,00 Euro"
    assert any("abgeschreckt" in i.value for i in at.info)
    assert any("Kein Angriff" in c.value for c in at.caption)


def test_anderes_netz_geht_der_reihe_nach_und_beginnt_wieder_vorn():
    at = _app()
    at.sidebar.button(key="netz_knopf").click().run()
    assert at.session_state["netz_wahl"] == C.NETZE[1]
    assert any("Netz 2 von 20" in m.value for m in at.sidebar.markdown)
    at = _app(netz=C.NETZE[-1])
    at.sidebar.button(key="netz_knopf").click().run()
    assert at.session_state["netz_wahl"] == C.NETZE[0]


def test_permalink_begrenzt_und_ignoriert_unbekanntes():
    at = _app(laenge=99, teams=0, netz=5)          # Netz 5 gehört nicht zu den festen Netzen
    assert at.sidebar.slider(key="laenge_slider").value == 10
    assert at.sidebar.radio(key="teams_radio").value == 1
    assert at.session_state["netz_wahl"] == C.DEFAULT_NETZ
    at = _app(laenge="abc", teams=2, netz=7)
    assert at.sidebar.slider(key="laenge_slider").value == 10
    assert at.sidebar.radio(key="teams_radio").value == 2
    assert at.session_state["netz_wahl"] == 7


def test_permalink_wird_geschrieben():
    at = _app()
    at.sidebar.slider(key="laenge_slider").set_value(8).run()
    for name, wert in (("laenge", "8"), ("teams", "1"), ("netz", "1")):
        assert at.query_params[name] in (wert, [wert]), name


def test_pdf_button_offers_a_download():
    at = _app(teams=2)
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert at.session_state["pdf"][0][:4] == b"%PDF" and at.session_state["pdf"][1] == (1, 10, 2)


def test_gierige_suche_zeigt_die_vorgerechneten_werte():
    import sin_evaluation as ev

    at = _app()
    e = ev.vergleich(ev.lade_tabellen(), 1, 10, 1)
    assert _metrik(at, "Bester von 24 gierigen Läufen") == ev.euro(e["bester"])
    assert _metrik(at, "Exakte Suche: Wert je Tag") == "−6,34 Euro"


def test_every_button_click_does_not_raise():
    anzahl = len(_app().button)
    assert anzahl >= 1
    for i in range(anzahl):
        at = _app()
        at.button[i].click().run()
        assert not at.exception, [str(e) for e in at.exception]
