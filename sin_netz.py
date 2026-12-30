"""Das Netz: ein Gitter mit zufällig entfernten Kanten, Depot in der Mitte, je Halt ein Gewinn.

Alle Zufallszahlen kommen aus SplitMix64 (sin_rng.py), jeder Zweck hat seinen eigenen Strom. Gleiche Zufalls-Seeds geben auf jeder Plattform dasselbe Netz.
Halte sind von 0 bis n - 1 nummeriert, das Depot hat die Nummer n."""

import hashlib
from dataclasses import dataclass

import numpy as np

import sin_constants as C
from sin_rng import SplitMix64


def strom(*teile) -> SplitMix64:
    """Eigener Zufallsstrom je Bezeichnung."""
    text = "|".join(str(t) for t in teile)
    return SplitMix64(int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "little"))


@dataclass
class Netz:
    n: int                       # Zahl der Halte
    depot: int                   # Nummer des Depots (= n)
    nachbarn: list               # je Knoten die aufsteigend sortierten Nachbarn
    position: list               # je Knoten (Zeile, Spalte) im Gitter
    gewinn: np.ndarray           # je Halt der Gewinn in Euro

    def kanten(self):
        return [(a, b) for a, liste in enumerate(self.nachbarn) for b in liste if a < b]

    def abstaende(self, start: int) -> list:
        """Kürzeste Entfernung (in Schritten) von `start` zu jedem Knoten."""
        d = [10 ** 9] * len(self.nachbarn)
        d[start] = 0
        front = [start]
        while front:
            neu = []
            for v in front:
                for w in self.nachbarn[v]:
                    if d[w] > d[v] + 1:
                        d[w] = d[v] + 1
                        neu.append(w)
            front = neu
        return d

    def fern(self) -> int:
        """Entfernung des am weitesten entfernten Halts vom Depot."""
        return max(self.abstaende(self.depot)[: self.n])


def _zusammenhaengend(N, menge) -> bool:
    nb = [[] for _ in range(N)]
    for a, b in menge:
        nb[a].append(b)
        nb[b].append(a)
    gesehen, stapel = {0}, [0]
    while stapel:
        v = stapel.pop()
        for w in nb[v]:
            if w not in gesehen:
                gesehen.add(w)
                stapel.append(w)
    return len(gesehen) == N


def erzeuge(saat: int, zeilen: int = C.ZEILEN, spalten: int = C.SPALTEN) -> Netz:
    """Netz zum Zufalls-Seed `saat`: Gitterkanten in Zufallsfolge ansehen, jede mit 20 % entfernen, wenn das Netz zusammenhängend bleibt."""
    rng = strom("s2", "netz", zeilen, spalten, saat)
    N = zeilen * spalten
    kanten = []
    for i in range(zeilen):
        for j in range(spalten):
            v = i * spalten + j
            if j + 1 < spalten:
                kanten.append((v, v + 1))
            if i + 1 < zeilen:
                kanten.append((v, v + spalten))
    menge = set(kanten)
    folge = list(kanten)
    rng.shuffle(folge)
    for e in folge:
        if rng.random() < C.ANTEIL_ENTFERNT:
            menge.discard(e)
            if not _zusammenhaengend(N, menge):
                menge.add(e)
    depot = (zeilen // 2) * spalten + (spalten // 2)
    ziele = [v for v in range(N) if v != depot]
    nr = {v: i for i, v in enumerate(ziele)}
    nr[depot] = len(ziele)
    nachbarn = [[] for _ in range(N)]
    for a, b in sorted(menge):
        nachbarn[nr[a]].append(nr[b])
        nachbarn[nr[b]].append(nr[a])
    for liste in nachbarn:
        liste.sort()
    position = [(v // spalten, v % spalten) for v in ziele] + [(depot // spalten, depot % spalten)]
    g = strom("s2", "gewinn", zeilen, spalten, saat)
    spanne = C.GEWINN_MAX - C.GEWINN_MIN
    gewinn = np.array([C.GEWINN_MIN + spanne * g.random() for _ in range(N - 1)])
    return Netz(N - 1, N - 1, nachbarn, position, gewinn)
