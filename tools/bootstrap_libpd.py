# SPDX-License-Identifier: GPL-3.0-only

"""Build the pinned, multi-instance Pure Data 0.56-2 test library."""

import argparse
from hashlib import sha256
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import tarfile
from urllib.request import urlopen

VERSION = "0.56-2"
SOURCE = "https://codeload.github.com/pure-data/pure-data/tar.gz/refs/tags/" + VERSION
DIGEST = "0771a1a627b0dc50ef3c1dcfb15d5f0357e373cdf1216422a91adedbbd8518a6"
FOLDER = "pure-data-" + VERSION


def extract(archive, target):
    if sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Pure Data source archive has an unexpected SHA-256.")
    with tarfile.open(archive, "r:gz") as package:
        for member in package:
            path = PurePosixPath(member.name)
            if not path.parts or path.parts[0] != FOLDER or ".." in path.parts:
                raise ValueError(f"Unexpected archive path: {member.name}")
            destination = target.joinpath(*path.parts)
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                destination.parent.mkdir(parents=True, exist_ok=True)
                with package.extractfile(member) as source, destination.open("xb") as out:
                    shutil.copyfileobj(source, out)
            else:
                raise ValueError(f"Unexpected archive member type: {member.name}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("build/libpd"), help="A fresh work directory.")
    cli.add_argument("--archive", type=Path, help="Use a previously downloaded official tar.gz.")
    args = cli.parse_args()
    suffix = {"Darwin": "dylib", "Linux": "so"}.get(platform.system())
    if suffix is None:
        cli.error("Use macOS or Linux, or supply your own multi-instance libpd to the audition tools.")
    args.out.mkdir(parents=True, exist_ok=False)
    archive = args.archive
    try:
        if archive is None:
            archive = args.out / "pure-data.tar.gz"
            with urlopen(SOURCE, timeout=60) as source, archive.open("xb") as out:
                shutil.copyfileobj(source, out)
        extract(archive, args.out)
        library = "libpd." + suffix
        build_dir = args.out / FOLDER / "libpd"
        # The official libpd target sets -DPDINSTANCE and -DPDTHREADS.
        subprocess.run(["make", "-s", "-j", str(min(8, os.cpu_count() or 1)), library],
                       cwd=build_dir, check=True)
        print((build_dir / library).resolve())
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        cli.exit(1, f"libpd: {error}\n")


if __name__ == "__main__":
    main()
