# SPDX-License-Identifier: GPL-3.0-only

"""Check isolated time, audio and knob changes in a shipped fragment shader."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def difference(before, after):
    return sum(abs(a - b) for a, b in zip(before, after)) / len(before) / 255


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("renderer", type=Path)
    cli.add_argument("fragment", type=Path)
    cli.add_argument("--params", nargs="*", type=float, default=[])
    cli.add_argument("--vary", nargs=2, type=float, metavar=("KNOB", "VALUE"), required=True)
    cli.add_argument("--clock-knob", type=int, choices=range(1, 17), metavar="INDEX",
                     help="Test a mapped 0–100 clock pulse instead of idle animation.")
    cli.add_argument("--static-idle", action="store_true",
                     help="Check the audio and selected knob on screens that rest when silent.")
    args = cli.parse_args()
    knob, high = args.vary
    if len(args.params) > 16 or knob != int(knob) or not 1 <= knob <= 16:
        cli.error("Supply at most 16 params and vary one physical knob in 1..16.")
    defaults = args.params + [0] * (16 - len(args.params))
    changed = defaults.copy()
    changed[int(knob) - 1] = high
    inputs = {
        "base": (.33, 0, 0, *defaults),
        "time": (1.39, 0, 0, *defaults),
        "audio": (.33, .86, .60, *defaults),
        "knob": (.33, 0, 0, *changed),
    }
    if args.static_idle or args.clock_knob is not None:
        del inputs["time"]
    if args.clock_knob is not None:
        pulse = defaults.copy()
        pulse[args.clock_knob - 1] = 100 if pulse[args.clock_knob - 1] < 50 else 0
        inputs["clock"] = (.33, 0, 0, *pulse)
    with TemporaryDirectory(prefix="s4-screen-") as work:
        snapshots = {}
        for name, uniforms in inputs.items():
            output = Path(work) / (name + ".ppm")
            subprocess.run([str(args.renderer.resolve()), str(args.fragment), str(output),
                            *map(str, uniforms)], check=True)
            header = b"P6\n960 315\n255\n"
            frame = output.read_bytes()
            if not frame.startswith(header) or len(frame) != len(header) + 960 * 315 * 3:
                cli.exit(1, "Unexpected preview format.\n")
            snapshots[name] = frame[len(header):]
    scores = {name: difference(snapshots["base"], snapshots[name]) for name in snapshots if name != "base"}
    for name, change in scores.items():
        print(f"{name:<5} mean RGB change {change:.6f}")
    if args.clock_knob is not None:
        # A small clock indicator should visibly change in its own pixels,
        # even when it occupies less than a thousandth of the whole screen.
        pixels = sum(abs(a - b) >= 32 for a, b in zip(snapshots["base"][::3], snapshots["clock"][::3]))
        print(f"clock changed {pixels} pixels by >=32 gray levels")
        if pixels < 8:
            cli.exit(1, "Expected a visible clock indicator. Inspect the actual preview.\n")
    if min(score for name, score in scores.items() if name != "clock") < .0005:
        cli.exit(1, "A varied input caused too little visible change. Inspect the actual preview.\n")


if __name__ == "__main__":
    main()
