"""Jede Zahl aus README, App-Texten, Hilfetexten und Preset-Beschreibungen, nachgerechnet. Die README nennt, was nur Messung ist.

Zahlen, die an der gewählten Mischung hängen (welche und wie viele Wege), werden als Band geprüft; Werte, die eindeutig sind, genau."""

from pathlib import Path

import numpy as np
import pytest

import sin_constants as C
import sin_evaluation as ev
import sin_gierig as G
import sin_netz as N
import sin_plan as P
import sin_wege as W

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
DATEN = ev.lade_tabellen()


@pytest.fixture(scope="module")
def netz():
    return N.erzeuge(1)


@pytest.fixture(scope="module")
def aufz(netz):
    return {L: W.aufzaehlen(netz, L) for L in (8, 9, 10)}


@pytest.fixture(scope="module")
def loesungen(netz, aufz):
    return {(L, k): P.loese(netz.gewinn, aufz[L].maximal, k) for L in (8, 9, 10) for k in (1, 2)}


def test_modell_zahlen(netz):
    assert (C.STRAFE, C.FOLGE, C.GEWINN_MIN, C.GEWINN_MAX, C.ANTEIL_ENTFERNT) == (10.0, 0.5, 2.0, 10.0, 0.2)
    assert (C.ZEILEN, C.SPALTEN) == (6, 8)
    assert netz.n == 47 and len(netz.kanten()) == 70 and netz.fern() == 7
    assert round(float(netz.gewinn.min()), 2) == 2.21 and round(float(netz.gewinn.max()), 2) == 9.54
    for satz in ("47 Halte", "70 Kanten", "höchstens 7 Schritten", "2,21 und 9,54 Euro", "6 × 8", "20 %", "20 feste Netze"):
        assert satz in README, satz
    for satz in ("Gewinne (2 bis 10 Euro), Strafe (10 Euro) und Folgeschaden (0,5)", "höchstens 8 Schritte", "Gewinn des Gegners mal 1,5"):
        assert satz in APP, satz
    assert len(C.NETZE) == 20


def test_wegzahlen_im_beispielnetz(netz, aufz):
    assert W.wegfolgen(netz, 10) == 357213
    assert aufz[10].deckungen == 26453 and len(aufz[10].maximal) == 3327
    for satz in ("357.213", "26.453", "3.327"):
        assert satz in README, satz
    assert 3327 * 3328 // 2 == 5_536_128  # rund 5,5 Millionen Paare
    assert "rund 5,5 Millionen Paare" in README


def test_wege_bei_laenge_12(netz):
    ebenen = W._ebenen(netz, 12)
    assert len(np.unique(ebenen[-1] >> np.uint64(6))) == 122313
    assert "122.313 bei Länge 12" in README and "122.313 bei Länge 12" in APP
    assert "26.453 bei Länge 10" in APP


def test_tausende_bis_hunderttausende():
    zahlen = [W.wegfolgen(N.erzeuge(s), L) for s in C.NETZE for L in (8, 9, 10)]
    assert min(zahlen) == 7496 and max(zahlen) == 357213
    assert "Tausende bis Hunderttausende" in APP and "7.496 bis 357.213" in README


@pytest.mark.parametrize("L,k,wert", [(8, 1, -7.41), (8, 2, -2.80), (9, 1, -7.41), (9, 2, -2.23), (10, 1, -6.34), (10, 2, -1.63)])
def test_wertetabelle(netz, loesungen, L, k, wert):
    f = P.festlegung(netz.gewinn, loesungen[L, k].v)
    assert round(f.wert, 2) == pytest.approx(wert)
    zeile = next(z for z in README.splitlines() if z.startswith(f"| {L} |"))
    assert ev.komma(f.wert) == zeile.split("|")[2 + k - 1].strip()


def test_gegnergewinn_und_angriff(netz, loesungen):
    r = loesungen[10, 1]
    f = P.festlegung(netz.gewinn, r.v)
    assert round(r.v, 2) == 4.21 and f.ziel + 1 == 15 and round(float(netz.gewinn[f.ziel]), 2) == 4.26
    assert int((f.c <= 1e-9).sum()) == 16
    for satz in ("4,21 Euro", "Halt 15", "4,26 Euro", "16 der 47 Halte"):
        assert satz in README, satz


