# SPDX-License-Identifier: GPL-3.0-only

"""Render the sample-free USER tracks in a packaged v14 project."""

from array import array
from contextlib import ExitStack
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import wave

from .host import BLOCK, RATE, Engine, silence
from .project import SLOTS, quarter_wave, stereo_wave
from .release import read_release, validate
from .source import require


def write_wav(target, samples):
    target.parent.mkdir(parents=True, exist_ok=True)
    pcm = array("h", (round(max(-1, min(1, sample)) * 32767) for sample in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    with target.open("xb") as file, wave.open(file, "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())


def configure(instance, state):
    for receiver, key, setter in (("_torso_param", "param", instance.pair),
                                  ("_torso_action", "action", instance.button)):
        for (label, field), numbers in instance.fields[receiver].items():
            if field == "index":
                index = int(numbers[0]) + 1
                setter(label, state[f"{key}{index}"]["value"])


def render_scene(engine, folder, document, scene, bars, bpm=None):
    data = document["data"]
    tempo = bpm or data["tempo"]
    block_count = math.ceil(bars * 4 * 60 / tempo * RATE / BLOCK)
    mixer = data["global_slots"]["mixer"]
    mix = mixer["mix"]["mix"]
    tracks = data["scenes"][scene]["tracks"]
    blend = array("f")
    beat_targets, stereo_targets, chains = [], [], []
    silent = silence()
    with ExitStack() as loaded:
        for track_index, track in enumerate(tracks, 1):
            chain = []
            if not mixer.get("track_playing", [True] * 4)[track_index - 1]:
                continue
            for slot, native_index in SLOTS.items():
                selection = track.get(slot, {})
                if selection.get("selected") != native_index:
                    continue
                state = selection["user"]
                bundle = Path(state["plugin_path"]).name
                instance = loaded.enter_context(engine.open(folder / "PLUGINS" / bundle / (Path(bundle).stem + ".pd")))
                configure(instance, state)
                route = track.get("modulator_mappings", {}).get(slot, {}).get("user", {})
                if (instance.fields["_torso_param"].get(("Decay", "index")) == (15,)
                        and route.get("param16", {}).get("3") == {"value": .02, "mode": 0}):
                    require(track["modulator4"] == stereo_wave(),
                            "JunctionSix rehearsal expects its stereo WAVE mapping.")
                    stereo_targets.append((instance, state["param16"]["value"]))
                for label in ("Clock", "Beat"):
                    index = instance.fields["_torso_param"].get((label, "index"))
                    if not index or route.get(f"param{int(index[0]) + 1}", {}).get("3") != {"value": 1, "mode": 1}:
                        continue
                    require(track["modulator4"] == quarter_wave(),
                            "Rehearsal requires the starter's straight quarter-note WAVE setup.")
                    beat_targets.append((instance, label))
                    break
                chain.append(instance)
            gain = 10 ** (mix[f"level{track_index}"]["value"] / 20)
            pan = mix[f"pan{track_index}"]["value"]
            chains.append((chain, gain * (1 - max(0, pan)), gain * (1 + min(0, pan))))
        for chain, _, _ in chains:
            for instance in chain:
                instance.play(True)
        previous = prev_step = None
        for block in range(block_count):
            half_beat = int(block * BLOCK / RATE * tempo / 30)
            beat = 100 if half_beat % 2 == 0 else 0
            if beat != previous:
                for instance, label in beat_targets:
                    instance.pair(label, beat)
                previous = beat
            # Idealised stereo phase model, not an emulation of the S4 mixer.
            step = int(block * BLOCK / RATE * tempo / 15)
            if step != prev_step:
                delta = 2 if step % 2 == 0 else -2
                for instance, base in stereo_targets:
                    instance.pair("Decay", min(100,max(0,base+delta)), min(100,max(0,base-delta)))
                prev_step = step
            output = silence()
            for chain, left, right in chains:
                signal = silent
                for instance in chain:
                    signal = instance.process(signal)
                if chain:
                    for offset in range(0, len(output), 2):
                        output[offset] += left * signal[offset]
                        output[offset + 1] += right * signal[offset + 1]
            blend.extend(output)
        for chain, _, _ in chains:
            for instance in chain:
                instance.play(False)
                instance.process(silent)
                instance.check()
    return blend


def audition(release, libpd, wav, bars, bpm):
    require(1 <= bars <= 16, "Use 1–16 bars per scene.")
    require(bpm is None or 24 <= bpm <= 284, "Use a test tempo in 24..284 BPM.")
    require(not wav.exists(), "Choose a new WAV filename.")
    files = read_release(release)
    validate(files)
    projects = [key for key in files if key.startswith("PROJECTS/") and key.endswith("/project.json")]
    require(len(projects) == 1, "Build a release with one native project for this audition.")
    document = json.loads(files[projects[0]])
    engine = Engine(libpd)
    samples = array("f")
    with TemporaryDirectory(prefix="s4-audition-") as work:
        folder = Path(work)
        for name, payload in files.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        for scene in document["data"]["scenes"]:
            samples.extend(render_scene(engine, folder, document, scene, bars, bpm))
    require(all(map(math.isfinite, samples)), "Audition produced non-finite audio.")
    peak = max(map(abs, samples), default=0)
    require(peak <= 1, f"Audition clips at {peak:.3f}. Lower the project levels.")
    write_wav(wav, samples)
    return len(samples) / (RATE * 2), peak
