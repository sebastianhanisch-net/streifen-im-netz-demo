"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben) und der Knopf „Anderes Netz“."""

from dataclasses import dataclass

import streamlit as st

import sin_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: int
    lo: int
    hi: int
    wahl: tuple = ()          # nur diese Werte sind erlaubt (sonst wird von lo bis hi begrenzt)


SETTING_SPECS = {
    "laenge_slider": SettingSpec("laenge", int, C.DEFAULT_LAENGE, C.LAENGE_MIN, C.LAENGE_MAX),
    "teams_radio": SettingSpec("teams", int, C.DEFAULT_TEAMS, C.TEAMS[0], C.TEAMS[-1]),
    "netz_wahl": SettingSpec("netz", int, C.DEFAULT_NETZ, C.NETZE[0], C.NETZE[-1], C.NETZE),     # kein Regler: nur Knopf und Permalink
}
PRESET_KEYS = {"laenge": "laenge_slider", "teams": "teams_radio", "netz": "netz_wahl"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; Zahlen außerhalb werden begrenzt, unbekannte Netze ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.wahl:
                if value not in spec.wahl:
                    continue
            else:
                value = min(spec.hi, max(spec.lo, value))
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def naechstes_netz():
    """Das nächste der festen Netze, nach dem letzten wieder das erste."""
    jetzt = st.session_state.get("netz_wahl", C.DEFAULT_NETZ)
    i = C.NETZE.index(jetzt) if jetzt in C.NETZE else -1
    st.session_state["netz_wahl"] = C.NETZE[(i + 1) % len(C.NETZE)]
