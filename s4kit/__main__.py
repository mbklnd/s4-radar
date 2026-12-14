# SPDX-License-Identifier: GPL-3.0-only

"""Run with python3 -m s4kit from the repository root."""

import argparse
from hashlib import sha256
from pathlib import Path
import shutil
from zipfile import BadZipFile

from .release import build, read_release, validate
from .source import Device, PLUGIN_DIR, STEM_RE, json_bytes, require


TEMPLATES = {"effect": "RIME-Harp2", "instrument": "KNOT-Orbit3", "drums": "JunctionSix"}


def new_device(kind, stem, name, creator):
    require(STEM_RE.fullmatch(stem), "Use 1–36 ASCII letters, digits, dashes or underscores for the stem.")
    require(not any(path.name.casefold() == stem.casefold() for path in PLUGIN_DIR.iterdir()),
            f"{stem}: source already exists.")
    template = Device.open(TEMPLATES[kind])
    target = PLUGIN_DIR / stem
    require(all(text is None or text.strip() for text in (name, creator)), "Supply a nonempty name and creator.")
    shutil.copytree(template.folder, target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "README.md"))
    spec = dict(template.spec, name=name or stem, creator=creator or "Your name")
    (target / "device.json").write_bytes(json_bytes(spec))
    print(f"Created {target.relative_to(PLUGIN_DIR.parent)}. Edit device.json, dsp.py and picture.glsl.")


def main():
    cli = argparse.ArgumentParser(description="Build, scaffold and verify vanilla Pd USER releases for the S4.")
    commands = cli.add_subparsers(dest="command", required=True)

    make = commands.add_parser("build", help="Compile an example or your own pack.")
    source = make.add_mutually_exclusive_group()
    source.add_argument("--project", help="Project recipe name. Default is JUNCTION GRID.")
    source.add_argument("--plugin", action="append", help="A plug-in source stem. Repeat for a plug-in-only pack.")
    make.add_argument("--out", type=Path, default=Path("build/demo"), help="A new output folder.")

    inspect = commands.add_parser("verify", help="Check a plug-in folder, a stage folder or a release ZIP.")
    inspect.add_argument("release", type=Path)
    inspect.add_argument("--schema", action="store_true", help="Validate projects against the pinned v14 schema.")

    listen = commands.add_parser("audition", help="Render the packaged sample-free performance to stereo WAV.")
    listen.add_argument("release", type=Path)
    listen.add_argument("--libpd", type=Path, required=True)
    listen.add_argument("--wav", type=Path, required=True)
    listen.add_argument("--bars", type=int, default=2, help="Bars per scene.")
    listen.add_argument("--bpm", type=int, help="Override the supplied clock for testing.")

    scaffold = commands.add_parser("new", help="Make an editable copy of RIME, KNOT or JunctionSix.")
    scaffold.add_argument("kind", choices=tuple(TEMPLATES))
    scaffold.add_argument("stem")
    scaffold.add_argument("--name")
    scaffold.add_argument("--creator")

    args = cli.parse_args()
    try:
        if args.command == "build":
            path = build(args.out, args.project, args.plugin)
            print(f"Stage     {args.out / 'stage'}\nRelease   {path}\nSHA-256   {sha256(path.read_bytes()).hexdigest()}")
        elif args.command == "verify":
            devices, projects = validate(read_release(args.release), args.schema)
            print(f"Verified {devices} Pd bundle(s), {projects} v14 project(s)"
                  + (" against the pinned schema." if args.schema else " and their release paths."))
        elif args.command == "audition":
            from .audition import audition
            duration, peak = audition(args.release, args.libpd, args.wav, args.bars, args.bpm)
            print(f"{args.wav}   {duration:.2f} s, peak {peak:.3f}")
        else:
            new_device(args.kind, args.stem, args.name, args.creator)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as error:
        cli.exit(1, f"s4kit: {error}\n")


if __name__ == "__main__":
    main()
