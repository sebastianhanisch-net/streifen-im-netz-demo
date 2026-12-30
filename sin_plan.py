"""Wege nachziehen (Spaltenerzeugung), das Hauptverfahren, und die Festlegung aus dem Ergebnis.

Gesucht ist v, der kleinste Höchstgewinn, den der Gegner je Tag holen kann, über alle Mischungen von Einsatzplänen (mindestens 0, weil er verzichten
darf). Das kleine lineare Programm über die bisher gefundenen Pläne wird mit einem eigenen Simplex-Verfahren gelöst: nur elementweise Rechnungen
und eine feste Regel bei Gleichständen. Damit liefert jeder Rechner dieselbe Lösung, auch wenn mehrere gleich gut sind.

Die Richtigkeit hängt nicht am Simplex: Aus der Mischung x folgt direkt eine obere Schranke, aus den Gewichten y und der exakten Suche eine untere
Schranke. Treffen sich beide, ist der Wert bewiesen."""

import math
from dataclasses import dataclass

import numpy as np

import sin_constants as C
from sin_suche import beste

EPS = 1e-9
LUECKE = 1e-7        # Schranken gelten als zusammengefallen


class Meister:
    """min v  unter  v + (g_t + Strafe) * (Summe_j x_j P_jt) - s_t = g_t,  Summe x = 1,  v, s, x >= 0.

    Variablen: 0 = v, 1..n = Schlupf s_t, n+1 = Hilfsspalte (merkt sich die Inverse der letzten Zeile, darf nie in die Basis), ab n+2 die Anteile x_j.
    Zeilen 0..n-1 gehören zu den Halten, Zeile n zur Summe. Weil nur v Kosten hat, sind alle reduzierten Kosten die negative Zeile von v."""

    def __init__(self, g: np.ndarray, erster: np.ndarray):
        n = len(g)
        self.n, self.g, self.gs = n, np.asarray(g, dtype=float), np.asarray(g, dtype=float) + C.STRAFE
        T = np.zeros((n + 1, n + 3))
        T[:n, 0] = 1.0
        for t in range(n):
            T[t, 1 + t] = -1.0
        T[n, n + 1] = 1.0
        T[:n, n + 2] = self.gs * erster
        T[n, n + 2] = 1.0
        self.rechts = np.append(self.g, 1.0)
        self.T = T
        self.basis = [1 + t for t in range(n)] + [n + 1]
        self.v_zeile = None
        self._pivot(n, n + 2)                              # x_0 = 1
        a = self.rechts[:n].copy()                        # g_t - (g_t + Strafe) * P_0t: was der Gegner beim ersten Plan holt
        if a.max() > EPS:
            t = int(np.argmax(a))
            self._pivot(t, 0)                              # v wird Basisvariable in der Zeile des größten Werts
            for i in range(n):
                if i != t:
                    self.basis[i] = 1 + i
                    self.T[i] /= self.T[i, 1 + i]
                    self.rechts[i] = -self.rechts[i]
            self.v_zeile = t
        else:                                              # schon der erste Plan schreckt alle ab: v = 0, s_t = -a_t
            for i in range(n):
                self.basis[i] = 1 + i
                self.T[i] /= self.T[i, 1 + i]
                self.rechts[i] = -self.rechts[i]
        np.maximum(self.rechts, 0.0, out=self.rechts)

    def _pivot(self, r: int, e: int):
        p = self.T[r, e]
        self.T[r] /= p
        self.rechts[r] /= p
        f = self.T[:, e].copy()
        f[r] = 0.0
        aktiv = np.nonzero(f)[0]
        self.T[aktiv] -= f[aktiv][:, None] * self.T[r]
        self.rechts[aktiv] -= f[aktiv] * self.rechts[r]
        self.basis[r] = e

    def dazu(self, P: np.ndarray):
        """Neue Spalte (Plan mit den berührten Halten P); ihre Darstellung in der aktuellen Basis: B^-1 a, elementweise summiert."""
        spalte = self.T[:, self.n + 1].copy()
        for t in np.nonzero(P)[0]:
            spalte += self.T[:, 1 + t] * (-self.gs[t])
        self.T = np.column_stack([self.T, spalte])

    def rechne(self):
        """Bis zum Optimum pivotieren."""
        entartet = 0
        for _ in range(100000):
            if self.v_zeile is None:
                return
            ziel = -self.T[self.v_zeile]                   # reduzierte Kosten
            ziel[0] = 0.0
            ziel[self.n + 1] = 0.0
            if entartet < 50:
                e = int(np.argmin(ziel))                   # größte Verbesserung, bei Gleichstand kleinster Index
                if ziel[e] >= -EPS:
                    return
            else:                                          # Regel von Bland gegen Kreisen
                kand = np.nonzero(ziel < -EPS)[0]
                if not len(kand):
                    return
                e = int(kand[0])
            zeilen = np.nonzero(self.T[:, e] > EPS)[0]
            if not len(zeilen):
                raise ArithmeticError("Programm unbeschränkt")
            quot = self.rechts[zeilen] / self.T[zeilen, e]
            klein = quot.min()
            gleich = zeilen[quot <= klein + 1e-12]
            r = int(min(gleich, key=lambda i: self.basis[i]))
            entartet = entartet + 1 if klein <= 1e-12 else 0
            self._pivot(r, e)
            np.maximum(self.rechts, 0.0, out=self.rechts)  # Rundungsreste
            if r == self.v_zeile:                          # v verlässt die Basis: v = 0, alle abgeschreckt
                self.v_zeile = None
        raise ArithmeticError("Simplex bricht nicht ab")

    def loesung(self):
        """(y, x, v): Gewichte je Halt, Anteile je Plan, kleinster Höchstgewinn."""
        x = np.zeros(self.T.shape[1] - self.n - 2)
        v = 0.0
        for i, b in enumerate(self.basis):
            if b >= self.n + 2:
                x[b - self.n - 2] = self.rechts[i]
            elif b == 0:
                v = self.rechts[i]
        if self.v_zeile is None:
            y = np.zeros(self.n)
        else:
            y = np.maximum(-self.T[self.v_zeile, 1: self.n + 1], 0.0)
        return y, x, float(v)