def test_laenge_8_und_9_gleich_bei_einem_team(netz, loesungen):
    assert loesungen[8, 1].v == pytest.approx(loesungen[9, 1].v, abs=1e-7)
    assert "von Länge 8 auf 9 ändert mit einem Team nichts" in README
    andere = [ev.vergleich(DATEN, saat, 9, 1)["exakt"] - ev.vergleich(DATEN, saat, 8, 1)["exakt"] for saat in C.NETZE if saat != 1]
    assert len(andere) == 19 and min(andere) > 0.01
    assert "in den anderen 19 Netzen steigt der Wert" in README


def test_wege_in_der_rechnung(netz, loesungen):
    """An der Mischung hängende Zahlen: als Band (README: „rund 20“ bzw. „rund 40“ Wege)."""
    n = {k: len({m for plan in loesungen[10, k].plaene for m in plan}) for k in (1, 2)}
    assert 15 <= n[1] <= 30 and 30 <= n[2] <= 60
    assert "rund 20 Wege" in README and "rund 40 Wege" in README
    r = loesungen[10, 1]
    mix = int((r.x > 1e-9).sum())
    assert 8 <= mix <= 30
    besuch = r.anteile_je_halt()
    c = P.festlegung(netz.gewinn, r.v).c
    assert int((besuch > c + 1e-6).sum()) > 47 / 2
    assert "an mehr als der Hälfte der Halte" in README


