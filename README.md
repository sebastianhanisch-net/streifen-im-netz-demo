# Streifen im Netz – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-streifen-im-netz-demo.streamlit.app/)**

Kontrollteams starten an einem **Depot** und laufen Wege durch ein Netz von Halten. Ein **Gegner** sucht sich einen Halt aus oder **verzichtet**; er kennt die
Kontrollwahrscheinlichkeiten, aber nicht die heutige Ziehung. **Wie findet man den besten Einsatzplan, ohne jeden Weg in die Rechnung zu nehmen?**
Teil der Demo-Reihe „Kontrollen gegen Beobachter“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“
(Repository: `github.com/sebastianhanisch-net/streifen-im-netz-demo`). Netz, Gewinne und Strafe sind erfunden.

## Warum dieses Problem

Schon ein kleines Netz hat sehr viele Wege: im Beispielnetz 357.213 Wegfolgen aus 10 Schritten (über die 20 festen Netze und die Längen 8 bis 10 sind es 7.496 bis 357.213).
Mit einem Team ginge in diesem kleinen Netz auch ein Programm über alle 3.327 maximalen Mengen berührter Halte (ein Test rechnet es so nach); mit zwei Teams wären es schon rund 5,5 Millionen Paare.
**Wege nachziehen** (Spaltenerzeugung) kommt mit wenigen Wegen aus und liefert den Beweis mit, dass kein weiterer Weg den Plan verbessert.

## Modell

- **Netz:** Gitter 6 × 8, jede Kante wird mit 20 % entfernt (das Netz bleibt zusammenhängend), Depot in der Mitte, 47 Halte; 20 feste Netze, in denen jeder Halt höchstens 8 Schritte vom Depot liegt. Das Beispielnetz hat 70 Kanten, alle Halte liegen in höchstens 7 Schritten, die Gewinne zwischen 2,21 und 9,54 Euro. Zufallszahlen aus SplitMix64 mit festem Zufalls-Seed.
- **Weg:** genau L Schritte ab Depot. Er darf Kanten mehrfach gehen, sofort umkehren und muss nicht zurück.
- **Kontrolle:** Ein Team darf an einem berührten Halt kontrollieren, muss aber nicht. Doppelt kontrollieren bringt nichts.
- **Gegner:** wählt einen Halt t oder verzichtet. Wird er kontrolliert, zahlt er 10 Euro, sonst gewinnt er g<sub>t</sub> (2 bis 10 Euro). Verzicht ist 0.
- **Betreiber:** bei Kontrolle +10 Euro, sonst −1,5 g<sub>t</sub> (Folgeschaden 0,5). Bei Gleichstand wählt der Gegner zugunsten des Betreibers.

## Methodik

1. **Vorbereiten:** Alle Wege werden zu den Mengen der berührten Halte zusammengefasst (Schritt für Schritt über die Zustände „Menge, Knoten“); es bleiben die Mengen, die in keiner anderen enthalten sind.
   Im Beispielnetz bei Länge 10: 26.453 verschiedene Mengen, davon 3.327 maximale.
2. **Wege nachziehen:** ein kleines lineares Programm über die bisher gefundenen Pläne (kleinster Höchstgewinn v des Gegners), dann die exakte Suche nach dem Weg (bei zwei Teams nach dem Paar von Wegen) mit dem größten Gewicht.
   Aus den Gewichten folgt eine untere Schranke; trifft sie die obere, ist v bewiesen.
3. **Formel:** Weil berührte Halte ausgelassen werden dürfen, ist c<sub>t</sub> = max(0, (g<sub>t</sub> − v)/(g<sub>t</sub> + 10)). Kurz: Bei jeder Festlegung holt der Gegner höchstens u ≥ v; am angegriffenen Halt ist dann
   c<sub>t</sub> = (g<sub>t</sub> − u)/(g<sub>t</sub> + 10) höchstens so groß wie bei v, der Betreiber steht mit größerem c<sub>t</sub> besser, und genau dieses c ist bei u = v herstellbar.

