"""Streifen im Netz - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Kontrollteams starten an einem Depot und laufen Wege durch ein Netz von Halten; ein Gegner kennt die Kontrollwahrscheinlichkeiten und sucht sich
einen Halt aus. Gesucht ist der beste Mischplan, ohne jeden Weg in die Rechnung zu nehmen: Wege nachziehen (Spaltenerzeugung). Der Plan wird live
gerechnet, die gierige Vergleichssuche ist vorgerechnet (data/tables.json, Neuberechnung: python tools/sin_erzeugen.py).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import sin_constants as C
import sin_evaluation as ev
import sin_netz as N
import sin_wege as W
from sin_layout import dunkles_design, kopf_css
from sin_pdf_export import bericht
from sin_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    naechstes_netz,
    sidebar_presets,
    sync_query_params,
)
from sin_visualization import figur_schranken, karte, weg_karte

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Streifen im Netz – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False, max_entries=24)
def _netz(saat):
    return N.erzeuge(saat)


@st.cache_resource(show_spinner=False, max_entries=8)
def _aufzaehlung(saat, laenge):
    return W.aufzaehlen(_netz(saat), laenge)


@st.cache_data(show_spinner="Der beste Plan wird gerechnet …", max_entries=60)
def _analyse(saat, laenge, teams):
    return ev.analyse(_netz(saat), _aufzaehlung(saat, laenge), teams)


@st.cache_data(show_spinner=False)
def _tabellen():
    return ev.lade_tabellen()


def halte_folge(netz, weg):
    return " - ".join("D" if v == netz.depot else str(v + 1) for v in weg)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in sin_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🗺️ Streifen im Netz")
st.markdown(
    f"""
Ein **Gegner** (etwa jemand ohne Fahrkarte) sucht sich jeden Tag einen **Halt** aus oder **verzichtet**; wird er dort kontrolliert, zahlt er
{C.STRAFE:.0f} Euro, sonst gewinnt er den Betrag des Halts. Der **Betreiber** schickt Kontrollteams vom **Depot** auf Wege durch das Netz und würfelt jeden Tag
neu; der Gegner kennt die **Kontrollwahrscheinlichkeiten**, aber nicht die heutige Ziehung. Gesucht ist der beste **Einsatzplan**, also welche Wege an welchem
Anteil der Tage gelaufen werden, doch es gibt je nach Netz und Länge Tausende bis Hunderttausende möglicher Wegfolgen. **Wie findet man den besten Plan, ohne jeden Weg in die Rechnung zu nehmen?**