def test_verlauf_bleibt_lange_weit_auseinander(loesungen):
    verlauf = loesungen[10, 1].verlauf
    n = len(verlauf)
    assert all(u == 0.0 for m, _, u in verlauf if m <= n // 2)
    assert verlauf[(n - 1) // 2][1] - verlauf[(n - 1) // 2][2] > 1.0
    assert "nach der Hälfte der Schritte die untere Schranke noch 0" in README


def ohne_umkehren(netz, L):
    """Zahl der Wegfolgen und ihre Deckungen, wenn kein Schritt sofort zurückgeht."""
    stand = {(netz.depot, -1, 0): 1}
    for _ in range(L):
        neu = {}
        for (v, vor, maske), c in stand.items():
            for w in netz.nachbarn[v]:
                if w != vor:
                    key = (w, v, maske | (1 << w) if w < netz.n else maske)
                    neu[key] = neu.get(key, 0) + c
        stand = neu
    return sum(stand.values()), {k[2] for k in stand}


def test_ohne_umkehren(netz):
    zahl, deckungen = ohne_umkehren(netz, 10)
    assert zahl == 9886
    masken = W.maximale(np.array(sorted(deckungen), dtype=np.uint64))
    v = P.loese(netz.gewinn, masken, 1).v
    wert = P.festlegung(netz.gewinn, v).wert
    assert round(wert, 2) == -9.40
    for text in (README, APP):
        assert "9.886" in text and "−9,40" in text and "−6,34" in text


def test_acht_wege_reichen(netz, loesungen):
    """Die vorgerechnete Mischung aus 8 Wegen erreicht denselben Gegnergewinn (dass 7 nicht reichen, ist nur beim Vorrechnen gemessen)."""
    acht = DATEN["acht_wege"]["masken"]
    assert len(acht) == 8
    aufz10 = W.aufzaehlen(netz, 10)
    assert all(W.deckung(netz, W.weg_zu(netz, aufz10, m)) == m for m in acht)
    v = P.loese(netz.gewinn, np.array(acht, dtype=np.uint64), 1).v
    assert v == pytest.approx(loesungen[10, 1].v, abs=1e-7)
    assert "8 Wegen" in README


def test_vorgerechnet_passt_zum_code():
    assert DATEN["erzeuger"] == ev.erzeuger_hash(), "data/tables.json ist veraltet: python tools/sin_erzeugen.py"
    assert DATEN["netze"] == list(C.NETZE) and DATEN["modell"] == ev.modell()
    assert len(DATEN["laeufe"]) == 6 and all(len(je) == 20 for je in DATEN["laeufe"].values())


@pytest.mark.parametrize("L,k", [(8, 1), (10, 2)])
def test_vorgerechnete_exakte_werte(L, k):
    for saat in C.NETZE:
        netz = N.erzeuge(saat)
        v = P.loese(netz.gewinn, W.aufzaehlen(netz, L).maximal, k).v
        assert P.festlegung(netz.gewinn, v).wert == pytest.approx(ev.vergleich(DATEN, saat, L, k)["exakt"], abs=1e-6), saat


@pytest.mark.parametrize("saat,L,k", [(1, 10, 1), (1, 8, 2), (7, 9, 1)])
def test_vorgerechnete_gierige_werte(saat, L, k):
    netz = N.erzeuge(saat)
    werte = G.laeufe(netz, saat, L, k)
    e = ev.vergleich(DATEN, saat, L, k)
    assert len(werte) == 24
    assert max(werte) == pytest.approx(e["bester"], abs=1e-6) and werte[0] == pytest.approx(e["erster"], abs=1e-6)


def test_gierig_ist_nie_besser_als_exakt():
    for je in DATEN["laeufe"].values():
        for e in je.values():
            assert e["erster"] <= e["bester"] + 1e-9 <= e["exakt"] + 2e-6


def test_tabelle_im_readme_ist_die_vorgerechnete():
    for z in ev.zusammenfassung(DATEN):
        zeile = (f"| {z['teams']} | {z['laenge']} | {ev.komma(z['median'])} | {ev.komma(z['groesster'])} | "
                 f"{z['ueber']} von {z['netze']} | {z['gleich']} von {z['netze']} |")
        assert zeile in README, zeile


def test_aussagen_ueber_die_gierige_suche():
    zeilen = ev.zusammenfassung(DATEN)
    assert (min(z["ueber"] for z in zeilen), max(z["ueber"] for z in zeilen)) == (12, 20)
    assert "in 12 bis 20 von 20 Netzen mehr als 0,10 Euro" in README
    verlust = {L: ev.vergleich(DATEN, 1, L, 1)["exakt"] - ev.vergleich(DATEN, 1, L, 1)["bester"] for L in (8, 9, 10)}
    assert verlust[9] < 0.005 and verlust[10] < 0.005 and ev.komma(verlust[8]) == "0,05"
    assert "findet der beste Lauf bei Länge 9 und 10 den besten Wert (bei Länge 8 fehlen 0,05 Euro)" in README


def test_team_nach_team_exakt_verliert_nichts():
    verluste = [e["exakt"] - e["nacheinander"] for L in (8, 9, 10) for e in DATEN["laeufe"][f"{L}_2"].values()]
    assert len(verluste) == 60 and sum(v > 0.01 for v in verluste) == 0
    assert "0 von 60" in README
    netz = N.erzeuge(2)
    assert G.nacheinander(netz, W.aufzaehlen(netz, 8).maximal) == pytest.approx(ev.vergleich(DATEN, 2, 8, 2)["nacheinander"], abs=1e-6)


def test_abgeschreckte_netze():
    zahl = {key: sum(e["exakt"] == 0.0 for e in je.values()) for key, je in DATEN["laeufe"].items()}
    assert zahl == {"8_1": 0, "9_1": 0, "10_1": 0, "8_2": 0, "9_2": 0, "10_2": 1}
    assert "in einem der 20 Netze" in README


def test_wert_faellt_nie_mit_laenge_oder_zweitem_team():
    for saat in C.NETZE:
        for k in (1, 2):
            werte = [ev.vergleich(DATEN, saat, L, k)["exakt"] for L in (8, 9, 10)]
            assert werte[0] <= werte[1] + 1e-7 and werte[1] <= werte[2] + 1e-7
        for L in (8, 9, 10):
            assert ev.vergleich(DATEN, saat, L, 1)["exakt"] <= ev.vergleich(DATEN, saat, L, 2)["exakt"] + 1e-7


def test_texte_nennen_die_laeufe():
    for text in (README, APP):
        assert "24 Läufe" in text or "24 Läufen" in text
        assert "12 " in text
    assert G.RANGFOLGEN * len(G.REGELN) == 24


def test_preset_beschreibungen():
    assert "Zufalls-Seed 1" in C.PRESET_HELP["Ein Team"] and "10 Schritten" in C.PRESET_HELP["Ein Team"]
    assert C.PRESETS["Ein Team"] == {"laenge": 10, "teams": 1, "netz": 1}
    assert "zwei Teams" in C.PRESET_HELP["Zwei Teams"] and C.PRESETS["Zwei Teams"]["teams"] == 2
    assert "8 Schritte" in C.PRESET_HELP["Kurze Streife"] and C.PRESETS["Kurze Streife"]["laenge"] == 8


def test_testzahl_in_der_readme():
    """Die README nennt die Testzahl; sie wird gegen die gesammelten Tests geprüft."""
    import re
    import subprocess
    import sys

    aus = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120).stdout
    zahl = int(re.search(r"(\d+) tests? collected", aus).group(1))
    assert f"{zahl} Tests" in README, zahl
