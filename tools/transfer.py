# SPDX-License-Identifier: GPL-3.0-only

"""Preview, apply or restore only the named files of a staged S-4 USER release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED

ROOTS = {"PLUGINS", "PROJECTS", "SAMPLES"}
MARKER = "__torso_experimental_mode__"


def require(ok, message):
    if not ok:
        raise ValueError(str(message))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def member(name):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in name
            and path.as_posix()==name, f"Invalid release path {name}")
    require(name==MARKER or (len(path.parts)>=2 and path.parts[0] in ROOTS
            and not any(p.startswith(".") for p in path.parts)), f"Unexpected release path {name}")
    return path


def destination(root, name):
    path = root/member(name)
    require(path.resolve()==path, f"Linked path under the volume: {name}")
    require(not path.exists() or path.is_file(), f"Expected a file: {name}")
    return path


def prior(path):
    return sha(path.read_bytes()) if path.exists() else None


def check_devices(root, incoming):
    def content(n):
        return incoming[n].read_bytes() if n in incoming else destination(root,n).read_bytes()

    def references(tree):
        if isinstance(tree,dict):
            if isinstance(tree.get("plugin_path"),str) and tree["plugin_path"]:
                yield tree["plugin_path"]
            for value in tree.values():
                yield from references(value)
        elif isinstance(tree,list):
            for value in tree:
                yield from references(value)

    bundles=set()
    for n,p in incoming.items():
        parts=Path(n).parts
        if parts[0]=="PLUGINS":
            require(len(parts)>=3 and parts[1].endswith(".torsoplugin"), f"Expected a bundle folder: {n}")
            bundles.add(parts[1])
        if parts[0]=="PROJECTS" and parts[-1]=="project.json":
            require(len(parts)==3 and parts[1].endswith(".s4project"), f"Unexpected project layout: {n}")
            for reference in references(json.loads(p.read_bytes())):
                path=Path(reference)
                require(path.suffix==".torsoplugin" and path.parent.as_posix() in
                        ("/data/PLUGINS","/tmp/S-4/browser/PLUGINS/USER"), f"Unknown plug-in path: {reference}")
                bundles.add(path.name)
    for bundle in bundles:
        parent="PLUGINS/"+bundle+"/"
        meta=json.loads(content(parent+"metadata.json"))
        stem=Path(bundle).stem
        require(meta.get("main_plugin_file") in (stem+".pd",stem+".clap"), f"Check main_plugin_file in {bundle}")
        require(content(parent+meta["main_plugin_file"]), f"Empty audio patch in {bundle}")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".s4-copy-", delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        require(sha(tmp.read_bytes())==sha(data), f"Staging mismatch: {path.name}")
        os.replace(tmp, path)
        require(sha(path.read_bytes())==sha(data), f"Readback mismatch: {path.name}")
    finally:
        tmp.unlink(missing_ok=True)


def volume_id(root, fixture, modifying, uuid):
    require((root/"PROJECTS").is_dir() and (root/"SAMPLES").is_dir(), "Expected PROJECTS and SAMPLES.")
    if fixture:
        require(not root.is_relative_to("/Volumes") and root.parent!=root, "Use a new ordinary fixture folder.")
        return "fixture:"+str(root)
    info = plistlib.loads(subprocess.check_output(["diskutil","info","-plist",str(root)]))
    require(info.get("MountPoint")==str(root) and info.get("BusProtocol")=="USB"
            and info.get("FilesystemType")=="msdos" and not info.get("Internal",True), "Expected external USB FAT.")
    identity = info["VolumeUUID"]
    if modifying:
        require(uuid==identity and info.get("WritableVolume"), "Verify the writable device and supply its UUID.")
    return identity


def restore(root, backup, identity):
    with ZipFile(backup) as z:
        require(z.testzip() is None, "Damaged backup.")
        m = json.loads(z.read("manifest.json"))
        require(m["version"]==1 and m["volume"]==identity, "Backup belongs to a different volume.")
        for n, record in m["files"].items():
            require(prior(destination(root,n)) in (record["before"],record["after"]),
                    f"Later edit at {n}. Compare it with the backup before restoring.")
            if record["before"] is not None:
                require(sha(z.read("before/"+n))==record["before"], f"Damaged original: {n}")
        for n, record in reversed(list(m["files"].items())):
            path = destination(root,n)
            if prior(path)==record["before"]:
                continue
            if record["before"] is None:
                path.unlink()
            else:
                write(path,z.read("before/"+n))
        for d in sorted(m["created_dirs"],key=lambda x:len(Path(x).parts),reverse=True):
            # Validate a directory by validating a harmless descendant path.
            path = destination(root,d+"/placeholder").parent
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        for n, record in m["files"].items():
            require(prior(destination(root,n))==record["before"], f"Restore mismatch: {n}")
    print("Restored",len(m["files"]),"listed files to their previous state.")


def apply(root, stage, identity, backup, enable):
    require(stage.is_dir() and not stage.is_relative_to(root) and not root.is_relative_to(stage),
            "Stage the release in its own directory away from the volume.")
    incoming = {}
    for path in sorted(stage.rglob("*")):
        require(not path.is_symlink(), f"Linked source: {path}")
        if path.is_file() and not any(x.startswith(".") for x in path.relative_to(stage).parts):
            n = path.relative_to(stage).as_posix()
            member(n)
            require(n != MARKER, "Use --enable for the experimental marker.")
            incoming[n] = path
    require(incoming, "Release contains no installable files.")
    check_devices(root,incoming)
    if enable and not (root/MARKER).exists():
        incoming[MARKER] = None
    data = lambda p: b"" if p is None else p.read_bytes()
    records, new_dirs = {}, set()
    # Publish project descriptors after their dependent bundles and sample files.
    for n in sorted(incoming,key=lambda n:(n.endswith("/project.json"),n)):
        path=destination(root,n)
        before, after = prior(path), sha(data(incoming[n]))
        if before==after:
            continue
        records[n] = {"before":before,"after":after}
        for parent in path.parents:
            if parent == root or parent.exists():
                break
            new_dirs.add(str(parent.relative_to(root)))
        print("ADD" if before is None else "REPLACE",n)
    if not records or backup is None:
        print(len(records),"file changes;",len(incoming)-len(records),"identical. Volume UUID:",identity)
        return
    require(not backup.resolve().is_relative_to(root) and not backup.exists(), "Use a fresh off-device backup name.")
    manifest = {"version":1,"volume":identity,"files":records,"created_dirs":sorted(new_dirs)}
    backup.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(backup,"x",ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(manifest,indent=2))
        for n, rec in records.items():
            if rec["before"] is not None:
                original = destination(root,n).read_bytes()
                require(sha(original)==rec["before"], f"Changed before backup: {n}")
                z.writestr("before/"+n,original)
    with ZipFile(backup) as z:
        require(z.testzip() is None and json.loads(z.read("manifest.json"))==manifest, "Incomplete backup.")
        for n,rec in records.items():
            if rec["before"] is not None:
                require(sha(z.read("before/"+n))==rec["before"], f"Backup readback failed: {n}")
    print("Verified backup", backup)
    try:
        for n,rec in records.items():
            path = destination(root,n)
            require(prior(path)==rec["before"], f"Changed on volume: {n}")
            payload = data(incoming[n])
            require(sha(payload)==rec["after"], f"Changed in stage: {n}")
            write(path,payload)
        for n,p in incoming.items():
            require(prior(destination(root,n))==sha(data(p)), f"Final release mismatch: {n}")
    except BaseException:
        restore(root,backup,identity)
        raise
    print("Verified",len(incoming),"released files by readback.")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("volume",type=Path)
    cli.add_argument("--stage",type=Path)
    op=cli.add_mutually_exclusive_group()
    op.add_argument("--apply",type=Path,metavar="NEW_BACKUP_ZIP")
    op.add_argument("--restore",type=Path,metavar="BACKUP_ZIP")
    cli.add_argument("--uuid")
    cli.add_argument("--fixture",action="store_true")
    cli.add_argument("--enable",action="store_true")
    a=cli.parse_args()
    root=a.volume.resolve()
    identity=volume_id(root,a.fixture,bool(a.apply or a.restore),a.uuid)
    if a.restore:
        require(not a.stage and not a.enable, "Restore uses its backup manifest only.")
        restore(root,a.restore.resolve(),identity)
    else:
        require(a.stage, "Supply a clean staging directory with --stage.")
        apply(root,a.stage.resolve(),identity,a.apply,a.enable)


if __name__=="__main__":
    main()
