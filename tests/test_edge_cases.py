"""Randfälle: ein Halt, alle Gewinne gleich, abgeschreckt, Halt außer Reichweite, Grenzen der Verfahren."""

import numpy as np
import pytest

import sin_netz as N
import sin_plan as P
import sin_suche as S
import sin_wege as W


def kette(gewinne):
    """Depot an einem Ende einer Kette: Halt 0 neben dem Depot, dann 1, 2, ..."""
    n = len(gewinne)
    nachbarn = [[] for _ in range(n + 1)]
    for a, b in [(n, 0)] + [(i, i + 1) for i in range(n - 1)]:
        nachbarn[a].append(b)
        nachbarn[b].append(a)
    return N.Netz(n=n, depot=n, nachbarn=[sorted(x) for x in nachbarn], position=[(0, i + 1) for i in range(n)] + [(0, 0)],
                  gewinn=np.array(gewinne, dtype=float))


def test_ein_halt_ist_sofort_abgeschreckt():
    netz = kette([5.0])
    aufz = W.aufzaehlen(netz, 1)
    r = P.loese(netz.gewinn, aufz.maximal, 1)
    assert r.v == 0.0 and r.verlauf == [(1, 0.0, 0.0)]
    f = P.festlegung(netz.gewinn, r.v)
    assert f.ziel == -1 and f.wert == 0.0 and f.c[0] == pytest.approx(5 / 15)


def test_unerreichbarer_halt_setzt_v():
    """Länge kleiner als die größte Entfernung: am unerreichbaren Halt holt der Gegner seinen ganzen Gewinn."""
    netz = kette([3.0, 4.0, 9.0])
    r = P.loese(netz.gewinn, W.aufzaehlen(netz, 2).maximal, 1)
    assert r.v == pytest.approx(9.0)
    f = P.festlegung(netz.gewinn, r.v)
    assert f.ziel == 2 and f.wert == pytest.approx(-1.5 * 9.0)


def test_alle_gewinne_gleich_nimmt_den_ersten_halt():
    netz = kette([6.0, 6.0, 6.0])
    f = P.festlegung(netz.gewinn, 2.0)
    assert f.ziel == 0
    assert f.c == pytest.approx([0.25] * 3)


def test_grenze_bei_v_gleich_gewinn():
    g = np.array([2.0, 4.0, 8.0])
    f = P.festlegung(g, 4.0)
    assert f.c.tolist() == pytest.approx([0.0, 0.0, 4 / 18])
    assert f.ziel == 1                                  # g = v zählt mit: unkontrolliert, Gegner holt genau v


def test_v_null_heisst_verzicht():
    g = np.array([2.0, 8.0])
    f = P.festlegung(g, 0.0)
    assert f.ziel == -1 and f.wert == 0.0
    assert f.c.tolist() == pytest.approx([2 / 12, 8 / 18])


def test_zu_viele_halte():
    netz = kette([3.0] * (W.MAX_HALTE + 1))
    with pytest.raises(ValueError):
        W.aufzaehlen(netz, 2)
    assert W.MAX_HALTE == 57
    assert W.aufzaehlen(kette([3.0] * W.MAX_HALTE), 2).deckungen >= 1


def test_suche_mit_einer_menge_und_drei_teams():
    masken = np.array([3], dtype=np.uint64)
    assert S.beste(masken, np.array([1.0, 2.0]), 2) == ((0, 0), pytest.approx(3.0))
    assert S.beste(masken, np.array([1.0, 2.0]), 1) == ((0,), pytest.approx(3.0))
    with pytest.raises(ValueError):
        S.beste(masken, np.array([1.0, 2.0]), 3)


def test_gleichstand_nimmt_die_erste_menge():
    masken = np.array([0b011, 0b110, 0b101], dtype=np.uint64)
    assert S.beste(masken, np.array([1.0, 1.0, 1.0]), 1)[0] == (0,)
    assert S.beste(masken, np.array([1.0, 1.0, 1.0]), 2)[0] == (0, 1)


def test_keine_menge_zu_maske():
    netz = kette([3.0, 4.0])
    with pytest.raises(ValueError):
        W.weg_zu(netz, W.aufzaehlen(netz, 1), 0b10)


def test_netze_sind_zusammenhaengend_und_haben_47_halte():
    for saat in (0, 5, 11):
        netz = N.erzeuge(saat)
        assert netz.n == 47 and netz.fern() < 10 ** 9
        assert all(netz.depot != v for v in range(netz.n))
