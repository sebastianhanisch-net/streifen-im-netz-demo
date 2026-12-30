"""Alle Wege aus L Schritten ab Depot, zusammengefasst nach ihrer Deckung (welche Halte sie berühren).

Ein Weg darf Kanten mehrfach gehen, sofort umkehren und muss nicht zum Depot zurück. Für die Rechnung zählt nur, welche Halte er berührt; das wird als
64-Bit-Maske gespeichert. Aufgezählt wird Schritt für Schritt über die verschiedenen Zustände (Maske, Knoten), nicht über die einzelnen Wegfolgen.
Am Ende bleiben die Deckungen, die in keiner anderen enthalten sind (die „maximalen“): Wer nur eine Teilmenge davon braucht, lässt Halte aus."""

from dataclasses import dataclass

import numpy as np

from sin_netz import Netz

MAX_HALTE = 57   # 6 Bit für den Knoten, 57 für die Maske in 64 Bit; 1 Halt Reserve


@dataclass
class Aufzaehlung:
    laenge: int
    ebenen: list                 # je Schritt die sortierten Schlüssel (Maske << 6) | Knoten, für die Rekonstruktion eines Weges
    deckungen: int               # Zahl der verschiedenen Deckungen eines Weges
    maximal: np.ndarray          # die maximalen Deckungen (uint64), größte zuerst


def wegfolgen(netz: Netz, laenge: int) -> int:
    """Zahl aller Wegfolgen aus `laenge` Schritten ab Depot (mit Hin und Her)."""
    zahl = [0] * len(netz.nachbarn)
    zahl[netz.depot] = 1
    for _ in range(laenge):
        neu = [0] * len(netz.nachbarn)
        for v, c in enumerate(zahl):
            if c:
                for w in netz.nachbarn[v]:
                    neu[w] += c
        zahl = neu
    return sum(zahl)


def _ebenen(netz: Netz, laenge: int) -> list:
    N = netz.n + 1
    if netz.n > MAX_HALTE:
        raise ValueError(f"höchstens {MAX_HALTE} Halte, das Netz hat {netz.n}")
    grad = max(len(x) for x in netz.nachbarn)
    nb = np.full((N, grad), -1, dtype=np.int64)
    for v, liste in enumerate(netz.nachbarn):
        nb[v, : len(liste)] = liste
    bit = np.zeros(N, dtype=np.uint64)
    bit[: netz.n] = np.uint64(1) << np.arange(netz.n, dtype=np.uint64)
    ebenen = [np.array([netz.depot], dtype=np.uint64)]     # Maske 0 (das Depot zählt nicht), Knoten Depot
    for _ in range(laenge):
        knoten = (ebenen[-1] & np.uint64(63)).astype(np.int64)
        maske = ebenen[-1] >> np.uint64(6)
        ziel = nb[knoten]
        gut = ziel >= 0
        z = ziel[gut]
        m = np.repeat(maske, gut.sum(axis=1)) | bit[z]
        ebenen.append(np.unique((m << np.uint64(6)) | z.astype(np.uint64)))
    return ebenen


def groesse(masken: np.ndarray) -> np.ndarray:
    """Zahl der Halte je Maske."""
    anzahl = np.zeros(len(masken), dtype=np.int64)
    x = masken.copy()
    while x.any():
        anzahl += (x & np.uint64(1)).astype(np.int64)
        x >>= np.uint64(1)
    return anzahl


def maximale(masken: np.ndarray, block: int = 1500) -> np.ndarray:
    """Nur Deckungen, die in keiner anderen enthalten sind; absteigend nach Größe, dann aufsteigend nach dem Wert der Maske."""
    masken = np.unique(masken)
    g = groesse(masken)
    behalten = np.empty(0, dtype=np.uint64)
    for stufe in sorted(set(g.tolist()), reverse=True):
        neu = masken[g == stufe]                   # gleich große Masken können sich nicht enthalten
        if len(behalten):
            bleibt = np.ones(len(neu), dtype=bool)
            for i in range(0, len(neu), block):
                teil = neu[i: i + block][:, None]
                bleibt[i: i + block] = ~((behalten[None, :] & teil) == teil).any(axis=1)
            neu = neu[bleibt]
        behalten = np.concatenate([behalten, neu])
    return behalten


def aufzaehlen(netz: Netz, laenge: int) -> Aufzaehlung:
    ebenen = _ebenen(netz, laenge)
    alle = np.unique(ebenen[-1] >> np.uint64(6))
    return Aufzaehlung(laenge, ebenen, len(alle), maximale(alle))


def _enthalten(ebene: np.ndarray, schluessel: int) -> bool:
    i = int(np.searchsorted(ebene, np.uint64(schluessel)))
    return i < len(ebene) and int(ebene[i]) == schluessel


def weg_zu(netz: Netz, aufz: Aufzaehlung, maske: int) -> list:
    """Ein Weg (Liste von Knoten, erster = Depot) mit genau der Deckung `maske`. Feste Regel: am Ende und bei jedem Schritt zurück die kleinste Nummer."""
    maske = int(maske)
    ende = [v for v in range(netz.n + 1) if _enthalten(aufz.ebenen[-1], (maske << 6) | v)]
    if not ende:
        raise ValueError("zu dieser Deckung gibt es keinen Weg")
    v = ende[0]
    weg = [v]
    for schritt in range(aufz.laenge, 0, -1):
        vorher = aufz.ebenen[schritt - 1]
        bit = (1 << v) if v < netz.n else 0
        for u in netz.nachbarn[v]:
            treffer = None
            for m in (maske, maske & ~bit):     # v war vorher schon berührt, oder v wird erst jetzt berührt
                if _enthalten(vorher, (m << 6) | u):
                    treffer = m
                    break
            if treffer is not None:
                v, maske = u, treffer
                weg.append(u)
                break
        else:
            raise AssertionError("Rekonstruktion des Weges gescheitert")
    return weg[::-1]


def deckung(netz: Netz, weg: list) -> int:
    """Maske der Halte, die ein Weg berührt (das Depot zählt nicht)."""
    m = 0
    for v in weg:
        if v != netz.depot:
            m |= 1 << v
    return m


def ist_weg(netz: Netz, weg: list, laenge: int) -> bool:
    """Unabhängiger Prüfer: beginnt am Depot, hat `laenge` Schritte, jeder Schritt entlang einer Kante."""
    return len(weg) == laenge + 1 and weg[0] == netz.depot and all(b in netz.nachbarn[a] for a, b in zip(weg, weg[1:]))
