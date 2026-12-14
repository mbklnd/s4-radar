# SPDX-License-Identifier: GPL-3.0-only
"""Run the exact JUNCTION GRID release in multi-instance libpd."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json, math, os, unittest
from s4kit.project import stereo_wave

from s4kit.host import Engine, silence
from s4kit.release import build, validate, read_release
from s4kit.source import Device

STEM = "JunctionSix"
PROJECT = "JUNCTION GRID"


def hear(d, blocks=375):
    b = d.process(silence(blocks * 64))
    assert all(map(math.isfinite, b)) and max(map(abs, b)) < 1
    return max(map(abs, b))


def fresh(d):
    for p in Device.open(STEM).params:
        d.pair(p.label, 0)
    for action in Device.open(STEM).actions:
        d.button(action.label, 0)
    d.play(False)
    assert hear(d, 225) < 1e-5


@unittest.skipUnless(os.getenv("S4_LIBPD"), "Set S4_LIBPD for real audio tests.")
class JunctionSix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        folder = Path(tmp.name) / "out"
        files = read_release(build(folder, PROJECT, None))
        assert validate(files) == (3, 1)
        if os.getenv("GRID_ZIP"):
            assert read_release(Path(os.environ["GRID_ZIP"])) == files
        cls.doc = json.loads(files["PROJECTS/JUNCTION GRID.s4project/project.json"])
        cls.stage = folder / "stage"
        cls.pd = cls.stage / "PLUGINS" / (STEM + ".torsoplugin") / (STEM + ".pd")
        cls.engine = Engine(os.environ["S4_LIBPD"])

    def test_fresh_all_zero_transport(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            lanes = [d.bind("grid-" + str(i), True) for i in range(6)]
            steps = d.bind("step", True)
            d.play(True)
            for _ in range(4):
                d.play(True)
                self.assertGreater(hear(d), 0.01)
            self.assertEqual([len(d.values[x]) for x in lanes], [4, 2, 7, 2, 3, 1])
            self.assertEqual(d.values[steps], list(range(16)))
            d.play(False)
            hear(d, 750)
            self.assertLess(hear(d), 0.0001)
            self.assertEqual(len(d.values[steps]), 16)
            d.play(True)
            self.assertGreater(hear(d, 40), 0.01)
            self.assertEqual(d.values[steps][-1], 0)
            d.check()

    def test_stopped_triangle_and_six_midi_keys(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            step = d.bind("step", True)
            d.button("Fill", 1)
            self.assertGreater(hear(d), 0.02)
            d.button("Fill", 0)
            self.assertGreater(hear(d), 0.02)
            for channel in (1, 2, 3, 4):
                for note in (36, 38, 42, 46, 37, 51):
                    d.note(note, 100, channel)
                    self.assertGreater(hear(d, 200), 0.005)
                    d.note(note, 0, channel)
                    hear(d, 750)
                    self.assertLess(hear(d, 50), 0.0001)
            self.assertFalse(d.values.get(step))
            d.check()

    def test_rest_and_stopped_soundcheck(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            for c in Device.open(STEM).params[:6]:
                d.pair(c.label, 1)
            d.play(True)
            d.button("Fill", 1)
            self.assertLess(hear(d, 1500), 1e-6)
            d.play(False)
            d.button("Fill", 0)
            self.assertGreater(hear(d, 100), 0.01)
            d.check()

    def test_mapping_panel_and_presets(self):
        spec = Device.open(STEM)
        with self.engine.open(self.pd) as d:
            for receiver, controls in (("_torso_param", spec.params), ("_torso_action", spec.actions)):
                expected = {(c.label, k): v for c in controls for k, v in c.fields()}
                self.assertEqual(d.fields[receiver], expected)
        self.assertEqual([c.label for c in spec.params][-1], "Decay")
        self.assertFalse({"Clock", "BPM"} & {c.label for c in spec.params})
        presets = json.loads((spec.folder / "presets.json").read_bytes())
        for i, row in enumerate(presets):
            track = self.doc["data"]["scenes"][str(i)]["tracks"][0]
            user = track["material"]["user"]
            self.assertEqual([user[f"param{x + 1}"]["value"] for x in range(16)], row["values"])
            self.assertEqual([user[f"action{x + 1}"]["value"] for x in range(4)], row["actions"])
            self.assertEqual(track["modulator4"], stereo_wave())
            self.assertEqual(
                track["modulator_mappings"]["material"]["user"],
                {"param16": {"3": {"mode": 0, "value": 0.02}}},
            )

    def test_stereo_edges_through_a_full_decay_sweep(self):
        # Model the mapped stereo square, including clipped endpoints and
        # equal intermediate frames. At 48 kHz one libpd block is 1/750 s.
        for bpm in (24, 90, 120, 137, 150, 284):
            with self.subTest(bpm=bpm), self.engine.open(self.pd) as d:
                fresh(d)
                steps = d.bind("step", True)
                dt = d.bind("sixteenth-ms", True)
                d.pair("Decay", 52, 48)
                d.play(True)
                last = 0
                for i in range(32):
                    delta = 2 if i % 2 == 0 else -2
                    for x in [50, *range(0, 102, 2), *range(100, -2, -2)]:
                        d.pair("Decay", min(100, max(0, x + delta)), min(100, max(0, x - delta)))
                    d.play(True)
                    d.pair("Decay", 50)
                    end = round((i + 1) * 11250 / bpm)
                    hear(d, end - last)
                    last = end
                    self.assertEqual(d.values[steps], list(range(i + 1)))
                self.assertAlmostEqual(d.values[dt][-1], 15000 / bpm, delta=1.35)
                d.play(False)
                d.pair("Decay", 10)
                d.play(True)
                hear(d, 375)
                self.assertEqual(d.values[steps][-4:], [0, 1, 2, 3])
                d.check()

    def test_control_recovers_every_setting_including_clipped_endpoints(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            value = d.bind("Decay", True)
            d.pair("Decay", 50)
            for x in range(0, 102, 2):
                for sign in (1, -1):
                    d.pair("Decay", min(100, max(0, x + 2 * sign)), min(100, max(0, x - 2 * sign)))
                    self.assertEqual(d.values[value][-1], x)
            d.check()

    def test_first_pulse_after_play_and_live_tempo_changes(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            steps = d.bind("step", True)
            dt = d.bind("sixteenth-ms", True)
            d.play(True)
            hear(d, 6)
            d.pair("Decay", 52, 48)
            for i, blocks in enumerate([125, 75, 90, 50] * 4):
                hear(d, blocks)
                sign = 1 if i % 2 else -1
                d.pair("Decay", 50 + 2 * sign, 50 - 2 * sign)
                self.assertEqual(d.values[steps], list(range(i + 2)))
                if i:
                    self.assertAlmostEqual(d.values[dt][-1], blocks * 64 / 48, places=2)
            d.play(False)
            hear(d, 1600)
            self.assertLess(hear(d, 100), 1e-5)
            d.check()

    def test_mono_sweep_never_advances_playback(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            steps = d.bind("step", True)
            d.play(True)
            for i in range(1500):
                d.pair("Decay", i % 101)
                d.process(silence())
            self.assertEqual(d.values[steps], list(range(16)))
            d.check()

    def test_decay_audio_each_drum(self):
        # Check a late window, after the initial attack, on every MIDI voice.
        for note in (36, 38, 42, 46, 37, 51):
            levels = []
            with self.subTest(note=note), self.engine.open(self.pd) as d:
                fresh(d)
                for decay in (0, 50, 100):
                    d.pair("Decay", decay)
                    d.note(note, 110)
                    b = d.process(silence(210 * 64))
                    d.note(note, 0)
                    self.assertTrue(0.005 < max(map(abs, b)) < 1)
                    levels.append(sum(x * x for x in b[48 * 2 * 48 :]))
                    hear(d, 1800)
                self.assertLess(levels[0], levels[1])
                self.assertLess(levels[1], levels[2])
                d.check()

    def test_kit_sound_extremes(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            for ctl in Device.open(STEM).params[:6]:
                d.pair(ctl.label, 17)
            for kit in range(4):
                d.button("Kit", kit)
                for sound in range(4):
                    d.button("Sound", sound)
                    for v in (0, 100):
                        d.pair("Decay", v)
                        d.play(True)
                        self.assertGreater(hear(d, 375), 0.02)
                        d.play(False)
            d.check()

    def test_fill_and_stop_while_swung(self):
        with self.engine.open(self.pd) as d:
            fresh(d)
            d.button("Swing", 3)
            armed = d.bind("armed", True)
            hit = d.bind("hit-1", True)
            d.play(True)
            d.button("Fill", 1)
            hear(d, 820)
            self.assertEqual(d.values[armed], [0, 1, 0])
            # The one-beat fill marked 4..7 should sound snares on 5,6,7.
            self.assertGreaterEqual(len(d.values[hit]), 4)
            d.play(False)
            d.pair("Snare", 17)
            d.play(True)
            hear(d, 96)
            count = len(d.values[hit])
            d.play(False)
            hear(d, 160)
            self.assertEqual(len(d.values[hit]), count)
            d.check()
