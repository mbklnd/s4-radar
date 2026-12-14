# SPDX-License-Identifier: GPL-3.0-only

"""Exercise the compiled starter, optionally including the packaged DSP."""

from array import array
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from s4kit.__main__ import TEMPLATES, new_device
from s4kit.audition import render_scene
from s4kit.project import quarter_wave, stereo_wave, user_slot
from s4kit.pd import Control
from s4kit.host import BLOCK, Engine, RATE, silence
from s4kit.release import build, read_release, validate
from s4kit.source import Device, ROOT

KNOT = "KNOT-Orbit3"
JUNCTION = "JunctionSix"
RIME = "RIME-Harp2"


def bundle(stage, stem):
    return stage / "PLUGINS" / (stem + ".torsoplugin") / (stem + ".pd")


class StarterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = TemporaryDirectory(prefix="s4-tests-")
        cls.addClassCleanup(work.cleanup)
        cls.root = Path(work.name)
        cls.release = build(cls.root / "example", None, None)
        cls.stage = cls.root / "example" / "stage"

    def test_release_reproducible_and_references_resolve(self):
        second = build(self.root / "repeat", "JUNCTION GRID", None)
        self.assertEqual(self.release.read_bytes(), second.read_bytes())
        files = read_release(self.release)
        self.assertEqual(files, read_release(self.stage))
        self.assertEqual(validate(files), (3, 1))
        files.pop("PLUGINS/KNOT-Orbit3.torsoplugin/KNOT-Orbit3.pd")
        with self.assertRaisesRegex(ValueError, "Pd canvas"):
            validate(files)

    def test_verify_unpacked_plugin_folder(self):
        packaged = bundle(self.stage, RIME).parent
        expected = {name: content for name, content in read_release(self.release).items()
                    if name.startswith(f"PLUGINS/{packaged.name}/")}
        with TemporaryDirectory(dir=self.root) as folder:
            unpacked = Path(folder) / packaged.name
            shutil.copytree(packaged, unpacked)
            (unpacked / ".DS_Store").write_bytes(b"desktop metadata")
            self.assertEqual(read_release(unpacked), expected)
            self.assertEqual(validate(read_release(unpacked)), (1, 0))

    def test_scoped_transfer_and_restore(self):
        volume = self.root / "fake-volume"
        (volume / "PROJECTS").mkdir(parents=True)
        backup = self.root / "before.zip"
        (volume / "SAMPLES").mkdir()
        sentinel = volume / "SAMPLES" / "keep.wav"
        sentinel.write_bytes(b"unrelated")
        old_path = bundle(volume, RIME)
        old_path.parent.mkdir(parents=True)
        old_path.write_bytes(b"previous audio")
        helper = [sys.executable, "-B", str(ROOT / "tools" / "transfer.py"), str(volume), "--fixture"]
        plan = ["--stage", str(self.stage), "--enable"]
        preview = subprocess.run([*helper, *plan], check=True, capture_output=True, text=True)
        self.assertIn("REPLACE PLUGINS/RIME-Harp2", preview.stdout)
        self.assertEqual(old_path.read_bytes(), b"previous audio")
        self.assertFalse((volume / "__torso_experimental_mode__").exists())
        subprocess.run([*helper, *plan, "--apply", str(backup)], check=True, capture_output=True)
        self.assertEqual(old_path.read_bytes(), bundle(self.stage, RIME).read_bytes())
        self.assertTrue((volume / "__torso_experimental_mode__").is_file())
        subprocess.run([*helper, "--restore", str(backup)], check=True, capture_output=True)
        self.assertEqual(old_path.read_bytes(), b"previous audio")
        self.assertEqual(sentinel.read_bytes(), b"unrelated")
        self.assertFalse(bundle(volume, KNOT).parent.exists())
        self.assertFalse((volume / "__torso_experimental_mode__").exists())

    def test_scene_instruments_and_clock_paths(self):
        doc = json.loads(read_release(self.release)["PROJECTS/JUNCTION GRID.s4project/project.json"])
        self.assertEqual(doc["data"]["tempo"], 120)
        scenes = doc["data"]["scenes"]
        self.assertEqual(len(scenes), 8)
        for scene in scenes.values():
            drums, synth, *spare = scene["tracks"]
            self.assertTrue(all("user" not in track["material"] for track in spare))
            for track, stem in [(drums, JUNCTION), (synth, KNOT)]:
                state = track["material"]["user"]
                self.assertEqual(state["plugin_path"], f"/data/PLUGINS/{stem}.torsoplugin")
                self.assertEqual(state["param16"]["value"], 50 if stem == JUNCTION else 0)
                self.assertEqual(track["modulator4"], stereo_wave() if stem == JUNCTION else quarter_wave())
                depth = {"value": .02, "mode": 0} if stem == JUNCTION else {"value": 1, "mode": 1}
                self.assertEqual(track["modulator_mappings"]["material"]["user"], {"param16": {"3": depth}})
            harp = synth["color"]["user"]
            self.assertEqual(harp["plugin_path"], f"/data/PLUGINS/{RIME}.torsoplugin")
            self.assertEqual(synth["material"]["user"]["action1"]["value"], 1)
            self.assertEqual(harp["param1"]["value"], synth["material"]["user"]["param9"]["value"])
        with self.assertRaisesRegex(ValueError, "clock requires"):
            user_slot("color", Device.open(RIME), {"clock": True}, 120)

    def test_clock_uses_declared_index_and_keeps_legacy_support(self):
        def route(*controls):
            dev = SimpleNamespace(stem="TEST", params=controls, actions=[])
            return user_slot("material", dev, {"clock": True}, 132)

        for control in [Control("Clock", 3, 20, 0, 100), Control("Beat", 7, 20, 0, 100)]:
            other = [] if control.label == "Clock" else [Control("BPM", 2, 100, 24, 284)]
            slot, mapping = route(control, *other)
            name = f"param{control.index + 1}"
            self.assertEqual(mapping, {"user": {name: {"3": {"value": 1, "mode": 1}}}})
            self.assertEqual(slot["user"][name]["value"], 0)
            if other:
                self.assertEqual(slot["user"]["param3"]["value"], 132)
        with self.assertRaisesRegex(ValueError, "numeric range"):
            route(Control("Clock", 3, 0, 0, 1))

    def test_junction_rejects_old_routing_and_keeps_saved_decay(self):
        device = Device.open(JUNCTION)
        with self.assertRaisesRegex(ValueError, "stereo_sync"):
            user_slot("material", device, {"clock": True}, 120)
        with self.assertRaisesRegex(ValueError, "stereo_sync"):
            user_slot("material", Device.open(KNOT), {"stereo_sync": True}, 120)
        for decay in (0, 28, 100):
            config = {"stereo_sync": True, "params": {"Decay": decay}}
            slot, route = user_slot("material", device, config, 120)
            self.assertEqual(slot["user"]["param16"]["value"], decay)
            self.assertEqual(route["user"]["param16"]["3"], {"value": .02, "mode": 0})

    def test_new_device_templates(self):
        with TemporaryDirectory(dir=self.root) as scratch:
            plugins = Path(scratch) / "plugins"
            for template in TEMPLATES.values():
                shutil.copytree(ROOT / "plugins" / template, plugins / template)
            with patch("s4kit.__main__.PLUGIN_DIR", plugins), patch("s4kit.source.PLUGIN_DIR", plugins):
                for kind, template in TEMPLATES.items():
                    name = f"TEST-{kind}"
                    new_device(kind, name, None, "Guest")
                    device = Device.open(name)
                    self.assertEqual(device.spec["creator"], "Guest")
                    self.assertEqual(device.spec["name"], name)
                    if kind == "drums":
                        _, route = user_slot("material", device, {"stereo_sync": True}, 120)
                        self.assertEqual(route["user"]["param16"]["3"], {"value": .02, "mode": 0})
                    device_files = device.files()
                    self.assertEqual(validate(device_files), (1, 0))
                    self.assertEqual(device_files[f"PLUGINS/{name}.torsoplugin/{name}.pd"],
                                     bundle(self.stage, template).read_bytes())
                    with self.assertRaisesRegex(ValueError, "already exists"):
                        new_device(kind, name.lower(), None, None)

    def test_example_presets_match_panels(self):
        for stem, count in ((KNOT, 6), (JUNCTION, 8), (RIME, 6)):
            dev = Device.open(stem)
            rows = json.loads((dev.folder / "presets.json").read_bytes())
            self.assertEqual(len(rows), count)
            for fields, key in [(dev.params, "values"), (dev.actions, "actions")]:
                self.assertEqual(rows[0][key], [field.default for field in fields])
                for row in rows:
                    for field, val in zip(fields, row[key], strict=True):
                        self.assertTrue(field.accepts(val), f"{stem}: {row['name']} {field.label}")


