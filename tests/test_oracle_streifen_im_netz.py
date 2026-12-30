"""Orakel: andere Rechenwege als die App.

A. Aufzählen der berührten Mengen gegen eine Rekursion über alle Wege.
B. "Eine Rechnung + Formel" gegen die Vollrechnung: je Antwortziel ein lineares Programm über ALLE gemeinsamen Pläne (HiGHS), Verzicht als eigener Fall.
C. Die beste Suche (ein Weg, beste zwei Wege) gegen ein gemischt-ganzzahliges Programm auf dem Netz, Schritt für Schritt aufgefächert (scipy/HiGHS)."""

import numpy as np
import pytest
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

import sin_constants as C
import sin_netz as N
import sin_plan as P
import sin_suche as S
import sin_wege as W


def rekursion(netz, laenge):
    out = set()

    def geh(v, m, h):
        if h == laenge:
            out.add(m)
            return
        for w in netz.nachbarn[v]:
            geh(w, m | (1 << w) if w < netz.n else m, h + 1)

    geh(netz.depot, 0, 0)
    return out


@pytest.mark.parametrize("zeilen,spalten,laenge", [(3, 4, 5), (4, 4, 6), (4, 5, 7)])
def test_deckungen_gegen_rekursion(zeilen, spalten, laenge):
    for saat in range(5):
        netz = N.erzeuge(saat, zeilen, spalten)
        alle = rekursion(netz, laenge)
        aufz = W.aufzaehlen(netz, laenge)
        assert aufz.deckungen == len(alle)
        maximal = {a for a in alle if not any(a != b and a & b == a for b in alle)}
        assert {int(m) for m in aufz.maximal} == maximal


def vollrechnung(netz, plaene):
    """Größter Betreiberwert: je angegriffenem Halt (oder Verzicht, -1) ein Programm über die Anteile x und die Kontrollen c <= x*Plan."""
    g, n, m = netz.gewinn, netz.n, len(plaene)
    best = -np.inf
    for ziel in range(-1, n):
        a, b = [], []
        for t in range(n):                                   # nicht mehr kontrollieren, als die Pläne berühren
            z = np.zeros(m + n)
            z[:m] = -plaene[:, t]
            z[m + t] = 1.0
            a.append(z)
            b.append(0.0)
        for t in range(n):                                   # kein Halt lohnt mehr als das Ziel
            if t == ziel:
                continue
            z = np.zeros(m + n)
            z[m + t] = -(g[t] + C.STRAFE)
            if ziel >= 0:
                z[m + ziel] += g[ziel] + C.STRAFE
                a.append(z)
                b.append(g[ziel] - g[t])
            else:
                a.append(z)
                b.append(-g[t])
        if ziel >= 0:                                        # der Angriff lohnt mindestens so sehr wie Verzicht
            z = np.zeros(m + n)
            z[m + ziel] = g[ziel] + C.STRAFE
            a.append(z)
            b.append(g[ziel])
        obj = np.zeros(m + n)
        if ziel >= 0:
            obj[m + ziel] = -(C.STRAFE + (1 + C.FOLGE) * g[ziel])
        res = linprog(obj, A_ub=np.array(a), b_ub=np.array(b), A_eq=np.append(np.ones(m), np.zeros(n))[None, :], b_eq=[1.0],
                      bounds=[(0, None)] * m + [(0, 1)] * n, method="highs")
        if res.status != 0:
            continue
        best = max(best, 0.0 if ziel < 0 else float(-res.fun - (1 + C.FOLGE) * g[ziel]))
    return best


@pytest.mark.parametrize("zeilen,spalten,laenge,teams,anzahl", [(3, 4, 4, 1, 6), (3, 4, 4, 2, 5), (4, 4, 5, 1, 4), (3, 3, 3, 1, 6)])
def test_formel_gegen_vollrechnung(zeilen, spalten, laenge, teams, anzahl):
    for saat in range(anzahl):
        netz = N.erzeuge(saat, zeilen, spalten)
        aufz = W.aufzaehlen(netz, laenge)
        f = P.festlegung(netz.gewinn, P.loese(netz.gewinn, aufz.maximal, teams).v)
        einzel = rekursion(netz, laenge)
        mengen = sorted(einzel) if teams == 1 else sorted({a | b for a in einzel for b in einzel})
        plaene = np.array([P.bits(m, netz.n) for m in mengen])
        assert f.wert == pytest.approx(vollrechnung(netz, plaene), abs=1e-6), (saat,)


