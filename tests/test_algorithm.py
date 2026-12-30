"""Der Kern an der Handinstanz (ausgeschriebene Handrechnung) und gegen HiGHS als zweiten Rechenweg.

Handrechnung (ein Team, Streife aus 2 Schritten):
  Alle Wege: D-A-B (berührt A, B), D-A-D (A), D-C-D (C), D-E-D (E). Maximale Mengen: {A,B}, {C}, {E}.
  Anteile x1, x2, x3. Der Gegner holt an B, C, E je 8 - 18 c. Gleich groß bei c = 1/3: v = 8 - 6 = 2.
  An A holt er 4 - 14 c_A; um dort nicht über 2 zu kommen, reicht c_A = 2/14 = 1/7: Die Streife läuft an 1/3 der Tage über A, kontrolliert A nur an 3/7 davon.
  Angriff: A bringt dem Betreiber 10/7 - 6*6/7 = -26/7, B, C, E bringen 10/3 - 12*2/3 = -14/3. Also A, Wert -26/7.
  Wege nachziehen: nur {A,B}: v = 8; dazu {C}: v = 8; dazu {E}: v = 2. Untere Schranke mit Gewichten je 1/3 auf B, C, E: 8 - 18/3 = 2.
  Zwei Teams: c = 2/3 >= 8/18 auf B, C, E möglich: alle abgeschreckt, Wert 0."""

from fractions import Fraction as F

import numpy as np
import pytest
from scipy.optimize import linprog

import sin_constants as C
import sin_plan as P
import sin_suche as S
import sin_wege as W
from conftest import A, B, C_, D, E


def test_deckungen_von_hand(hand):
    aufz = W.aufzaehlen(hand, 2)
    assert aufz.deckungen == 4                                  # {A,B}, {A}, {C}, {E}
    assert sorted(int(m) for m in aufz.maximal) == [3, 4, 8]    # {A,B}, {C}, {E}
    assert W.wegfolgen(hand, 2) == 4


def test_wege_nachziehen_von_hand(hand):
    aufz = W.aufzaehlen(hand, 2)
    r = P.loese(hand.gewinn, aufz.maximal, 1)
    assert [m for m, _, _ in r.verlauf] == [1, 2, 3]
    assert [o for _, o, _ in r.verlauf] == pytest.approx([8, 8, 2], abs=1e-9)
    assert r.plaene[0] == (3,)                                  # der erste Plan sammelt am meisten ein: {A,B}
    assert r.v == pytest.approx(F(2), abs=1e-9) and r.unten == pytest.approx(2, abs=1e-9)
    assert r.x == pytest.approx([1 / 3] * 3, abs=1e-9)


def test_festlegung_von_hand(hand):
    f = P.festlegung(hand.gewinn, 2.0)
    assert f.c == pytest.approx([1 / 7, 1 / 3, 1 / 3, 1 / 3])
    assert f.ziel == A
    assert f.wert == pytest.approx(float(F(-26, 7)))
    assert float(F(1, 3) * 10 - F(2, 3) * 12) == pytest.approx(-14 / 3)


def test_zwei_teams_von_hand(hand):
    aufz = W.aufzaehlen(hand, 2)
    r = P.loese(hand.gewinn, aufz.maximal, 2)
    assert r.v == 0.0
    f = P.festlegung(hand.gewinn, r.v)
    assert f.ziel == -1 and f.wert == 0.0
    idx, wert = S.beste(aufz.maximal, np.array([1.0, 2.0, 5.0, 4.0]), 2)
    assert wert == pytest.approx(9.0)                           # C und E
    assert sorted(int(aufz.maximal[i]) for i in idx) == [4, 8]


def test_weg_zu_jeder_maximalen_menge(hand):
    aufz = W.aufzaehlen(hand, 2)
    for m in aufz.maximal:
        weg = W.weg_zu(hand, aufz, int(m))
        assert W.ist_weg(hand, weg, 2) and W.deckung(hand, weg) == int(m)
    assert W.weg_zu(hand, aufz, 3) == [D, A, B]
    assert not W.ist_weg(hand, [D, A, C_], 2) and not W.ist_weg(hand, [D, E], 2)


@pytest.mark.parametrize("laenge", [8, 9, 10])
def test_beispielnetz_gegen_das_grosse_programm(beispiel, laenge):
    """Ein Team: derselbe v wie ein einziges Programm über alle maximalen Mengen (HiGHS, anderer Rechenweg)."""
    aufz = W.aufzaehlen(beispiel, laenge)
    r = P.loese(beispiel.gewinn, aufz.maximal, 1)
    g, n = beispiel.gewinn, beispiel.n
    M = np.array([P.bits(int(m), n) for m in aufz.maximal])
    res = linprog(np.r_[np.zeros(len(M)), 1.0], A_ub=np.hstack([-(M * (g + C.STRAFE)).T, -np.ones((n, 1))]), b_ub=-g,
                  A_eq=np.r_[np.ones(len(M)), 0.0][None, :], b_eq=[1.0], bounds=[(0, None)] * (len(M) + 1), method="highs")
    assert res.status == 0
    assert r.v == pytest.approx(float(res.x[-1]), abs=1e-7)


@pytest.mark.parametrize("teams", [1, 2])
def test_mischung_ist_zulaessig_und_bewiesen(beispiel, teams):
    """Werte, Schranken und Zulässigkeit, nicht die Lösung selbst: jeder Weg hat L Schritte, c höchstens der Besuchsanteil, Lücke <= 1e-7."""
    aufz = W.aufzaehlen(beispiel, 10)
    r = P.loese(beispiel.gewinn, aufz.maximal, teams)
    assert r.v - r.unten <= P.LUECKE
    assert r.x.min() >= 0 and r.x.sum() == pytest.approx(1.0)
    f = P.festlegung(beispiel.gewinn, r.v)
    assert np.all(r.anteile_je_halt() >= f.c - 1e-7)
    for plan in r.plaene:
        assert len(plan) == teams
        for m in plan:
            weg = W.weg_zu(beispiel, aufz, m)
            assert W.ist_weg(beispiel, weg, 10) and W.deckung(beispiel, weg) == m
    verlauf = r.verlauf
    assert all(a[1] >= b[1] - 1e-9 for a, b in zip(verlauf, verlauf[1:]))      # die obere Schranke steigt nie
    assert all(a[2] <= b[2] + 1e-9 for a, b in zip(verlauf, verlauf[1:]))      # die untere fällt nie


def test_zweimal_rechnen_gibt_dasselbe(beispiel):
    """Feste Regeln im Simplex und in der Suche: gleiche Eingabe, gleiche Pläne und Anteile."""
    aufz = W.aufzaehlen(beispiel, 10)
    a, b = P.loese(beispiel.gewinn, aufz.maximal, 2), P.loese(beispiel.gewinn, aufz.maximal, 2)
    assert a.plaene == b.plaene and np.array_equal(a.x, b.x)


@pytest.mark.parametrize("seed", [1, 4, 12])
def test_angegriffen_wird_der_kleinste_lohnende_halt(seed):
    """Aussage in der App: Unter den Halten mit Gewinn ab v wählt der Gegner (Gleichstand zugunsten des Betreibers) den mit dem kleinsten Gewinn."""
    import sin_netz as N

    netz = N.erzeuge(seed)
    g = netz.gewinn
    for v in (0.5, 2.5, 4.2, 6.0):
        f = P.festlegung(g, v)
        lohnend = np.nonzero(g >= v)[0]
        assert f.ziel == lohnend[np.argmin(g[lohnend])]
        assert np.all(f.c[g < v] == 0)
