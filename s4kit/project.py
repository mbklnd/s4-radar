# SPDX-License-Identifier: GPL-3.0-only

"""Compile sample-free four-track arrangements to the S-4's v14 project format."""

import re

from .source import Device, ROOT, json_bytes, number, read_json, require

PROJECT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,47}\Z")
SLOTS = {"material": 3, "color": 1, "space": 1}


def value(number, mode=""):
    return {"value": number, "mode": mode}


def quarter_wave():
    settings = dict(rate=7, amount=1, phase=0, offset=0, skew=0, fold=0, curve=0, spread=0)
    return {"selected": 0, "wave": {
        **{key: value(amount) for key, amount in settings.items()},
        "shape": {"value": 2}, "midi_trig": {"value": 0},
    }}


def stereo_wave():
    # Each transition of the eighth-note square is one sixteenth.
    mod = quarter_wave()
    mod["wave"]["rate"] = value(8)
    mod["wave"]["spread"] = value(.5)
    return mod


def stored_controls(items, changes, prefix, count):
    by_label = {item.label: item for item in items}
    for label, val in changes.items():
        control = by_label.get(label)
        require(control and control.accepts(val), f"Invalid preset value for {label}: {val!r}.")
        if control.states:
            require(int(val) == val, f"{label} must be a whole state index.")
    values = [0] * count
    for item in items:
        values[item.index] = changes.get(item.label, item.default)
    return {
        f"{prefix}{index}": value(val) if prefix == "param" else {"value": val}
        for index, val in enumerate(values, 1)
    }


def user_slot(slot, device, config, bpm):
    params = dict(config.get("params", {}))
    param_by_label = {control.label: control for control in device.params}
    route = {}
    if config.get("clock", False):
        require(device.stem != "JunctionSix",
                "JunctionSix now uses stereo_sync. Translate old hit and rotation indices first. See docs/projects.md.")
        # KNOT derives its tempo from the mapped WAVE.
        # Older patches can still request a Beat input with a saved BPM fallback.
        if "Clock" in param_by_label:
            pulse = param_by_label["Clock"]
        else:
            require("Beat" in param_by_label and "BPM" in param_by_label,
                    f"{device.stem}: clock requires Clock or the legacy Beat and BPM pair.")
            pulse = param_by_label["Beat"]
            params["BPM"] = bpm
        require(pulse.lo == 0 and pulse.hi == 100 and not pulse.states,
                f"{device.stem}: {pulse.label} must have numeric range 0..100.")
        params[pulse.label] = 0
        route = {"user": {f"param{pulse.index + 1}": {"3": {"value": 1, "mode": 1}}}}
    if config.get("stereo_sync"):
        # Support renamed copies made with "new drums" as well.
        target = param_by_label.get("Decay")
        require(not route and slot == "material" and target and target.index == 15
                and (target.lo, target.hi, target.step) == (0, 100, 2) and not target.states,
                f"{device.stem}: stereo_sync needs a JunctionSix-style Decay on knob 16.")
        route = {"user": {"param16": {"3": {"value": .02, "mode": 0}}}}
    user = {
        "plugin_path": f"/data/PLUGINS/{device.stem}.torsoplugin", "array_data": [],
        **stored_controls(device.params, params, "param", 16),
        **stored_controls(device.actions, config.get("actions", {}), "action", 8),
    }
    return {"selected": SLOTS[slot], "user": user}, route


def build_project(name):
    require(PROJECT_NAME_RE.fullmatch(name) and name.strip() == name, f"Invalid project name {name!r}.")
    recipe = read_json(ROOT / "projects" / f"{name}.json")
    bpm = recipe["tempo"]
    require(type(bpm) is int and 24 <= bpm <= 284, "Project tempo must be a whole number in 24..284.")
    levels = recipe.get("level_db", [-9] * 4)
    pans = recipe.get("pan", [0] * 4)
    require(len(levels) == len(pans) == 4, "Supply one level and pan per track.")
    require(all(number(n) and -60 <= n <= 0 for n in levels), "Use levels in -60..0 dB.")
    require(all(number(n) and -1 <= n <= 1 for n in pans), "Use pan in -1..1.")
    require(1 <= len(recipe["scenes"]) <= 16, "Supply 1–16 scenes.")
    devices = {}
    scenes = {}
    for index, configs in enumerate(recipe["scenes"]):
        require(len(configs) == 4, f"Scene {index + 1} needs exactly four tracks.")
        tracks = []
        for config in configs:
            track = {
                "material": {"selected": 4}, "granular": {"selected": 2}, "filter": {"selected": 3},
                "color": {"selected": 2}, "space": {"selected": 2}, "track_output": {},
                "modulator_mappings": {}, **{f"modulator{i}": {} for i in range(1, 5)},
            }
            for slot, entry in config.items():
                require(slot in SLOTS, f"Unsupported recipe slot {slot!r}.")
                stem = entry["device"]
                if stem not in devices:
                    devices[stem] = Device.open(stem)
                device = devices[stem]
                require((slot == "material") == (device.kind == "instrument"),
                        f"{stem}: use instruments in MATERIAL and effects in COLOR or SPACE.")
                track[slot], route = user_slot(slot, device, entry, bpm)
                if route:
                    mod = stereo_wave() if entry.get("stereo_sync") else quarter_wave()
                    require(track["modulator4"] in ({}, mod), "Conflicting modulator four assignments.")
                    track["modulator4"] = mod
                    track["modulator_mappings"][slot] = route
            tracks.append(track)
        scenes[str(index)] = {"tracks": tracks}

    mix = {f"level{i}": value(db) for i, db in enumerate(levels, 1)}
    mix.update({f"pan{i}": value(pan) for i, pan in enumerate(pans, 1)})
    modulators = {f"modulator{i}": {} for i in range(1, 5)}
    globals_ = {
        "mixer": {
            "mix": {"selected": 0, "mix": mix}, "track_playing": [True] * 4,
            "modulator_mappings": {}, **modulators,
        },
        "perform": {"perform": {f"macro{i}": value(0, "unipolar") for i in range(1, 5)}},
        "scene": {"scene": {"chance": value(1), "rule": value(0), "quantize": value(3)}},
        "track_mappings": [{} for _ in levels], "mix_mappings": {}, "modulator_mappings": {},
        "scene_list_state": {key: {"is_chained": False, "is_locked": False} for key in scenes},
        **modulators,
    }
    data = {
        "tempo": bpm, "selected_page": 0, "selected_track": 0, "selected_scene": 0,
        "selected_modulator": 3, "global_slots": globals_, "scenes": scenes,
        "settings": {"midi_settings": {f"track{i}_midi_channel": i for i in range(1, 5)}},
    }
    return f"PROJECTS/{name}.s4project/project.json", json_bytes({"version": "v14", "data": data}, packed=True), devices
