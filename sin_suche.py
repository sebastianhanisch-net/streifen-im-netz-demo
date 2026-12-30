"""Der nächste Weg: Welcher Weg (oder welches Paar von Wegen) deckt das größte Gewicht?

Die Gewichte werden auf ganze Zahlen gerundet (Auflösung 1e-12) und nur mit Ganzzahlen addiert. So sind die Summen exakt, Gleichstände sind echte
Gleichstände, und es gilt eine feste Regel: die erste Deckung in der Folge „größte zuerst, dann Wert der Maske“. Damit ist das Ergebnis auf jedem
Rechner dasselbe. Ein Team: das Maximum über alle maximalen Deckungen. Zwei Teams: das Maximum über alle Paare, mit Abschneiden, weil ein Paar
höchstens so viel deckt wie seine beiden Wege zusammen."""

import numpy as np

SKALA = 10 ** 12
_BLOCK = 12
_MASKE = np.uint64((1 << _BLOCK) - 1)


def ganzzahlig(w: np.ndarray) -> np.ndarray:
    """Gewichte als ganze Zahlen (Auflösung 1e-12); Rundungsfehler je Deckung unter 1e-10."""
    return np.rint(np.asarray(w, dtype=float) * SKALA).astype(np.int64)


def tabellen(w_ganz: np.ndarray) -> list:
    """Nachschlagetabellen: Gewicht einer Maske = Summe der Werte je 12-Bit-Block."""
    n = len(w_ganz)
    out = []
    for start in range(0, n, _BLOCK):
        t = np.zeros(1, dtype=np.int64)
        for j in range(start, start + _BLOCK):
            t = np.concatenate([t, t + (w_ganz[j] if j < n else 0)])
        out.append(t)
    return out


def gewicht(tab: list, masken: np.ndarray) -> np.ndarray:
    summe = tab[0][(masken & _MASKE).astype(np.int64)]
    for i in range(1, len(tab)):
        summe = summe + tab[i][((masken >> np.uint64(_BLOCK * i)) & _MASKE).astype(np.int64)]
    return summe


def beste_eine(masken: np.ndarray, w_ganz: np.ndarray):
    """((Index,), Gewicht): die erste Deckung mit dem größten Gewicht."""
    werte = gewicht(tabellen(w_ganz), masken)
    i = int(np.argmax(werte))
    return (i,), int(werte[i])


def beste_zwei(masken: np.ndarray, w_ganz: np.ndarray):
    """((i, j), Gewicht der Vereinigung): exaktes Maximum über alle Paare. Abbruch, sobald w(a) + max w(b) nicht mehr über dem Besten liegt."""
    tab = tabellen(w_ganz)
    werte = gewicht(tab, masken)
    ordnung = np.argsort(-werte, kind="stable")
    m, v = masken[ordnung], werte[ordnung]
    best, paar = int(v[0]), (0, 0)
    for i in range(len(v) - 1):
        # nur b mit w(b) > best - w(a); v ist fallend, darum ist das ein Anfangsstück
        ende = int(np.searchsorted(-v, int(v[i]) - best, side="left"))
        if ende <= i + 1:
            break
        u = gewicht(tab, m[i] | m[i + 1: ende])
        t = int(np.argmax(u))
        if int(u[t]) > best:
            best, paar = int(u[t]), (i, i + 1 + t)
    return (int(ordnung[paar[0]]), int(ordnung[paar[1]])), best


def beste(masken: np.ndarray, w: np.ndarray, teams: int):
    """Bester Einsatzplan für die Gewichte `w` (Kommazahlen): ((Indizes), Gewicht als Kommazahl)."""
    if teams not in (1, 2):
        raise ValueError("die Suche ist nur für ein oder zwei Teams gebaut")
    idx, wert = (beste_eine if teams == 1 else beste_zwei)(masken, ganzzahlig(w))
    return idx, wert / SKALA
