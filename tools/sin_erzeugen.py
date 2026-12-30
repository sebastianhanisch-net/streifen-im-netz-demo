"""Rechnet alles vor, was die App nicht live rechnet, und schreibt data/tables.json.

Je Netz (20 feste Zufalls-Seeds), Länge 8 bis 10 und ein oder zwei Teams: der exakte Wert, der beste von 24 gierigen Läufen, der erste dieser
Läufe und (bei zwei Teams) "Team nach Team exakt". Dazu eine Mischung aus nur 8 Wegen für das Beispielnetz (gemischt-ganzzahliges Programm,
braucht scipy aus requirements-dev.txt und dauert einige Minuten).

Aufruf: python tools/sin_erzeugen.py            (alles)
        python tools/sin_erzeugen.py --ohne-acht   (die 8 Wege aus der vorhandenen Datei behalten)
"""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import sin_constants as C  # noqa: E402
import sin_evaluation as ev  # noqa: E402
import sin_gierig as G  # noqa: E402
import sin_netz as N  # noqa: E402
import sin_plan as P  # noqa: E402
import sin_wege as W  # noqa: E402


def laeufe_alle():
    out = {}
    start = time.perf_counter()
    for laenge in range(C.LAENGE_MIN, C.LAENGE_MAX + 1):
        for teams in C.TEAMS:
            je = {}
            for saat in C.NETZE:
                netz = N.erzeuge(saat)
                aufz = W.aufzaehlen(netz, laenge)
                loesung = P.loese(netz.gewinn, aufz.maximal, teams)
                werte = G.laeufe(netz, saat, laenge, teams)
                eintrag = {"exakt": P.festlegung(netz.gewinn, loesung.v).wert, "bester": max(werte), "erster": werte[0]}
                if teams == 2:
                    eintrag["nacheinander"] = G.nacheinander(netz, aufz.maximal)
                je[str(saat)] = eintrag
            out[f"{laenge}_{teams}"] = je
            print(f"Länge {laenge}, Teams {teams} fertig nach {time.perf_counter() - start:.0f} s", flush=True)
    return out


def acht_wege():
    """Kleinste Zahl von Wegen, deren Mischung am Beispielnetz (Länge 10, ein Team) den besten Wert erreicht; min. Zahl laut MILP-Status."""
    from scipy.optimize import Bounds, LinearConstraint, milp

    netz = N.erzeuge(C.DEFAULT_NETZ)
    aufz = W.aufzaehlen(netz, C.DEFAULT_LAENGE)
    v = P.loese(netz.gewinn, aufz.maximal, 1).v
    c = P.festlegung(netz.gewinn, v).c
    M = np.array([P.bits(int(m), netz.n) for m in aufz.maximal])
    m, n = M.shape
    ziel = np.r_[np.zeros(m), np.ones(m)]
    bed = [LinearConstraint(np.hstack([M.T, np.zeros((n, m))]), c - 1e-9, np.inf),
           LinearConstraint(np.hstack([np.eye(m), -np.eye(m)]), -np.inf, 0.0),
           LinearConstraint(np.r_[np.ones(m), np.zeros(m)][None, :], 1.0, 1.0)]
    erg = milp(ziel, integrality=np.r_[np.zeros(m), np.ones(m)], bounds=Bounds(0, 1), constraints=bed, options={"time_limit": 400.0})
    wahl = np.nonzero(erg.x[m:] > 0.5)[0]
    print(f"MILP: {len(wahl)} Wege, Status {erg.status}", flush=True)
    return {"masken": [int(aufz.maximal[i]) for i in wahl], "bewiesen_kleinste_zahl": bool(erg.status == 0)}


def main():
    alt = ev.DATEI.exists() and "--ohne-acht" in sys.argv
    acht = json.loads(ev.DATEI.read_text(encoding="utf-8"))["acht_wege"] if alt else None
    daten = {"erzeuger": ev.erzeuger_hash(), "netze": list(C.NETZE), "modell": ev.modell(), "laeufe": laeufe_alle()}
    daten["acht_wege"] = acht if acht is not None else acht_wege()
    ev.DATEI.parent.mkdir(exist_ok=True)
    ev.DATEI.write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", ev.DATEI)


if __name__ == "__main__":
    main()
