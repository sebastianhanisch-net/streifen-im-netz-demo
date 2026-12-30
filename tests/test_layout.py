"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jede Einstellung aus SETTING_SPECS mit dem Preset). Das Netz ist kein Regler, sondern
wird mit dem Knopf „Anderes Netz“ gewechselt; die Tests ändern es deshalb über den Knopf."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import sin_constants as C
import sin_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
KNOPF_EINSTELLUNGEN = {"netz_wahl": "netz_knopf"}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _verstellen(at, key):
    if key in KNOPF_EINSTELLUNGEN:
        at.sidebar.button(key=KNOPF_EINSTELLUNGEN[key]).click()
        return
    spec = P.SETTING_SPECS[key]
    regler = _regler(at, key)
    regler.set_value(spec.hi if regler.value != spec.hi else spec.lo)


def _wert(at, key):
    return at.session_state[key] if key in KNOPF_EINSTELLUNGEN else _regler(at, key).value


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS) - set(KNOPF_EINSTELLUNGEN)
    assert len(schluessel) <= 2                  # höchstens zwei Regler


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_ein_preset_setzt_jede_einstellung(name):
    at = _app()
    for state_key in P.SETTING_SPECS:
        _verstellen(at, state_key)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    preset_key_of = {state_key: key for key, state_key in P.PRESET_KEYS.items()}
    for state_key, spec in P.SETTING_SPECS.items():
        assert _wert(at, state_key) == C.PRESETS[name].get(preset_key_of.get(state_key), spec.default), (name, state_key)
    assert _typen(at)[name] == "primary"


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    name = next(iter(C.PRESETS))
    _verstellen(at, state_key)
    at.run()
    assert not at.exception
    assert _typen(at)[name] == "secondary"
    preset_key_of = {key: preset_key for preset_key, key in P.PRESET_KEYS.items()}
    for anderes, typ in _typen(at).items():              # markiert ist höchstens ein Preset, dessen Werte jetzt wirklich eingestellt sind
        if typ == "primary":
            assert all(_wert(at, key) == C.PRESETS[anderes][preset_key_of[key]] for key in P.SETTING_SPECS), anderes
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"