def milp_bester_plan(netz, laenge, teams, w):
    """Größtes Gewicht, das `teams` Wege aus `laenge` Schritten berühren: Fluss durch die Schichten, z_t <= Zufluss nach t."""
    boegen = [(v, u) for v, liste in enumerate(netz.nachbarn) for u in liste]
    nb, n, K = len(boegen), netz.n, netz.n + 1
    nf = nb * laenge                                          # f[h, bogen]: wie viele Teams gehen im Schritt h den Bogen
    spalten = nf + n
    A, lo, hi = [], [], []

    def zeile():
        return np.zeros(spalten)

    z = zeile()
    for i, (v, _) in enumerate(boegen):
        if v == netz.depot:
            z[i] = 1
    A.append(z)
    lo.append(teams)
    hi.append(teams)
    for h in range(1, laenge):                               # Erhaltung: wer in Schritt h-1 in v ankommt, geht in Schritt h von v aus
        for v in range(K):
            z = zeile()
            for i, (a, b) in enumerate(boegen):
                if b == v:
                    z[(h - 1) * nb + i] += 1
                if a == v:
                    z[h * nb + i] -= 1
            A.append(z)
            lo.append(0)
            hi.append(0)
    for t in range(n):
        z = zeile()
        z[nf + t] = 1
        for h in range(laenge):
            for i, (_, b) in enumerate(boegen):
                if b == t:
                    z[h * nb + i] -= 1
        A.append(z)
        lo.append(-np.inf)
        hi.append(0)
    ziel = np.zeros(spalten)
    ziel[nf:] = -np.asarray(w)
    oben = np.r_[np.full(nf, teams), np.ones(n)]
    for i, (v, _) in enumerate(boegen):                       # im ersten Schritt geht es nur vom Depot aus
        if v != netz.depot:
            oben[i] = 0
    res = milp(ziel, integrality=np.r_[np.ones(nf), np.zeros(n)], bounds=Bounds(0, oben),
               constraints=[LinearConstraint(np.array(A), lo, hi)], options={"mip_rel_gap": 0.0, "time_limit": 30.0})
    assert res.status == 0, res.message
    return -res.fun


@pytest.mark.parametrize("teams", [1, 2])
def test_suche_gegen_ganzzahliges_programm(teams):
    for saat in range(4):
        netz = N.erzeuge(saat, 4, 5)
        aufz = W.aufzaehlen(netz, 6)
        rng = N.strom("test", "gewicht", saat, teams)
        w = np.array([rng.random() if rng.random() < 0.6 else 0.0 for _ in range(netz.n)])
        idx, wert = S.beste(aufz.maximal, w, teams)
        gedeckt = np.zeros(netz.n)
        for i in idx:
            gedeckt = np.maximum(gedeckt, P.bits(int(aufz.maximal[i]), netz.n))
        assert float((w * gedeckt).sum()) == pytest.approx(wert, abs=1e-9)
        assert wert == pytest.approx(milp_bester_plan(netz, 6, teams, w), abs=1e-6)


def test_paarsuche_mit_abschneiden_gegen_alle_paare():
    netz = N.erzeuge(3)
    aufz = W.aufzaehlen(netz, 8)
    masken = aufz.maximal[:300]
    for saat in range(5):
        rng = N.strom("test", "paare", saat)
        w = np.array([rng.random() if rng.random() < 0.3 else 0.0 for _ in range(netz.n)])
        _, wert = S.beste(masken, w, 2)
        M = np.array([P.bits(int(m), netz.n) for m in masken])
        alle = max(float((w * np.maximum(M[i], M)).sum(axis=1).max()) for i in range(len(M)))
        assert wert == pytest.approx(alle, abs=1e-9)
