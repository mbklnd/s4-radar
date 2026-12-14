# SPDX-License-Identifier: GPL-3.0-only

"""Build and inspect the USB-shaped tree and its deterministic release ZIP."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .project import SLOTS, build_project
from .source import Device, ROOT, STEM_RE, require


def release_path(name):
    path = PurePosixPath(name)
    require(len(path.parts) >= 3 and path.parts[0] in ("PLUGINS", "PROJECTS")
            and path.as_posix() == name and "\\" not in name and ":" not in name
            and all(not part.startswith(".") for part in path.parts), f"Invalid release path {name!r}.")
    return path


def read_release(source):
    files = {}
    names = set()

    def collect(name, payload):
        release_path(name)
        require(name.casefold() not in names, f"Duplicate release path: {name}.")
        names.add(name.casefold())
        files[name] = payload

    if source.is_dir():
        bundle_prefix = f"PLUGINS/{source.name}/" if source.suffix == ".torsoplugin" else ""
        for path in sorted(source.rglob("*")):
            require(not path.is_symlink(), f"Symbolic link in stage: {path}.")
            if path.is_file():
                relative = path.relative_to(source)
                if bundle_prefix and any(part.startswith(".") for part in relative.parts):
                    continue
                collect(bundle_prefix + relative.as_posix(), path.read_bytes())
    else:
        with ZipFile(source) as archive:
            for info in archive.infolist():
                require(not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16),
                        f"Unexpected ZIP member {info.filename!r}.")
                collect(info.filename, archive.read(info))
    return files


def validate(files, schema=False):
    require(files, "Release is empty.")
    bundles = set()
    projects = {}
    for name in files:
        root, folder, *_ = release_path(name).parts
        if root == "PLUGINS":
            require(folder.endswith(".torsoplugin") and STEM_RE.fullmatch(Path(folder).stem),
                    f"Invalid bundle folder {folder}.")
            bundles.add(folder)
        elif name == f"PROJECTS/{folder}/project.json":
            require(folder.endswith(".s4project"), f"Invalid project folder {folder}.")
            projects[folder] = json.loads(files[name])
        else:
            require(f"PROJECTS/{folder}/project.json" in files, f"Project asset needs project.json: {name}.")
    for folder in bundles:
        stem = Path(folder).stem
        base = f"PLUGINS/{folder}/"
        require(base + "metadata.json" in files, f"Missing metadata in {folder}.")
        meta = json.loads(files[base + "metadata.json"])
        require(all(isinstance(meta.get(key), str) and meta[key].strip()
                    for key in ("name", "creator", "description")), f"Incomplete metadata in {folder}.")
        require(meta.get("main_plugin_file") == f"{stem}.pd", f"Mismatched audio filename in {folder}.")
        audio = files.get(base + f"{stem}.pd", b"")
        require(audio.startswith(b"#N canvas ") and audio.rstrip().endswith(b";"),
                f"Missing or invalid Pd canvas in {folder}.")
        picture = files.get(base + f"{stem}.glsl")
        if picture is not None:
            require(b"void main" in picture and b"#version" not in picture,
                    f"{folder}: expected a host-versioned fragment shader.")
    if schema:
        try:
            from jsonschema import Draft202012Validator
        except ImportError as exc:
            raise ValueError("Install requirements-test.txt in your test environment to use --schema.") from exc
        schema_bytes = (ROOT / "reference/s4project.schema.json").read_bytes()
        require(sha256(schema_bytes).hexdigest() ==
                "890eecb9af644b9f51f89cd263674fb7db3803e4d0e3ae8117d8f3748ef92031",
                "The pinned s4tools schema has changed.")
        validator = Draft202012Validator(json.loads(schema_bytes))
    for name, project in projects.items():
        if schema:
            error = next(validator.iter_errors(project), None)
            require(error is None, f"{name}: {error.json_path} {error.message}" if error else "")
        require(project.get("version") == "v14", f"{name}: expected a v14 project.")
        data = project["data"]
        scenes = data["scenes"]
        require(str(data["selected_scene"]) in scenes, f"{name}: missing starting scene.")
        for scene in scenes.values():
            require(len(scene["tracks"]) == 4, f"{name}: expected four tracks per scene.")
            for track in scene["tracks"]:
                for slot, user_index in SLOTS.items():
                    state = track.get(slot, {})
                    if state.get("selected") == user_index:
                        require(bool(state.get("user", {}).get("plugin_path")), f"{name}: empty USER {slot}.")
        for reference in plugin_paths(data):
            path = PurePosixPath(reference)
            require(path.parent.as_posix() in ("/data/PLUGINS", "/tmp/S-4/browser/PLUGINS/USER")
                    and path.name in bundles, f"{name}: pack the referenced bundle {reference}.")
    return len(bundles), len(projects)


def plugin_paths(tree):
    if isinstance(tree, dict):
        if tree.get("plugin_path"):
            yield tree["plugin_path"]
        for member in tree.values():
            yield from plugin_paths(member)
    elif isinstance(tree, list):
        for member in tree:
            yield from plugin_paths(member)


def write_zip(target, files):
    with ZipFile(target, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for name, payload in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, payload, compresslevel=9)


def build(out, project, plugin):
    require(not out.exists(), f"Use a new output directory. {out} already exists.")
    if plugin:
        manifest = {}
        devices = {stem: Device.open(stem) for stem in plugin}
    else:
        name, content, devices = build_project(project or "JUNCTION GRID")
        manifest = {name: content}
    for device in devices.values():
        manifest.update(device.files())
    validate(manifest)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".s4-build-", dir=out.parent) as temporary:
        build_root = Path(temporary) / "result"
        for name, content in manifest.items():
            leaf = build_root / "stage" / name
            leaf.parent.mkdir(parents=True, exist_ok=True)
            leaf.write_bytes(content)
        write_zip(build_root / "release.zip", manifest)
        require(not out.exists(), f"Build target appeared while compiling: {out}.")
        shutil.move(build_root, out)
    return out / "release.zip"