def bits(maske: int, n: int) -> np.ndarray:
    return np.array([(maske >> t) & 1 for t in range(n)], dtype=float)


@dataclass
class Loesung:
    v: float                      # kleinster Höchstgewinn des Gegners (obere Schranke am Ende)
    unten: float                  # bewiesene untere Schranke
    x: np.ndarray                 # Anteil je Plan
    plaene: list                  # je Plan ein Tupel der Deckungsmasken seiner Wege (ein Team: 1, zwei Teams: 2)
    matrix: np.ndarray            # Pläne x Halte: 1, wenn der Plan den Halt berührt
    verlauf: list                 # je Schritt (Zahl der Pläne, obere Schranke, beste untere Schranke)

    def anteile_je_halt(self) -> np.ndarray:
        """Anteil der Tage, an denen ein Halt berührt wird."""
        return mischen(self.x, self.matrix)


def mischen(x: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Summe_j x_j P_j, Zeile für Zeile aufaddiert (auf jedem Rechner gleich gerundet)."""
    summe = np.zeros(P.shape[1])
    for xj, zeile in zip(x, P):
        if xj:
            summe += xj * zeile
    return summe


def obere_schranke(g: np.ndarray, x: np.ndarray, P: np.ndarray) -> float:
    """Höchstgewinn des Gegners, wenn an jedem berührten Halt kontrolliert wird (aus der Mischung allein)."""
    return max(0.0, float(np.max(g - (g + C.STRAFE) * mischen(x, P))))


def anteile_auffuellen(x: np.ndarray) -> np.ndarray:
    x = np.where(x > 1e-12, x, 0.0)
    rest = 1.0 - math.fsum(x.tolist())
    if rest > 1e-12:
        x[0] += rest                     # mehr Kontrolle schadet nie
    return x / math.fsum(x.tolist())


def loese(g: np.ndarray, masken: np.ndarray, teams: int, max_plaene: int = 2000) -> Loesung:
    """Wege nachziehen: mit einem Plan anfangen und immer den Plan dazunehmen, der die Gewichte y am stärksten trifft."""
    n = len(g)
    gs = g + C.STRAFE

    def plan(idx):
        teile = tuple(int(masken[i]) for i in idx)
        vereinigt = 0
        for m in teile:
            vereinigt |= m
        return teile, vereinigt

    idx, _ = beste(masken, gs / n, teams)                  # Start: der Plan, der am meisten einsammelt
    teile, vereinigt = plan(idx)
    plaene, gesehen = [teile], {vereinigt}
    zeilen = [bits(vereinigt, n)]
    meister = Meister(g, zeilen[0])
    verlauf, unten = [], 0.0
    while True:
        meister.rechne()
        y, x, _ = meister.loesung()
        x = anteile_auffuellen(x)
        P = np.array(zeilen)
        oben = obere_schranke(g, x, P)
        neu = None
        if oben > LUECKE:
            summe = math.fsum(y.tolist())
            y = y / max(summe, 1.0)
            w = y * gs
            idx, _ = beste(masken, w, teams)
            neu = plan(idx)
            gedeckt = bits(neu[1], n)
            unten = max(unten, math.fsum((y * g).tolist()) - math.fsum((w * gedeckt).tolist()))
        verlauf.append((len(plaene), oben, min(unten, oben)))
        if oben - unten <= LUECKE:
            break
        if neu is None or neu[1] in gesehen or len(plaene) >= max_plaene:
            raise ArithmeticError(f"Schranken treffen sich nicht: oben {oben}, unten {unten}")
        gesehen.add(neu[1])
        plaene.append(neu[0])
        zeilen.append(bits(neu[1], n))
        meister.dazu(zeilen[-1])
    return Loesung(oben, min(unten, oben), x, plaene, P, verlauf)


@dataclass
class Festlegung:
    wert: float                   # Betreiberwert in Euro je Tag
    c: np.ndarray                 # Kontrollwahrscheinlichkeit je Halt
    ziel: int                     # angegriffener Halt; -1 = der Gegner verzichtet


def festlegung(g: np.ndarray, v: float) -> Festlegung:
    """Aus v allein: Kontrollwahrscheinlichkeiten, angegriffener Halt, Betreiberwert. Diese Werte sind eindeutig.

    Jeder Halt mit Gewinn ab v bringt dem Gegner gleich viel (nämlich v). Bei Gleichstand zählt die Wahl zugunsten des Betreibers, bei gleichem Wert
    für ihn der Halt mit der kleinsten Nummer. Ist v = 0, sind alle abgeschreckt und der Gegner verzichtet."""
    if v <= LUECKE:
        return Festlegung(0.0, g / (g + C.STRAFE), -1)
    c = np.maximum(0.0, (g - v) / (g + C.STRAFE))
    wert = np.where(g >= v - EPS, c * C.STRAFE - (1.0 - c) * (1.0 + C.FOLGE) * g, -np.inf)
    ziel = int(np.argmax(wert >= wert.max() - EPS))
    return Festlegung(float(wert[ziel]), c, ziel)