def render(device, seconds):
    frames = round(seconds * 48000 / 64) * 64
    inputs = array("f", [0]) * (2 * frames)
    return device.process(inputs)


def level(buf):
    return math.sqrt(sum(v * v for v in buf) / len(buf))


def source():
    # Different pitches on the two channels also expose swapped stereo paths.
    return array("f", (.31 * math.sin(math.tau * hz * i / 48000)
                       for i in range(48000) for hz in (165, 1140)))


@unittest.skipUnless(os.getenv("S4_LIBPD"), "Set S4_LIBPD to exercise real Pd audio.")
class AudioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = TemporaryDirectory(prefix="s4-audio-")
        cls.addClassCleanup(work.cleanup)
        out = Path(work.name) / "example"
        cls.release = build(out, None, None)
        cls.stage = out / "stage"
        cls.engine = Engine(os.environ["S4_LIBPD"])

    def open_patch(self, stem):
        return self.engine.open(bundle(self.stage, stem))

    def test_midi_instance_isolation(self):
        with self.open_patch(KNOT) as a, self.open_patch(KNOT) as b:
            a.note(60, 113)
            self.assertGreater(level(render(a, .2)), .01)
            self.assertEqual(level(render(b, .2)), 0)
            a.note(60, 0)
            a.check()
            b.check()

    def test_all_scenes_in_real_audio(self):
        files = read_release(self.release)
        project = json.loads(files["PROJECTS/JUNCTION GRID.s4project/project.json"])
        for scene in project["data"]["scenes"]:
            with self.subTest(scene=scene):
                buf = render_scene(self.engine, self.stage, project, scene, 1)
                self.assertEqual(len(buf), 4 * RATE)
                self.assertTrue(all(map(math.isfinite, buf)))
                self.assertGreater(level(buf), .01)
                self.assertLess(max(map(abs, buf)), 1)

    def test_lilt_and_variations(self):
        lines = []
        for figure in range(4):
            with self.open_patch(KNOT) as synth:
                self.check_panel(synth, KNOT)
                voices = [synth.bind(f"voice{i}", True) for i in range(4)]
                ticks = synth.bind("step", True)
                synth.button("Mode", 1)
                synth.pair("Figure", figure)
                synth.play(True)
                for n in range(64):
                    synth.pair("Clock", 100 if n % 2 == 0 else 0)
                    buf = render(synth, (188 if n % 2 == 0 else 187) * 64 / 48000)
                    self.assertTrue(math.isfinite(level(buf)))
                self.assertEqual(synth.values[ticks], list(range(128)))
                notes = tuple(tuple(synth.values[v]) for v in voices)
                self.assertNotIn(notes, lines)
                lines.append(notes)
                self.assertTrue(all((note - 50) % 12 in {0, 2, 3, 5, 7, 8, 10}
                                    for voice in notes for note in voice))
                if figure == 0:
                    self.assertEqual(sum(map(len, notes)), 45)
                    self.assertEqual([v[0] for v in notes], [38, 57, 60, 62])
                    self.assertEqual(notes[0][-1], 62)
                synth.check()

    def test_notes_and_clock(self):
        with self.open_patch(KNOT) as synth:
            self.check_panel(synth, KNOT)
            synth.button("Halo", 0)
            synth.pair("Tail", 0)
            render(synth, .1)
            for pitch in [50, 57, 60, 65]:
                synth.note(pitch, 100)
            self.assertGreater(level(render(synth, .3)), .01)
            for pitch in [50, 57, 60, 65]:
                synth.note(pitch, 0)
            self.assertLess(level(render(synth, .3)[-2000:]), .0001)
            synth.check()

    def test_knot_project_edges_only(self):
        with self.open_patch(KNOT) as inst:
            tempo = inst.bind("tempo", True)
            ticks = inst.bind("step", True)
            inst.button("Mode", 1)
            inst.play(True)
            render(inst, .8)
            self.assertFalse(inst.values.get(ticks))
            for interval in (.5, .5, .4, .4):
                inst.pair("Clock", 100)
                inst.play(True)
                render(inst, .02)
                inst.pair("Clock", 100)
                inst.pair("Clock", 0)
                render(inst, interval - .02)
            self.assertEqual(inst.values[tempo][-1], 150)
            render(inst, 1)
            self.assertEqual(inst.values[ticks], list(range(16)))
            inst.pair("Clock", 100)
            inst.play(False)
            render(inst, .7)
            self.assertEqual(inst.values[ticks][-1], 16)
            inst.play(True)
            render(inst, .02)
            self.assertEqual(inst.values[ticks][-1], 0)
            inst.check()


    def test_euclidean_lanes_and_fill(self):
        names = ("Kick", "Snare", "Closed", "Open", "Rim", "Metal")
        with self.open_patch(JUNCTION) as drums:
            self.check_panel(drums, JUNCTION)
            taps = [drums.bind("grid-" + str(i), True) for i in range(6)]
            armed = drums.bind("armed", True)
            # 7 / 16, 16 / 9, 11 / 11 in the paired choice lists.
            for key, val in zip(("Drums", "Hats", "Perc"), (39, 22, 5)):
                drums.pair(key, val)
            lengths = (7, 16, 16, 9, 11, 11)
            for i, lane in enumerate(names):
                drums.pair(lane, i + 2)
                drums.pair(lane+"Rot", i + 3)
            drums.play(True)
            heard = [[] for _ in names]
            for step in range(32):
                delta = 2 if step % 2 == 0 else -2
                drums.pair("Decay", 50 + delta, 50 - delta)
                render(drums, (94 if step % 4 != 3 else 93) / 750)
                for lane, tap in enumerate(taps):
                    if len(drums.values.get(tap, [])) > len(heard[lane]):
                        heard[lane].append(step)
            for i, length in enumerate(lengths):
                wanted = [s for s in range(32) if ((s-i-2) % length)*(i+1) % length < i+1]
                self.assertEqual(heard[i], wanted, names[i])
            drums.button("Fill", 1)
            for step in range(12):
                delta = 2 if step % 2 == 0 else -2
                drums.pair("Decay", 50 + delta, 50 - delta)
                render(drums, .125)
            self.assertEqual(drums.values[armed][-3:], [1, 0, 0])
            drums.check()

    def test_spectral_hold_dry_and_bypass(self):
        signal = source()
        with self.open_patch(RIME) as fx:
            self.check_panel(fx, RIME)
            for side in range(2):
                fx.pair("Dry", 100 * (1 - side), 100 * side)
                render(fx, .1)
                processed = fx.process(signal)
                self.assertEqual(processed[side::2], signal[side::2])
                self.assertNotEqual(processed[1-side::2], signal[1-side::2])
            fx.pair("Dry", 0)
            fx.process(signal)
            fx.button("Hold", 1)
            self.assertGreater(level(render(fx, 2)[-9600:]), .01)
            fx.pair("Chord", 4)
            fx.button("Invert", 1)
            self.assertGreater(level(render(fx, 1)[-9600:]), .01)
            fx.button("Bypass", 1)
            render(fx, .1)
            self.assertEqual(fx.process(signal), signal)
            fx.button("Hold", 0)
            fx.button("Bypass", 0)
            self.assertLess(level(render(fx, 3)[-2000:]), .0001)
            fx.check()

    def test_presets(self):
        signal = source()
        for stem in (KNOT, JUNCTION, RIME):
            dev = Device.open(stem)
            spec = dev.spec
            for preset in json.loads((dev.folder / "presets.json").read_bytes()):
                with self.subTest(name=preset["name"]), self.open_patch(stem) as device:
                    for param, value in zip(spec["params"], preset["values"], strict=True):
                        device.pair(param["label"], value)
                    for button, value in zip(spec["actions"], preset["actions"], strict=True):
                        device.button(button["label"], value)
                    render(device, .1)
                    if stem in (KNOT, JUNCTION):
                        if stem == KNOT:
                            device.button("Mode", 1)
                        device.play(True)
                        buf = array("f")
                        if stem == JUNCTION:
                            buf.extend(render(device, 2))
                        else:
                            for _ in range(4):
                                device.pair("Clock", 100)
                                device.pair("Clock", 0)
                                buf.extend(render(device, .5))
                    else:
                        device.pair("Dry", 0)
                        buf = device.process(signal)
                    self.assertGreater(level(buf), .001)
                    self.assertLess(max(map(abs, buf)), 1)
                    device.check()

    def check_panel(self, instance, stem):
        device = Device.open(stem)
        for receiver, controls in (("_torso_param", device.params), ("_torso_action", device.actions)):
            expected = {(control.label, key): val for control in controls for key, val in control.fields()}
            self.assertEqual(instance.fields[receiver], expected)


if __name__ == "__main__":
    unittest.main()
