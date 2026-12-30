"""Abbildungen: Netzkarte mit Kontrollwahrscheinlichkeiten, kleine Wegkarten und der Verlauf der beiden Schranken. Alle Achsen sind fest."""

import plotly.graph_objects as go

import sin_constants as C

_ACHSE = dict(fixedrange=True, showgrid=False, zeroline=False, showticklabels=False)
_KANTE = "rgba(128,128,128,0.55)"
_RAND = "rgba(110,110,110,0.9)"
_SKALA = [[0, "rgba(47,107,101,0.06)"], [1, C.FARBE_KARTE]]
IMMER, MANCHMAL, NIE = "immer", "manchmal", "nie"


def kontrollart(anteil: float) -> str:
    """Ein berührter Halt wird jedes Mal, nur an einem Teil der Besuchstage oder nie kontrolliert."""
    if anteil >= 0.999:
        return IMMER
    if anteil > 1e-6:
        return MANCHMAL
    return NIE


def _xy(netz, v):
    zeile, spalte = netz.position[v]
    return spalte, zeile


def _kanten(fig, netz, farbe=_KANTE, breite=2.0):
    xs, ys = [], []
    for a, b in netz.kanten():
        (xa, ya), (xb, yb) = _xy(netz, a), _xy(netz, b)
        xs += [xa, xb, None]
        ys += [ya, yb, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=farbe, width=breite), hoverinfo="skip", showlegend=False))


def _depot(fig, netz, groesse, schrift):
    x, y = _xy(netz, netz.depot)
    fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers+text", marker=dict(symbol="square", size=groesse, color=C.FARBE_DEPOT, line=dict(width=1, color=_RAND)),
                             text=["<b>D</b>"], textposition="middle center", textfont=dict(size=schrift, color="#1f2937"),
                             hovertemplate="Depot<extra></extra>", showlegend=False))