Das Programm wird mit einem eigenen kleinen Simplex-Verfahren gelöst, das nur elementweise rechnet und eine feste Regel bei Gleichständen hat; die Suche rechnet mit ganzen Zahlen. Welche der gleich guten Mischungen erscheint,
hängt so nicht an einer Bibliothek. Ob sie richtig ist, entscheiden die beiden Schranken, nicht das Simplex-Verfahren. Ein „Doppelorakel“ ist das nur zur Hälfte, weil die beste Antwort
des Gegners bloß das Maximum über die Halte ist.

## Befunde (gemessen, keine Behauptungen)

**Wert je Tag für den Betreiber im Beispielnetz (Zufalls-Seed 1), in Euro:**

| Länge | ein Team | zwei Teams |
|---|---|---|
| 8 | −7,41 | −2,80 |
| 9 | −7,41 | −2,23 |
| 10 | −6,34 | −1,63 |

- Bei Länge 10 und einem Team holt der Gegner höchstens 4,21 Euro und greift Halt 15 an (Gewinn 4,26 Euro, der kleinste lohnende). An 16 der 47 Halte ist in der gezeigten Festlegung die Kontrollwahrscheinlichkeit 0: Ihr Gewinn liegt unter den 4,21 Euro, eine Kontrolle ist dort nicht nötig.
- Im Beispielnetz gilt: Der Schritt von Länge 8 auf 9 ändert mit einem Team nichts; in den anderen 19 Netzen steigt der Wert.
- Ein längerer Weg oder ein zweites Team macht den Wert nicht schlechter, weil jeder alte Plan möglich bleibt.
- Im Beispielnetz stehen bei Länge 10 rund 20 Wege (ein Team) bzw. rund 40 Wege (zwei Teams) in der Rechnung, von 357.213 Wegfolgen. Diese Zahlen hängen am Rechenverfahren.
- Die Schranken laufen nicht gleichmäßig zusammen: Im Beispielnetz (Länge 10, ein Team) ist auch nach der Hälfte der Schritte die untere Schranke noch 0.
- **Ein Besuch ist noch keine Kontrolle:** In der gezeigten Mischung (Länge 10, ein Team) ist an mehr als der Hälfte der Halte der Anteil der Tage mit Besuch größer als der Anteil mit Kontrolle.
- Die Wege der Mischung und ihre Zahl sind nicht eindeutig. Es gibt eine Mischung aus nur 8 Wegen mit demselben Wert; dass 7 nicht reichen, meldete ein gemischt-ganzzahliges Programm beim Vorrechnen (Messung, nicht im Test).
- Bei Länge 10 und zwei Teams sind in einem der 20 Netze alle abgeschreckt (Wert 0), bei Länge 8 und 9 in keinem.
- Zwei Teams: Die gemeinsame Suche war für die Zahl in diesen Netzen nicht nötig. „Team nach Team, je exakt“ verlor in 0 von 60 Fällen (20 Netze, Längen 8 bis 10) mehr als 0,01 Euro. Die gemeinsame Suche liefert aber den Beweis (untere Schranke).

### Gierige Suche

Statt der exakten Suche baut eine gierige Regel den nächsten Weg (zum Halt mit dem größten Gewicht je Entfernung, oder Schritt für Schritt zum Nachbarn mit dem größten neuen Gewicht), je 12 Reihenfolgen bei Gleichstand,
zusammen 24 Läufe; gewertet wird der beste. Verlust = exakter Wert minus Wert des besten Laufs (Euro je Tag, vorgerechnet):

| Teams | Länge | Verlust im Median | größter Verlust | Verlust über 0,10 Euro | Verlust bis 0,01 Euro |
|---|---|---|---|---|---|
| 1 | 8 | 0,24 | 0,81 | 12 von 20 | 3 von 20 |
| 1 | 9 | 0,22 | 0,94 | 12 von 20 | 3 von 20 |
| 1 | 10 | 0,24 | 0,85 | 14 von 20 | 2 von 20 |
| 2 | 8 | 0,24 | 0,74 | 16 von 20 | 1 von 20 |
| 2 | 9 | 0,33 | 0,52 | 20 von 20 | 0 von 20 |
| 2 | 10 | 0,42 | 1,35 | 19 von 20 | 0 von 20 |

