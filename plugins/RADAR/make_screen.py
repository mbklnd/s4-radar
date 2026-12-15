# SPDX-License-Identifier: GPL-3.0-only
"""Write the wavetable pictures into picture.glsl from wavedata.json. Needs numpy.

The S-4 screen cannot read the audio arrays, so the picture carries a small copy
of every table: KEYS keyframes (one per groove of the disc), each as the sine and
cosine weights of its first SHOWN harmonics. They go into two constant arrays,
which the S-4's GPU driver (Mesa V3D) reads like uniforms: choosing a table costs
nothing and the shader stays small. The shader crossfades neighbouring keyframes,
as the oscillator crossfades frames.

Run after make_tables.py, or on its own:  python3 make_screen.py
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
KEYS = 9          # keyframes per table; the shader's KEYS and RINGS
SHOWN = 8         # harmonics: two vec4 of sines and two of cosines per keyframe


def stand_in(p, size=256):
    """The Capture table's picture: a smooth made-up sweep, since captures are not visible here."""
    t = 2 * np.pi * np.arange(size) / size
    return .7 * np.sin(t) + .28 * (1 - p) * np.sin(2 * t + 5 * p) + .3 * p * np.sin(5 * t - 3 * p)


def keyframes(table, scale, size):
    frames = np.array(table["levels"][0], float).reshape(table["frames"], size) / scale
    spots = np.linspace(0, len(frames) - 1, KEYS)
    low = np.floor(spots).astype(int)
    high = np.minimum(low + 1, len(frames) - 1)
    return frames[low] + (frames[high] - frames[low]) * (spots - low)[:, None]


def harmonics(cycles):
    """Sine and cosine weights of harmonics 1..SHOWN, softened a little so a cut-off saw rings less."""
    spectrum = np.fft.rfft(cycles, axis=1)[:, 1:SHOWN + 1] * 2 / cycles.shape[1]
    soften = np.sqrt(np.sinc(np.arange(1, SHOWN + 1) / (SHOWN + 1)))
    return -spectrum.imag * soften, spectrum.real * soften


def number(x):
    text = "%.2f" % x
    if text in ("0.00", "-0.00"):
        return "0."
    return text.replace("0.", ".", 1) if text.startswith(("0.", "-0.")) else text


def array(name, sets, names):
    """A GLSL constant array: per table, per keyframe, harmonics 1-4 then 5-8."""
    rows = []
    for label, weights in zip(names, sets):
        cells = [f"vec4({','.join(number(w) for w in part)})"
                 for key in weights for part in (key[:4], key[4:])]
        rows.append(f"    // {label}\n" + "\n".join(
            "    " + ", ".join(cells[i:i + 4]) + "," for i in range(0, len(cells), 4)))
    body = "\n".join(rows).rstrip(",")
    return f"const vec4 {name}[{len(sets) * KEYS * 2}] = vec4[](\n{body}\n);\n"


def main():
    data = json.loads((HERE / "wavedata.json").read_text())
    size = data["levels"][0][0]
    names = [t["name"] for t in data["tables"]] + ["Capture (stand-in)"]
    cycles = [keyframes(t, data["scale"], size) for t in data["tables"]]
    cycles.append(np.array([stand_in(p) for p in np.linspace(0, 1, KEYS)]))
    parts = [harmonics(c) for c in cycles]
    text = (f"const int TABLES = {len(parts)}, KEYS = {KEYS};\n"
            + array("SINES", [s for s, _ in parts], names)
            + array("COSINES", [c for _, c in parts], names))
    start, end = "// BEGIN GENERATED TABLES\n", "// END GENERATED TABLES\n"
    shader = (HERE / "picture.glsl").read_text()
    head, rest = shader.split(start)
    (HERE / "picture.glsl").write_text(head + start + text + end + rest.split(end)[1])
    print(len(parts), "tables written to picture.glsl")


if __name__ == "__main__":
    main()
