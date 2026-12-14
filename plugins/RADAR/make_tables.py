# SPDX-License-Identifier: GPL-3.0-only
"""Rebuild wavedata.json and the generated block of picture.glsl. Needs numpy.

  python3 make_tables.py /path/to/wavedit-online /path/to/AKWF-FREE

Sources (both CC0 1.0, public domain):
  WaveEdit Online banks  https://github.com/smpldsnds/wavedit-online
  Adventure Kid Waveforms  https://github.com/KristofferKarlAxelEkstrand/AKWF-FREE

Every table is stored at three band-limited sizes so high notes do not alias:
  256 samples with harmonics to 64, 128 with harmonics to 28, 128 with harmonics to 14.
The screen cannot read table data, so imported tables are drawn from thirteen
keyframes of their first twelve harmonics, written into picture.glsl as constants.
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

import tables

HERE = Path(__file__).parent
LEVELS = ((256, 64), (128, 28), (128, 14))  # (samples, highest harmonic)
SCALE = 1000
KEYS, SHOWN = 13, 12

# name, WaveEdit bank, frames kept
BANKS = (("Reso", "RESO_PD_", 32), ("Acid", "RESO_ANA", 64), ("Vowel", "VOCAL_FO", 32),
         ("Light", "LIGHT_YE", 32), ("Tidal", "TIDAL", 64), ("Shaper", "VPS", 64),
         ("FM", "QUX_FMY", 64))
# name, AKWF folders, frames kept
SETS = (("Strings", ("AKWF_violin", "AKWF_cello"), 13), ("Choir", ("AKWF_hvoice",), 13),
        ("Pipes", ("AKWF_eorgan",), 13))


def read_wav(path):
    with wave.open(str(path)) as w:
        raw = w.readframes(w.getnframes())
        width, channels = w.getsampwidth(), w.getnchannels()
    data = np.frombuffer(raw, dtype={1: "u1", 2: "<i2"}[width]).astype(float)
    data = (data - 128) / 128 if width == 1 else data / 32768
    return data.reshape(-1, channels).mean(1)


def spectrum(cycle, top=64):
    """Complex harmonics 1..top of one cycle of any length."""
    full = np.fft.rfft(cycle) / (len(cycle) / 2)
    out = np.zeros(top, complex)
    count = min(top, len(full) - 1)
    out[:count] = full[1:count + 1]
    return out


def render(harmonics, size, top):
    keep = harmonics[:top].copy()
    edge = max(1, top // 4)                      # soft roll-off over the top quarter
    keep[top - edge:] *= .5 + .5 * np.cos(np.pi * (np.arange(edge) + 1) / (edge + 1))
    full = np.zeros(size // 2 + 1, complex)
    full[1:len(keep) + 1] = keep * (size / 2)
    return np.fft.irfft(full, size)


def bank(path, frames):
    data = read_wav(path).reshape(64, 256)
    spectra = np.array([spectrum(row) for row in data])
    if frames < 64:                              # smooth tables keep every other frame
        spots = np.linspace(0, 63, frames)
        low = np.floor(spots).astype(int)
        high = np.minimum(low + 1, 63)
        spectra = spectra[low] + (spectra[high] - spectra[low]) * (spots - low)[:, None]
    return spectra


def collection(root, folders, frames):
    """Order single cycles from dark to bright and give them common phases, so
    neighbouring frames crossfade as a pure change of spectrum."""
    waves = []
    for folder in folders:
        for path in sorted((root / "AKWF" / folder).glob("*.wav")):
            magnitude = np.abs(spectrum(read_wav(path)))
            if magnitude[0] > .2 * magnitude.max() and magnitude.sum() > 0:   # has a fundamental
                waves.append(magnitude / np.linalg.norm(magnitude))
    order = np.arange(1, 65)
    waves.sort(key=lambda m: (m * order).sum() / m.sum())
    picked = [waves[i] for i in np.linspace(0, len(waves) - 1, frames).round().astype(int)]
    # Schroeder phases keep the peaks low for any spectrum.
    phases = -np.pi * order * (order - 1) / 64
    return np.array(picked) * np.exp(1j * (phases - np.pi / 2))


def formula(index, frames=tables.FRAMES):
    out = []
    for frame in range(frames):
        p = frame / (frames - 1)
        cycle = np.array([tables.wave(index, i / 2048, p) for i in range(2048)])
        out.append(spectrum(cycle))
    return np.array(out)


def pack(name, spectra):
    spectra = spectra.copy()
    top = render_all = np.array([render(row, *LEVELS[0]) for row in spectra])
    gain = .9 / np.abs(top).max(1)               # every frame peaks at .9 in the full size
    levels = []
    for size, harmonics in LEVELS:
        rows = np.array([render(row, size, harmonics) for row in spectra]) * gain[:, None]
        levels.append(np.round(rows * SCALE).astype(int).ravel().tolist())
    return {"name": name, "frames": len(spectra), "levels": levels}, spectra * gain[:, None]


def shader_block(index, spectra):
    """GLSL for one imported table: KEYS keyframes of the first SHOWN harmonics.
    The shader blends neighbouring keyframes, as the oscillator blends frames."""
    spots = np.linspace(0, len(spectra) - 1, KEYS)
    low = np.floor(spots).astype(int)
    high = np.minimum(low + 1, len(spectra) - 1)
    keys = spectra[low] + (spectra[high] - spectra[low]) * (spots - low)[:, None]
    lines = [f"        if (table == {index}) {{"]
    def short(x):
        text = "%.2f" % x
        text = text.replace("0.", ".", 1) if text.startswith(("0.", "-0.")) else text
        return "0." if text in (".00", "-.00") else text
    for part, name in ((-keys.imag, "hs"), (keys.real, "hc")):
        for k in range(SHOWN):
            if np.abs(part[:, k]).max() < .006:
                continue
            v = [short(x) for x in part[:, k]]
            lines.append(f"            {name}[{k}] = dot(h0, vec4({', '.join(v[0:4])})) + dot(h1, vec4({', '.join(v[4:8])}))"
                         f" + dot(h2, vec4({', '.join(v[8:12])})) + h3 * {v[12]};")
    lines.append("        }")
    return "\n".join(lines)


def main():
    banks, akwf = Path(sys.argv[1]), Path(sys.argv[2])
    out, blocks = [], []
    for index in range(len(tables.NAMES)):
        packed, _ = pack(tables.NAMES[index], formula(index))
        out.append(packed)
    for name, stem, frames in BANKS:
        packed, scaled = pack(name, bank(banks / "samples" / (stem + ".WAV"), frames))
        blocks.append(shader_block(len(out), scaled))
        out.append(packed)
    for name, folders, frames in SETS:
        packed, scaled = pack(name, collection(akwf, folders, frames))
        blocks.append(shader_block(len(out), scaled))
        out.append(packed)
    text = json.dumps({"scale": SCALE, "levels": LEVELS, "tables": out}, separators=(",", ":"))
    (HERE / "wavedata.json").write_text(text + "\n")
    shader = (HERE / "picture.glsl").read_text()
    start, end = "        // BEGIN GENERATED TABLES\n", "        // END GENERATED TABLES\n"
    head, rest = shader.split(start)
    shader = head + start + "\n".join(blocks) + "\n" + end + rest.split(end)[1]
    (HERE / "picture.glsl").write_text(shader)
    print(len(out), "tables,", sum(t["frames"] for t in out), "frames,", len(text) // 1024, "KB")


if __name__ == "__main__":
    main()
