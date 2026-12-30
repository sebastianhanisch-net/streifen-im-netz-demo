"""Presets: vollständig, gültig, Standard-Preset gleich Standardeinstellung; die festen Netze."""

import sin_constants as C
import sin_netz as N
import sin_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_bounds():
    for preset in C.PRESETS.values():
        assert C.LAENGE_MIN <= preset["laenge"] <= C.LAENGE_MAX and preset["teams"] in C.TEAMS and preset["netz"] in C.NETZE


def test_first_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS.values()))
    assert {P.PRESET_KEYS[k]: v for k, v in erstes.items()} == {key: spec.default for key, spec in P.SETTING_SPECS.items()}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_netz_auswahl():
    """Die 20 ersten Zufalls-Seeds ab 0, bei denen jeder Halt höchstens 8 Schritte vom Depot entfernt liegt."""
    gefunden, saat = [], 0
    while len(gefunden) < 20:
        if N.erzeuge(saat).fern() <= 8:
            gefunden.append(saat)
        saat += 1
    assert tuple(gefunden) == C.NETZE
    assert C.DEFAULT_NETZ in C.NETZE
