# SPDX-License-Identifier: GPL-3.0-only

"""Load editable USER devices and compile their audio and panel declarations."""

from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
import re

from .pd import Control, Patch, register

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins"
STEM_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,35}\Z")
LABEL_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,23}\Z")
STATE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_%+-]{0,23}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(value, *, packed=False):
    if packed:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    else:
        text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
    return (text + "\n").encode("utf-8")


def controls(rows, limit, action=False):
    require(isinstance(rows, list) and len(rows) <= limit, f"Use at most {limit} controls.")
    result = []
    used = set()
    for position, row in enumerate(rows):
        label = row["label"]
        index = row.get("index", position)
        require(LABEL_RE.fullmatch(label), f"Invalid control label {label!r}.")
        require(type(index) is int and 0 <= index < limit and index not in used,
                f"Invalid or repeated index for {label}: {index}.")
        require(label not in {control.label for control in result}, f"Repeated control {label}.")
        used.add(index)
        states = row.get("states", [])
        require(isinstance(states, list) and all(STATE_RE.fullmatch(state) for state in states),
                f"{label}: states must be single Pd symbols.")
        require(len(set(states)) == len(states), f"{label}: repeated choice.")
        if row.get("display") == "percent":
            require(not action and not states and row.get("min") == 0 and row.get("max") == 100
                    and row.get("step", 1) == 1, f"{label}: percent labels require 0..100 step 1.")
            states = [f"{i}%" for i in range(101)]
        if states:
            lo, hi, step, unit = 0, len(states) - 1, 1, ""
        else:
            require(not action, f"Action {label} requires states.")
            lo, hi, step, unit = row["min"], row["max"], row.get("step", 1), row.get("unit", "")
            require(all(map(number, (lo, hi, step))) and lo < hi and step > 0,
                    f"{label}: invalid limits or step.")
            require(not unit or STATE_RE.fullmatch(unit), f"{label}: use a single unit symbol.")
        default = row.get("default", lo)
        require(number(default) and lo <= default <= hi, f"{label}: default outside its range.")
        require(math.isclose((default - lo) / step, round((default - lo) / step), abs_tol=1e-7),
                f"{label}: default must land on its step.")
        result.append(Control(label, index, default, lo, hi, step, unit, tuple(states)))
    return tuple(result)


@dataclass(frozen=True)
class Device:
    folder: Path
    spec: dict
    params: tuple
    actions: tuple

    @property
    def stem(self):
        return self.folder.name

    @property
    def kind(self):
        return self.spec["kind"]

    @classmethod
    def open(cls, stem):
        require(STEM_RE.fullmatch(stem), f"Invalid plug-in stem {stem!r}.")
        folder = PLUGIN_DIR / stem
        spec = read_json(folder / "device.json")
        for key in ("name", "creator", "description"):
            require(isinstance(spec[key], str) and spec[key].strip(), f"{stem}: supply {key}.")
        require(spec["kind"] in ("effect", "instrument"), f"{stem}: invalid kind.")
        params = controls(spec.get("params", []), 16)
        actions = controls(spec.get("actions", []), 8, action=True)
        require(not {p.label for p in params} & {a.label for a in actions}, f"{stem}: repeated label.")
        return cls(folder, spec, params, actions)

    def files(self):
        """Yield the three device-side files. A fragment shader is optional."""
        stem = self.stem
        raw = self.folder / "audio.pd"
        generated = self.folder / "dsp.py"
        require(raw.is_file() != generated.is_file(), f"{stem}: use either dsp.py or audio.pd.")
        if raw.is_file():
            audio = raw.read_bytes()
        else:
            name = f"s4_device_{stem.replace('-', '_')}"
            module_spec = importlib.util.spec_from_file_location(name, generated)
            module = importlib.util.module_from_spec(module_spec)
            module_spec.loader.exec_module(module)
            patch = Patch()
            getattr(module, "register", register)(patch, self.params, self.actions)
            module.audio(patch)
            audio = patch.render().encode("utf-8")
        metadata = {key: self.spec[key] for key in ("name", "creator", "description")}
        metadata["main_plugin_file"] = f"{stem}.pd"
        base = f"PLUGINS/{stem}.torsoplugin/"
        result = {base + f"{stem}.pd": audio, base + "metadata.json": json_bytes(metadata)}
        shader = self.folder / "picture.glsl"
        if shader.is_file():
            result[base + f"{stem}.glsl"] = shader.read_bytes()
        return result
