"""Konstanten: Modellannahmen, Reglergrenzen, feste Netze, Presets und Farben."""

# --- Modell (Gewinne und Strafe sind erfunden) --------------------------------------------------------------------------------------------
ZEILEN, SPALTEN = 6, 8                       # Gitter der Halte
ANTEIL_ENTFERNT = 0.2                        # so wahrscheinlich wird eine Kante entfernt (das Netz bleibt zusammenhängend)
STRAFE = 10.0                                # Euro, die der Gegner zahlt und der Betreiber einnimmt, wenn kontrolliert wird
FOLGE = 0.5                                  # Folgeschaden: unkontrolliert verliert der Betreiber (1 + FOLGE) mal den Gewinn
GEWINN_MIN, GEWINN_MAX = 2.0, 10.0           # Gewinn je Halt, gleichverteilt

# --- Regler -------------------------------------------------------------------------------------------------------------------------------
LAENGE_MIN, LAENGE_MAX, DEFAULT_LAENGE = 8, 10, 10
TEAMS = (1, 2)
DEFAULT_TEAMS = 1
# Die 20 ersten Zufalls-Seeds (ab 0), bei denen jeder Halt höchstens 8 Schritte vom Depot entfernt liegt (test_netz_auswahl rechnet das nach).
NETZE = (1, 2, 3, 4, 6, 7, 8, 10, 12, 13, 14, 15, 16, 18, 19, 20, 22, 23, 24, 27)
DEFAULT_NETZ = 1

PRESETS = {
    "Ein Team": {"laenge": 10, "teams": 1, "netz": DEFAULT_NETZ},
    "Zwei Teams": {"laenge": 10, "teams": 2, "netz": DEFAULT_NETZ},
    "Kurze Streife": {"laenge": 8, "teams": 1, "netz": DEFAULT_NETZ},
}
PRESET_HELP = {
    "Ein Team": "Beispielnetz (Zufalls-Seed 1), Streife aus 10 Schritten, ein Kontrollteam.",
    "Zwei Teams": "Dasselbe Netz mit zwei Teams, die jeden Tag zwei Wege gleichzeitig laufen.",
    "Kurze Streife": "Dasselbe Netz, ein Team, nur 8 Schritte je Weg.",
}

# --- Farben -------------------------------------------------------------------------------------------------------------------------------
FARBE_KARTE = "#2F6B65"
FARBE_WEG = ("#d6762f", "#4c78a8")           # Weg von Team 1 und Team 2
FARBE_ANGRIFF = "#c0392b"
FARBE_DEPOT = "#d6a028"
FARBE_OBEN = "#d6762f"
FARBE_UNTEN = "#4c78a8"
