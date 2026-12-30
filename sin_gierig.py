"""Zum Vergleich: den nächsten Weg gierig statt exakt suchen.

Zwei Regeln, beide Team für Team (schon Berührtes zählt nicht noch einmal):
  "ziel":    zum Halt mit dem größten Gewicht je Entfernung, auf einem kürzesten Weg dorthin, dann von dort weiter;
  "schritt": zum Nachbarn mit dem größten neuen Gewicht.
Bei Gleichstand entscheidet eine Rangfolge der Knoten; je Regel gibt es 12 Rangfolgen, zusammen 24 Läufe. Gewertet wird der beste Lauf.
Die Ergebnisse sind vorgerechnet (tools/sin_erzeugen.py), weil 24 Läufe je Netz für die Seite zu lange dauern."""

import math

import numpy as np

import sin_constants as C
from sin_netz import Netz, strom
from sin_plan import EPS, LUECKE, Meister, anteile_auffuellen, bits, festlegung, obere_schranke
from sin_suche import beste

REGELN = ("ziel", "schritt")
RANGFOLGEN = 12


def raenge(netz: Netz, saat: int, zahl: int = RANGFOLGEN) -> list:
    """Die erste Rangfolge ist die Knotennummer, die übrigen sind aus dem Zufalls-Seed gemischt."""
    out = []
    for r in range(zahl):
        rang = list(range(netz.n + 1))
        if r:
            strom("s2", "rang", saat, r).shuffle(rang)
        out.append(rang)
    return out


def gierig(netz: Netz, w, teams: int, laenge: int, regel: str, rang: list, abst: list) -> np.ndarray:
    """Berührte Halte (0/1) der gierig gebauten Wege aller Teams für die Gewichte w."""
    n = netz.n
    w = [float(x) for x in w]
    gedeckt = [False] * n
    for _ in range(teams):
        v = netz.depot
        for schritt in range(laenge):
            rest = laenge - schritt
            nb = netz.nachbarn[v]
            if regel == "schritt":
                u = max(nb, key=lambda u: (w[u] if u < n and not gedeckt[u] else 0.0, -rang[u]))
            else:
                kand = [t for t in range(n) if not gedeckt[t] and w[t] > 1e-12 and abst[v][t] <= rest]
                if kand:
                    ziel = max(kand, key=lambda t: (w[t] / abst[v][t] if abst[v][t] else w[t], -rang[t]))
                    u = min((u for u in nb if abst[u][ziel] == abst[v][ziel] - 1), key=lambda u: rang[u])
                else:
                    u = min(nb, key=lambda u: rang[u])
            v = u
            if u < n:
                gedeckt[u] = True
    return np.array(gedeckt, dtype=float)


def nachziehen_mit(g: np.ndarray, suche, max_plaene: int = 500) -> float:
    """Wege nachziehen mit einer beliebigen Suche; Ende, wenn sie nichts Besseres mehr findet. Rückgabe: v mit den gefundenen Wegen."""
    gs = g + C.STRAFE
    P = [suche(gs)]
    gesehen = {P[0].tobytes()}
    meister = Meister(g, P[0])
    while True:
        meister.rechne()
        y, x, _ = meister.loesung()
        v = obere_schranke(g, anteile_auffuellen(x), np.array(P))
        if v <= LUECKE or len(P) >= max_plaene:
            return v
        y = y / max(math.fsum(y.tolist()), 1.0)
        neu = suche(y * gs)
        nutzen = math.fsum((y * g).tolist()) - math.fsum((y * gs * neu).tolist())
        if neu.tobytes() in gesehen or nutzen >= v - EPS:
            return v
        gesehen.add(neu.tobytes())
        P.append(neu)
        meister.dazu(neu)


def laeufe(netz: Netz, saat: int, laenge: int, teams: int) -> list:
    """Betreiberwert jedes der 24 gierigen Läufe; der erste ist Regel "ziel" mit der Rangfolge der Knotennummer."""
    abst = [netz.abstaende(v) for v in range(netz.n + 1)]
    ordnungen = raenge(netz, saat)
    werte = []
    for regel in REGELN:
        for rang in ordnungen:
            v = nachziehen_mit(netz.gewinn, lambda w: gierig(netz, w, teams, laenge, regel, rang, abst))
            werte.append(festlegung(netz.gewinn, v).wert)
    return werte


def nacheinander(netz: Netz, masken: np.ndarray) -> float:
    """Zwei Teams: je Team exakt, aber Team 2 erst nach Team 1 auf dem Rest. Rückgabe: Betreiberwert."""
    def suche(w):
        offen = np.asarray(w, dtype=float)
        gedeckt = np.zeros(netz.n)
        for _ in range(2):
            (i,), _ = beste(masken, offen, 1)
            neu = bits(int(masken[i]), netz.n)
            gedeckt = np.maximum(gedeckt, neu)
            offen = offen * (1.0 - neu)
        return gedeckt

    return festlegung(netz.gewinn, nachziehen_mit(netz.gewinn, suche)).wert
