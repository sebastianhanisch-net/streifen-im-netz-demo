"""Verdikte und Zahlenformate an von Hand gesetzten Werten."""

import sin_evaluation as ev


def test_fertig_nennt_schranke_und_wege():
    art, text = ev.verdict_loesung(4.213, 21)
    assert art == "success"
    assert "4,21 Euro Gegnergewinn" in text and "Dafür standen 21 Wege in der Rechnung" in text and "Kein weiterer Weg" in text


def test_abgeschreckt_ist_eine_eigene_meldung():
    art, text = ev.verdict_loesung(0.0, 1)
    assert art == "info" and "abgeschreckt" in text and "Mit 1 Weg " in text and "Wert ist 0" in text
    assert ev.verdict_loesung(1e-6, 2)[0] == "success"            # knapp über der Grenze zählt noch als Angriff


def test_verlauf_nennt_die_luecke_zur_halbzeit():
    verlauf = [(1, 9.0, 0.0), (2, 7.0, 1.0), (3, 6.0, 1.5), (4, 5.0, 2.0), (5, 4.0, 4.0)]
    art, text = ev.verdict_verlauf(verlauf)
    assert art == "info"
    assert "Mit 3 Plänen" in text and "**4,50 Euro**" in text and "erst mit 5 Plänen" in text


def test_verlauf_mit_nur_einem_plan():
    assert "schon der erste Plan" in ev.verdict_verlauf([(1, 0.0, 0.0)])[1]


def test_gieriger_verlust_und_gleichstand():
    art, text = ev.verdict_gierig(-6.34, -6.658)
    assert art == "warning" and "**0,32 Euro je Tag**" in text and "−6,66 statt −6,34" in text
    art, text = ev.verdict_gierig(-6.34, -6.34)
    assert art == "info" and "−6,34 Euro" in text and "besagt wenig" in text
    assert ev.verdict_gierig(-1.000, -1.006)[0] == "warning"
    assert ev.verdict_gierig(-1.000, -1.004)[0] == "info"


def test_zahlenformate():
    assert ev.komma(-6.3377) == "−6,34" and ev.komma(-0.0001) == "0,00" and ev.komma(12.5, 1) == "12,5"
    assert ev.euro(2.5) == "2,50 Euro"
    assert ev.tausender(357213) == "357.213" and ev.tausender(21) == "21"
    assert ev.mit_wegen(1) == "Mit 1 Weg" and ev.mit_wegen(4) == "Mit 4 Wegen"
    assert ev.stehen_wege(1) == "stand 1 Weg" and ev.stehen_wege(4) == "standen 4 Wege"


def test_zusammenfassung_an_kuenstlichen_daten():
    daten = {"laeufe": {f"{L}_{k}": {"1": {"exakt": 0.0, "bester": -0.005}, "2": {"exakt": -1.0, "bester": -1.5}, "3": {"exakt": 0.0, "bester": -0.2}}
                        for L in (8, 9, 10) for k in (1, 2)}}
    zeilen = ev.zusammenfassung(daten)
    assert len(zeilen) == 6 and [(z["teams"], z["laenge"]) for z in zeilen][:3] == [(1, 8), (1, 9), (1, 10)]
    z = zeilen[0]
    assert z["netze"] == 3 and z["median"] == 0.2 and z["groesster"] == 0.5 and z["ueber"] == 2 and z["gleich"] == 1