Weiter unten: die **häufigsten Einsatzpläne**, die **Kernfrage**, zwei Versuche (**Schritt für Schritt** und **gierige Suche**), **Wo die Annahmen enden**
und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Wege nachziehen (Spaltenerzeugung)", expanded=True):
    st.markdown(
        """
1. **Anfangen** mit einem einzigen Einsatzplan (je Team ein Weg).
2. **Nur mit den Plänen rechnen, die schon da sind:** Welche Mischung hält den höchsten Gewinn des Gegners am kleinsten? Das ist die **obere Schranke**.
   Die Rechnung gibt dabei jedem Halt ein **Gewicht**: wie sehr der Plan dort nachgibt.
3. **Den nächsten Weg suchen,** der das meiste Gewicht einsammelt, und dazunehmen. Dafür werden die berührten Halte aller Wege **einmal aufgezählt**;
   nur die Rechnung mit den Anteilen bleibt klein.
4. **Fertig, wenn die Schranken gleich sind:** Aus den Gewichten und dem besten Weg folgt eine **untere Schranke**, die für jede Mischung aus beliebigen Wegen
   gilt. Trifft sie die obere, kann kein weiterer Weg den Plan verbessern.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    laenge = st.slider("Länge der Streife (Schritte)", C.LAENGE_MIN, C.LAENGE_MAX, key="laenge_slider",
                       help="So viele Schritte läuft ein Team je Tag. Es darf Kanten mehrfach gehen, sofort umkehren und muss nicht zum Depot zurück.")
    teams = st.radio("Teams", list(C.TEAMS), horizontal=True, key="teams_radio", help="Zwei Teams laufen am selben Tag zwei Wege; doppelt kontrollieren bringt nichts.")
    saat = st.session_state["netz_wahl"]
    st.markdown(f"**Netz {C.NETZE.index(saat) + 1} von {len(C.NETZE)}** (Zufalls-Seed {saat})")
    st.button("🎲 Anderes Netz", width="stretch", on_click=naechstes_netz, key="netz_knopf",
              help="Das nächste von 20 festen Netzen; in jedem sind alle Halte höchstens 8 Schritte vom Depot entfernt.")

laenge, teams, saat = int(laenge), int(teams), int(saat)
sync_query_params({"laenge_slider": laenge, "teams_radio": teams, "netz_wahl": saat})

a = _analyse(saat, laenge, teams)
netz, fest, loesung = a.netz, a.fest, a.loesung
n_halte = netz.n

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3 = st.columns(3)
m1.metric("Wert für den Betreiber je Tag", ev.euro(fest.wert),
          help="Erwartete Einnahme durch die Strafe minus Schaden. Schaden heißt: Gewinn des Gegners mal 1,5. Negativ = Verlust.")
m2.metric("Gegner holt höchstens", ev.euro(loesung.v), help="Der kleinste Höchstgewinn je Tag, den irgendeine Mischung von Wegen erreicht (0: er verzichtet).")
m3.metric("Wege in der Rechnung", f"{a.n_wege}",
          help="Verschiedene Wege in den Plänen der kleinen Rechnung.")
m3.caption(f"von {ev.tausender(a.wegfolgen)} Wegfolgen dieser Länge (mit Hin und Her)")
st.plotly_chart(karte(netz, fest.c, fest.ziel), width="stretch", key="bild_karte")
if fest.ziel >= 0:
    st.caption(
        f"Größe der Halte: Gewinn. Farbe: wie oft dort kontrolliert wird. D: Depot. Jeder Halt mit Gewinn ab {ev.euro(loesung.v)} bringt dem Gegner gleich viel; "
        f"bei Gleichstand zählt die Wahl zugunsten des Betreibers, das ist der Halt mit dem kleinsten Gewinn darunter (Halt {fest.ziel + 1}, {ev.euro(netz.gewinn[fest.ziel])}). "
        "Halte mit kleinerem Gewinn werden gar nicht kontrolliert."
    )
else:
    st.caption("Größe der Halte: Gewinn. Farbe: die kleinste Kontrollwahrscheinlichkeit, die abschreckt. D: Depot. Kein Angriff: Der Gegner verzichtet.")
pdf_bereich = st.container()

# --- Häufigste Pläne -------------------------------------------------------------------------------------------------------------------------

st.markdown("### Die häufigsten Einsatzpläne")
anteil_bei_besuch = a.kontrolliert_bei_besuch()
spalten = st.columns(3)
for i, (spalte, (anteil, wege)) in enumerate(zip(spalten, a.haeufigste)):
    with spalte:
        st.markdown(f"**An {ev.komma(100 * anteil, 1)} % der Tage**")
        st.plotly_chart(weg_karte(netz, wege, anteil_bei_besuch, fest.ziel), width="stretch", key=f"bild_plan_{i}")
st.markdown(
    "**Ein Besuch ist noch keine Kontrolle.** ● bei jedem Besuch kontrolliert, ◎ nur an einem Teil der Besuchstage (ausgewürfelt), ○ nur vorbeigegangen. "
    "Die Kontrollwahrscheinlichkeit eines Halts ist der Anteil der Tage mit Besuch mal dieser Teil."
)
st.caption(
    f"Gezeigt {'ist der häufigste' if len(a.haeufigste) == 1 else f'sind die {len(a.haeufigste)} häufigsten'} von {a.n_mischung} Plänen mit Anteil über null. "
    "Welche Wege in der Mischung stehen und wie viele es sind, ist nicht eindeutig: Andere Mischungen erreichen denselben Wert. Die App wählt nach einer festen Regel. "
    + ("Die zweite Linie (gepunktet) ist das zweite Team." if teams == 2 else "")
)

st.markdown("---")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie findet man den besten Plan, ohne jeden Weg in die Rechnung zu nehmen?")
verdikt = ev.verdict_loesung(loesung.v, a.n_wege)
getattr(st, verdikt[0])(verdikt[1])
st.markdown(
    f"Unbetrachtet bleibt dabei kein Weg: Die Suche nach dem nächsten Weg geht von allen **{ev.tausender(a.wegfolgen)}** Wegfolgen aus. Sie berühren "
    f"**{ev.tausender(a.deckungen)}** verschiedene Mengen von Halten, davon sind **{ev.tausender(a.maximal)}** in keiner anderen enthalten. "
    "Nur mit diesen muss die Suche vergleichen, und nur die gefundenen Wege kommen in die Rechnung. "
    + (f"Mit zwei Teams wären es {ev.tausender(a.maximal * (a.maximal + 1) // 2)} Paare solcher Mengen; alle zusammen in ein Programm zu schreiben wäre groß."
       if teams == 2 else "Mit einem Team ginge in diesem kleinen Netz auch ein Programm über alle diese Mengen; der Abstand wächst mit dem zweiten Team (Paare) und mit größeren Netzen.")
)

st.markdown("---")

# --- Versuche ------------------------------------------------------------------------------------------------------------------------------

reiter_schritte, reiter_gierig = st.tabs(["🔬 Schritt für Schritt", "🔬 Gierige Suche"])

with reiter_schritte:
    st.subheader("Wie die Schranken zusammenfinden")
    st.plotly_chart(figur_schranken(loesung.verlauf, teams), width="stretch", key="bild_schranken")
    art, text = ev.verdict_verlauf(loesung.verlauf)
    getattr(st, art)(text)
    if a.erste:
        st.markdown(f"**Die ersten {len(a.erste)} dazugenommenen Pläne**" if len(a.erste) > 1 else "**Der dazugenommene Plan**")
        spalten = st.columns(4)
        for spalte, (nummer, wege) in zip(spalten, a.erste):
            with spalte:
                st.markdown(f"Plan {nummer}")
                st.plotly_chart(weg_karte(netz, wege, hoehe=200), width="stretch", key=f"bild_erste_{nummer}")

with reiter_gierig:
    st.subheader("Reicht eine gierige Suche nach dem nächsten Weg?")
    st.markdown(
        "Hier sucht Schritt 3 nicht den besten Weg, sondern baut ihn gierig, Team nach Team: entweder **zum Halt mit dem größten Gewicht je Entfernung** "
        "oder **Schritt für Schritt zum Nachbarn mit dem größten neuen Gewicht**. Bei Gleichstand entscheidet eine Reihenfolge; je Regel gibt es 12 davon. "
        "Gewertet wird der **beste von 24 Läufen** (vorgerechnet)."
    )
    daten = _tabellen()
    e = ev.vergleich(daten, saat, laenge, teams)
    g1, g2 = st.columns(2)
    g1.metric("Exakte Suche: Wert je Tag", ev.euro(fest.wert))
    g2.metric("Bester von 24 gierigen Läufen", ev.euro(e["bester"]))
    art, text = ev.verdict_gierig(e["exakt"], e["bester"])
    getattr(st, art)(text)
    st.markdown(f"**Über alle {len(C.NETZE)} Netze** (Verlust = exakter Wert minus Wert des besten gierigen Laufs, in Euro je Tag, vorgerechnet):")
    kopf = "| Teams | Länge | Verlust im Median | größter Verlust | Netze mit Verlust über 0,10 Euro | Netze mit Verlust bis 0,01 Euro |\n|---|---|---|---|---|---|\n"
    st.markdown(kopf + "\n".join(
        f"| {z['teams']} | {z['laenge']} | {ev.komma(z['median'])} | {ev.komma(z['groesster'])} | {z['ueber']} von {z['netze']} | {z['gleich']} von {z['netze']} |"
        for z in ev.zusammenfassung(daten)
    ))
    st.caption("Das gilt für diese beiden Regeln. Eine bessere Näherungssuche könnte dem exakten Wert näher kommen.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet |
|---|---|
| **Ein Besuch darf ohne Kontrolle bleiben** | Nur deshalb reicht eine Rechnung auf den Gewinnen des Gegners. Müsste ein Team jeden berührten Halt kontrollieren, bräuchte es je angegriffenem Halt eine eigene Rechnung. |
| **Sofort umkehren ist erlaubt** | Ohne das gibt es im Beispielnetz (Länge 10, ein Team) 9.886 statt 357.213 Wegfolgen, und der Wert fällt von −6,34 auf −9,40 Euro. |
| **Kurze Wege, höchstens zwei Teams** | Die exakte Suche zählt alle berührten Mengen auf und wächst schnell: im Beispielnetz sind es 26.453 bei Länge 10 und 122.313 bei Länge 12. Große Netze brauchen andere Suchverfahren; die zeigt diese Demo nicht. |
| **Kein Takt, keine Zeit, kein Rückweg** | Ein Schritt ist ein Schritt. Fahrpläne, Umsteigen, Dienstzeiten und der Weg zurück zum Depot kommen nicht vor. |
| **Ein Gegner, der die Wahrscheinlichkeiten genau kennt** | Er sieht die heutige Ziehung nicht, wählt höchstens einen Halt, und bei Gleichstand zählt die Wahl zugunsten des Betreibers. |
| **Erfundene Zahlen** | Netz, Gewinne (2 bis 10 Euro), Strafe (10 Euro) und Folgeschaden (0,5) sind erfunden. |
"""
)
st.markdown(
    "Verwandt: Beim [Wächter auf zufälliger Route](https://sebastianhanisch-zufallsstreife-demo.streamlit.app/) kennt der informierte Angreifer auch den Standort des Wächters; "
    "hier kennt der Gegner nur die Wahrscheinlichkeiten. Das [Kontrollspiel](https://sebastianhanisch-kontrollspiel-demo.streamlit.app/) rechnet dasselbe Spiel auf Linien ohne Netz. "
    "Das Verfahren zum Nachziehen erklärt die [Demo zur Spaltenerzeugung](https://sebastianhanisch-column-generation-demo.streamlit.app/). "
    "Was geschieht, wenn nur bestimmte Einsatzpläne erlaubt sind, zeigt [Nicht jeder Plan ist erlaubt](https://sebastianhanisch-kontrollplaene-demo.streamlit.app/)."
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Netz, die Länge $L$, die Zahl der Teams, je Halt ein Gewinn $g_t$ sowie Strafe $s = 10$ und Folgeschaden $\theta = 0{,}5$.
Gesucht sind eine Mischung der Einsatzpläne und daraus die Kontrollwahrscheinlichkeit $c_t$ je Halt.

| Symbol | Bedeutung |
|---|---|
| $t$ | Halt |
| $j$ | Einsatzplan (je Team ein Weg aus $L$ Schritten ab Depot) |
| $P_{jt}$ | 1, wenn ein Weg des Plans $j$ den Halt $t$ berührt, sonst 0 |
| $x_j$ | Anteil der Tage mit Plan $j$ |
| $c_t$ | Wahrscheinlichkeit, dass am Halt $t$ kontrolliert wird; höchstens $\sum_j x_j P_{jt}$ |
| $v$ | höchster Gewinn, den der Gegner je Tag holen kann (mindestens 0, weil er verzichten darf) |
| $y_t$ | Gewicht des Halts $t$ aus der Rechnung |

**Kleine Rechnung** (über die Pläne, die schon da sind):

$$\min_{x, v}\ v \quad\text{so dass}\quad g_t - (g_t + s)\sum_j x_j P_{jt} \le v \ \ \forall t,\qquad \sum_j x_j = 1,\quad x \ge 0,\ v \ge 0$$

**Untere Schranke** aus den Dualgewichten $y \ge 0$ mit $\sum_t y_t \le 1$ (gilt für jede Mischung aus beliebigen Plänen):

$$v^\ast \ \ge\ \sum_t y_t\, g_t \;-\; \max_{j}\ \sum_t y_t\,(g_t + s)\,P_{jt}$$

Das Maximum ist die **Suche nach dem nächsten Weg**: die berührte Menge mit dem größten Gewicht (bei zwei Teams das beste Paar).

**Aus $v$ die Kontrollen.** Weil berührte Halte ausgelassen werden dürfen, genügt

$$c_t = \max\!\left(0,\ \frac{g_t - v}{g_t + s}\right)$$

Kurz begründet: Unter jeder anderen Festlegung holt der Gegner höchstens $u \ge v$; am angegriffenen Halt ist dann $c_t = (g_t - u)/(g_t + s) \le (g_t - v)/(g_t + s)$,
und der Betreiber steht mit größerem $c_t$ besser da. Genau dieses $c$ ist bei $u = v$ herstellbar. Der Gegner greift unter den Halten mit $g_t \ge v$ den für den Betreiber besten an;
dessen Wert ist $s\,c_t - (1-c_t)(1+\theta)\,g_t$. Ist $v = 0$, verzichtet er und der Wert ist 0.

Die Fachwelt nennt das Spiel ein **Sicherheitsspiel**, die Lösung ein **Stackelberg**-Gleichgewicht. Dass dabei nur die Gewinne des Gegners zählen, ist für Spiele bekannt, in denen
Teilmengen eines Plans wieder Pläne sind (Korzhyk u. a. 2011, Theorem 3.8; dort ohne Verzicht). Das Nachziehen heißt auch **Doppelorakel**; hier ist es das nur zur Hälfte,
weil die beste Antwort des Gegners bloß das Maximum über die Halte ist.

**Literatur** (gelesen: die genannten Teile). D. Korzhyk, Z. Yin, C. Kiekintveld, V. Conitzer, M. Tambe: *Stackelberg vs. Nash in Security Games*, JAIR 41, 2011.
M. Jain, D. Korzhyk, O. Vaněk, V. Conitzer, M. Pěchouček, M. Tambe: *A Double Oracle Algorithm for Zero-Sum Security Games on Graphs*, AAMAS 2011 (Nullsumme, Kontrollpunkte auf
Kanten, der Gegner wählt Wege).
        """
    )

with pdf_bereich:
    zeilen_pdf = [("Netz (Zufalls-Seed)", saat), ("Länge der Streife (Schritte)", laenge), ("Teams", teams), ("Wert für den Betreiber je Tag", ev.euro(fest.wert)),
                  ("Gegner holt höchstens", ev.euro(loesung.v)), ("Angegriffener Halt", fest.ziel + 1 if fest.ziel >= 0 else "keiner (Verzicht)"),
                  ("Wege in der Rechnung", f"{a.n_wege} von {ev.tausender(a.wegfolgen)} Wegfolgen")]
    plaene_pdf = [f"{ev.komma(100 * anteil, 1)} % der Tage: " + " | ".join(f"Team {i + 1}: {halte_folge(netz, w)}" for i, w in enumerate(wege))
                  for anteil, wege in a.haeufigste]
    stand = (saat, laenge, teams)
    if st.button("📄 PDF erstellen", key="pdf_knopf"):
        st.session_state["pdf"] = (bericht("Streifen im Netz", zeilen_pdf, plaene_pdf, [verdikt[1]]), stand)
    if st.session_state.get("pdf", (None, None))[1] == stand:
        st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="streifen-im-netz.pdf", mime="application/pdf", key="pdf_laden")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