def _rahmen(fig, netz, hoehe):
    zeilen = max(z for z, _ in netz.position) + 1
    spalten = max(s for _, s in netz.position) + 1
    fig.add_trace(go.Scatter(x=[-0.45, spalten - 0.55], y=[-0.45, zeilen - 0.55], mode="markers", marker=dict(size=1, opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_layout(height=hoehe, margin=dict(l=4, r=4, t=4, b=4), plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      xaxis=dict(**_ACHSE), yaxis=dict(autorange="reversed", scaleanchor="x", **_ACHSE))
    return fig


def karte(netz, c, ziel: int, hoehe: int = 480):
    """Halte: Größe nach Gewinn, Farbe nach Kontrollwahrscheinlichkeit; der angegriffene Halt ist rot umringt."""
    fig = go.Figure()
    _kanten(fig, netz)
    n = netz.n
    xs, ys = zip(*(_xy(netz, v) for v in range(n)))
    groessen = [11 + 1.9 * (float(g) - C.GEWINN_MIN) for g in netz.gewinn]
    prozent = [100 * float(x) for x in c]
    hover = [f"Halt {t + 1}<br>Gewinn {netz.gewinn[t]:.2f} Euro<br>kontrolliert an {prozent[t]:.1f} % der Tage".replace(".", ",") for t in range(n)]
    fig.add_trace(go.Scatter(x=list(xs), y=list(ys), mode="markers", showlegend=False, text=hover, hovertemplate="%{text}<extra></extra>",
                             marker=dict(size=groessen, color=prozent, cmin=0.0, cmax=max(max(prozent), 1.0), colorscale=_SKALA, line=dict(width=1.2, color=_RAND),
                                         colorbar=dict(title=dict(text="kontrolliert (%)", side="top"), thickness=12, len=0.7, nticks=5))))
    if ziel >= 0:
        x, y = _xy(netz, ziel)
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(symbol="circle-open", size=groessen[ziel] + 14, color=C.FARBE_ANGRIFF, line=dict(width=4)),
                                 hoverinfo="skip", showlegend=False))
        fig.add_annotation(x=x, y=y, text="Angriff", showarrow=False, yshift=-(groessen[ziel] / 2 + 17), font=dict(size=13, color=C.FARBE_ANGRIFF),
                           bgcolor="rgba(255,255,255,0.88)")
    _depot(fig, netz, 24, 14)
    return _rahmen(fig, netz, hoehe)


def weg_karte(netz, wege: list, kontrolle=None, ziel: int = -1, hoehe: int = 250):
    """Ein Einsatzplan: je Team ein Weg. Mit `kontrolle` (je Halt: Wahrscheinlichkeit bei Besuch) zeigt die Füllung, ob kontrolliert wird."""
    fig = go.Figure()
    _kanten(fig, netz, "rgba(128,128,128,0.30)", 1.2)
    beruehrt = sorted({v for weg in wege for v in weg if v != netz.depot})
    rest = [v for v in range(netz.n) if v not in set(beruehrt)]
    if rest:
        xs, ys = zip(*(_xy(netz, v) for v in rest))
        fig.add_trace(go.Scatter(x=list(xs), y=list(ys), mode="markers", marker=dict(size=4, color="rgba(128,128,128,0.55)"), hoverinfo="skip", showlegend=False))
    for i, weg in enumerate(wege):
        versatz = 0.0 if len(wege) == 1 else (-0.07 if i == 0 else 0.07)
        punkte = [_xy(netz, v) for v in weg]
        fig.add_trace(go.Scatter(x=[p[0] + versatz for p in punkte], y=[p[1] + versatz for p in punkte], mode="lines",
                                 line=dict(color=C.FARBE_WEG[i], width=3.5 if i == 0 else 3, dash="solid" if i == 0 else "dot"), hoverinfo="skip", showlegend=False))
    if beruehrt:
        symbole, farben, hover = [], [], []
        for t in beruehrt:
            if kontrolle is None:
                symbole.append("circle")
                farben.append(C.FARBE_KARTE)
                hover.append(f"Halt {t + 1}")
                continue
            art = kontrollart(float(kontrolle[t]))
            symbole.append({IMMER: "circle", MANCHMAL: "circle-open-dot", NIE: "circle-open"}[art])
            farben.append(C.FARBE_KARTE)
            satz = {IMMER: "wird bei jedem Besuch kontrolliert", NIE: "nur vorbeigegangen, nie kontrolliert"}.get(
                art, f"wird an {100 * float(kontrolle[t]):.0f} % der Besuchstage kontrolliert")
            hover.append(f"Halt {t + 1}: {satz}")
        xs, ys = zip(*(_xy(netz, v) for v in beruehrt))
        fig.add_trace(go.Scatter(x=list(xs), y=list(ys), mode="markers", showlegend=False, text=hover, hovertemplate="%{text}<extra></extra>",
                                 marker=dict(size=11, symbol=symbole, color=farben, line=dict(width=2, color=C.FARBE_KARTE))))
    if ziel >= 0:
        x, y = _xy(netz, ziel)
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(symbol="circle-open", size=20, color=C.FARBE_ANGRIFF, line=dict(width=3)),
                                 hoverinfo="skip", showlegend=False))
    _depot(fig, netz, 17, 11)
    return _rahmen(fig, netz, hoehe)


def figur_schranken(verlauf: list, teams: int, hoehe: int = 340):
    """Obere und untere Schranke (Gewinn des Gegners je Tag) gegen die Zahl der Pläne in der Rechnung."""
    xs = [m for m, _, _ in verlauf]
    einheit = "Wege in der Rechnung" if teams == 1 else "Einsatzpläne (je zwei Wege) in der Rechnung"
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[o for _, o, _ in verlauf], mode="lines+markers", name="höchstens (mit diesen Plänen)",
                             line=dict(color=C.FARBE_OBEN, width=2.5), marker=dict(size=5), hovertemplate="%{x}: höchstens %{y:.2f} Euro<extra></extra>"))
    fig.add_trace(go.Scatter(x=xs, y=[u for _, _, u in verlauf], mode="lines+markers", name="mindestens (bewiesen)",
                             line=dict(color=C.FARBE_UNTEN, width=2.5), marker=dict(size=5), hovertemplate="%{x}: mindestens %{y:.2f} Euro<extra></extra>"))
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(title=einheit, fixedrange=True),
                      yaxis=dict(title="Gewinn des Gegners (Euro je Tag)", fixedrange=True, rangemode="tozero"))
    return fig