Je nach Länge und Zahl der Teams verliert der beste gierige Lauf also in 12 bis 20 von 20 Netzen mehr als 0,10 Euro. Am einzelnen Netz sagt das wenig: Im Beispielnetz mit einem Team findet der beste Lauf bei Länge 9 und 10 den besten Wert (bei Länge 8 fehlen 0,05 Euro). Gezeigt ist das nur für diese beiden Regeln;
eine bessere Näherungssuche könnte näher kommen.

## Ehrliche Grenzen

- Die Abkürzung über die Gewinne des Gegners gilt nur, weil berührte Halte ausgelassen werden dürfen. Muss kontrolliert werden, was berührt wird, braucht es je angegriffenem Halt eine eigene Rechnung.
- Sofortiges Umkehren gehört zum Modell: Ohne gibt es im Beispielnetz (Länge 10, ein Team) 9.886 statt 357.213 Wegfolgen, und der Wert fällt von −6,34 auf −9,40 Euro.
- Die exakte Suche zählt alle berührten Mengen auf und wächst mit der Länge stark: 26.453 bei Länge 10, 122.313 bei Länge 12. Für große Netze braucht man andere Suchverfahren; das zeigt die Demo nicht.
- Höchstens zwei Teams; kein Takt, keine Dienstzeit, kein Umsteigen, kein Rückweg zum Depot.
- Der Gegner kennt die Wahrscheinlichkeiten genau und wählt höchstens einen Halt. Gewinne, Strafe und Folgeschaden sind erfunden.

## Literatur

Gelesen wurden die genannten Teile.

- D. Korzhyk, Z. Yin, C. Kiekintveld, V. Conitzer, M. Tambe: *Stackelberg vs. Nash in Security Games*, JAIR 41, 2011 (Theorem 3.8: In Sicherheitsspielen, in denen Teilmengen eines Plans wieder Pläne sind, hält jede beste Festlegung auch den höchsten Gewinn des Gegners am kleinsten; dort ohne Verzicht).
- M. Jain, D. Korzhyk, O. Vaněk, V. Conitzer, M. Pěchouček, M. Tambe: *A Double Oracle Algorithm for Zero-Sum Security Games on Graphs*, AAMAS 2011 (Nullsumme, Kontrollpunkte auf Kanten, der Gegner wählt Wege).

## Tests

122 Tests. Die Handrechnung an einem Netz mit vier Halten (`test_algorithm.py`), ein zweiter Rechenweg je Kern (`test_oracle_streifen_im_netz.py`: Rekursion über alle Wege, Vollrechnung je angegriffenem Halt mit HiGHS,
gemischt-ganzzahliges Programm für die Suche), die Zahlen dieser README (`test_claims.py`), Verdikte, Randfälle, Presets, AppTest, Layout, Footer, Laufzeit-Importe und `modul_frisch`.
Nur Messung, nicht im Test: dass 7 Wege nicht reichen, und die Rechenzeit (auf einem Entwicklungsrechner bei Länge 10 und zwei Teams über die 20 Netze höchstens rund 1 Sekunde).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `sin_netz.py`, `sin_rng.py` | Netz und Zufall (SplitMix64) |
| `sin_wege.py` | berührte Mengen aller Wege, Rekonstruktion eines Weges |
| `sin_suche.py` | bester Weg bzw. bestes Paar von Wegen |
| `sin_plan.py` | Simplex, Wege nachziehen, Formel für die Kontrollwahrscheinlichkeiten |
| `sin_gierig.py`, `tools/sin_erzeugen.py`, `data/tables.json` | gierige Vergleichssuche und vorgerechnete Ergebnisse |
| `sin_evaluation.py`, `sin_visualization.py`, `sin_pdf_export.py` | Kennzahlen und Verdikte, Abbildungen, PDF |
| `sin_constants.py`, `sin_presets.py`, `sin_layout.py`, `modul_frisch.py` | Regler, Presets und Permalink, fester Kopf, Neuladen nach Updates |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit- und Testbibliotheken |
| `.streamlit/config.toml`, `.github/workflows/tests.yml`, `.gitignore` | Einstellungen und CI |

Die vorgerechneten Zahlen erzeugt `python tools/sin_erzeugen.py` neu (braucht die Testbibliotheken, einige Minuten). Ein Prüfwert über die Rechenmodule verhindert, dass eine veraltete Datei unbemerkt bleibt.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 17832
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
