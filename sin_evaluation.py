"""Kennzahlen der aktuellen Einstellung, die vorgerechneten Tabellen und die Verdikte als reine Funktionen (Art, Text)."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np

import sin_constants as C
import sin_plan as P
import sin_wege as W
from sin_netz import Netz

ROOT = Path(__file__).resolve().parent
DATEI = ROOT / "data" / "tables.json"
# Dateien, von denen die vorgerechneten Zahlen abhängen: ändert sich eine, muss tools/sin_erzeugen.py neu laufen (test_vorgerechnet prüft das).
ERZEUGER = ("sin_netz.py", "sin_rng.py", "sin_wege.py", "sin_suche.py", "sin_plan.py", "sin_gierig.py", "tools/sin_erzeugen.py")


def erzeuger_hash() -> str:
    h = hashlib.sha256()
    for name in ERZEUGER:
        h.update(name.encode("utf-8"))
        h.update((ROOT / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def modell() -> dict:
    return {"gitter": [C.ZEILEN, C.SPALTEN], "entfernt": C.ANTEIL_ENTFERNT, "strafe": C.STRAFE, "folge": C.FOLGE, "gewinn": [C.GEWINN_MIN, C.GEWINN_MAX]}


def lade_tabellen() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


# --- Zahlen als Text ----------------------------------------------------------------------------------------------------------------------

def komma(x: float, stellen: int = 2) -> str:
    text = f"{x:.{stellen}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace(".", ",").replace("-", "−")


def euro(x: float, stellen: int = 2) -> str:
    return f"{komma(x, stellen)} Euro"


def tausender(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def mit_wegen(n: int) -> str:
    return "Mit 1 Weg" if n == 1 else f"Mit {n} Wegen"


def stehen_wege(n: int) -> str:
    return "stand 1 Weg" if n == 1 else f"standen {n} Wege"


# --- Die aktuelle Einstellung -------------------------------------------------------------------------------------------------------------

@dataclass
class Analyse:
    netz: Netz
    laenge: int
    teams: int
    loesung: P.Loesung
    fest: P.Festlegung
    besuch: np.ndarray            # je Halt: Anteil der Tage, an denen ihn der Mischplan berührt
    wegfolgen: int
    deckungen: int
    maximal: int
    n_wege: int                   # verschiedene Wege, die in der Rechnung stehen
    n_mischung: int               # Pläne mit Anteil über null
    haeufigste: list              # bis zu drei Pläne: (Anteil, [Weg je Team])
    erste: list                   # die ersten bis zu vier dazugenommenen Pläne: (Nummer, [Weg je Team])

    def kontrolliert_bei_besuch(self) -> np.ndarray:
        """Wahrscheinlichkeit, dass ein berührter Halt an diesem Tag auch kontrolliert wird (c geteilt durch den Besuchsanteil)."""
        aus = np.zeros(len(self.besuch))
        mit = self.besuch > 1e-12
        aus[mit] = np.minimum(1.0, self.fest.c[mit] / self.besuch[mit])
        return aus


def analyse(netz: Netz, aufz: W.Aufzaehlung, teams: int) -> Analyse:
    loesung = P.loese(netz.gewinn, aufz.maximal, teams)
    fest = P.festlegung(netz.gewinn, loesung.v)

    def wege(i):
        return [W.weg_zu(netz, aufz, m) for m in loesung.plaene[i]]

    mix = [i for i in range(len(loesung.plaene)) if loesung.x[i] > 1e-9]
    top = sorted(mix, key=lambda i: (-round(float(loesung.x[i]), 9), i))[:3]
    return Analyse(
        netz=netz, laenge=aufz.laenge, teams=teams, loesung=loesung, fest=fest, besuch=loesung.anteile_je_halt(),
        wegfolgen=W.wegfolgen(netz, aufz.laenge), deckungen=aufz.deckungen, maximal=len(aufz.maximal),
        n_wege=len({m for plan in loesung.plaene for m in plan}), n_mischung=len(mix),
        haeufigste=[(float(loesung.x[i]), wege(i)) for i in top],
        erste=[(i + 1, wege(i)) for i in range(1, min(5, len(loesung.plaene)))],
    )


# --- Vorgerechnete Tabellen ---------------------------------------------------------------------------------------------------------------

def vergleich(daten: dict, saat: int, laenge: int, teams: int) -> dict:
    return daten["laeufe"][f"{laenge}_{teams}"][str(saat)]


def zusammenfassung(daten: dict) -> list:
    """Je (Länge, Teams) über alle Netze: Verlust des besten von 24 gierigen Läufen (Betreiberwert exakt minus gierig)."""
    zeilen = []
    for teams in C.TEAMS:
        for laenge in range(C.LAENGE_MIN, C.LAENGE_MAX + 1):
            je = daten["laeufe"][f"{laenge}_{teams}"].values()
            verlust = [e["exakt"] - e["bester"] for e in je]
            zeilen.append({"laenge": laenge, "teams": teams, "netze": len(verlust), "median": median(verlust), "groesster": max(verlust),
                           "ueber": sum(v > 0.1 for v in verlust), "gleich": sum(v <= 0.01 for v in verlust)})
    return zeilen


# --- Verdikte -----------------------------------------------------------------------------------------------------------------------------

def verdict_loesung(v: float, n_wege: int) -> tuple:
    """Kernfrage: Ist der Plan fertig, und wie viele Wege standen dafür in der Rechnung?"""
    if v <= P.LUECKE:
        return "info", (f"**Alle sind abgeschreckt.** {mit_wegen(n_wege)} in der Rechnung wird jeder Halt oft genug kontrolliert: "
                        "Der Gegner kann nirgends etwas gewinnen, er verzichtet, und der Wert ist 0.")
    return "success", (f"**Fertig:** Obere und untere Schranke treffen sich bei {euro(v)} Gegnergewinn je Tag. Kein weiterer Weg kann den Plan verbessern. "
                       f"Dafür {stehen_wege(n_wege)} in der Rechnung.")


def verdict_verlauf(verlauf: list) -> tuple:
    """Wie laufen die Schranken zusammen? `verlauf`: je Schritt (Zahl der Pläne, obere, untere Schranke)."""
    if len(verlauf) == 1:
        return "info", "Hier ist schon der erste Plan der beste: Die Schranken treffen sich sofort."
    m, oben, unten = verlauf[(len(verlauf) - 1) // 2]
    ende = verlauf[-1][0]
    return "info", (f"Mit {m} {'Plan' if m == 1 else 'Plänen'}, also etwa zur Halbzeit der Rechnung, liegen die Schranken noch **{euro(oben - unten)}** auseinander. "
                    f"Zusammen fallen sie erst mit {ende} Plänen.")


def verdict_gierig(exakt: float, bester: float) -> tuple:
    """Verlust des besten gierigen Laufs in diesem Netz."""
    verlust = exakt - bester
    if verlust > 0.005:
        return "warning", (f"In diesem Netz verliert der beste von 24 gierigen Läufen **{euro(verlust)} je Tag** "
                           f"(Wert {komma(bester)} statt {komma(exakt)} Euro).")
    return "info", (f"In diesem Netz erreicht der beste von 24 gierigen Läufen den Wert der exakten Suche ({euro(exakt)} je Tag). "
                    "Ein einzelnes Netz besagt wenig; die Tabelle darunter zählt alle.")
