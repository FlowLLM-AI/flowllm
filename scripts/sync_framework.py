"""Link a local development checkout or stage the pinned framework for a build."""

import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "flowllm/app"
LOCK = ROOT / "framework.lock"
SOURCE_URL = "https://github.com/agentscope-ai/ReMe/commit/"
REQUIRED = ("__init__.py", "py.typed", "builtin/config/default.yaml", "builtin/config/managed.yaml")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def sync(source, revision=None):
    with tempfile.TemporaryDirectory(dir=TARGET.parent) as tmp:
        dest = Path(tmp) / "app"
        if revision is not None:
            if not re.fullmatch("[a-f0-9]{40}", revision):
                raise ValueError("Expected a full ReMe commit ID")
            for line in git(source, "ls-tree", "-r", revision, "--", "app", "LICENSE").splitlines():
                mode, kind, oid, name = line.decode().split(maxsplit=3)
                if kind != "blob" or mode != "100644" or "\\" in name or ".." in name.split("/"):
                    raise ValueError(f"Unexpected framework file: {name}")
                path = dest / "LICENSE" if name == "LICENSE" else Path(tmp) / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(git(source, "cat-file", "blob", oid))
            if not (dest / "LICENSE").is_file():
                raise ValueError("Framework missing LICENSE")
            (dest / "SOURCE").write_text(f"{SOURCE_URL}{revision}\n")
        else:
            if source / "app" == TARGET:
                raise ValueError("Refusing to link the framework to itself")
            dest.symlink_to(source / "app", target_is_directory=True)
        for name in REQUIRED:
            if not (dest / name).is_file():
                raise ValueError(f"Framework missing {name}")
        previous = Path(tmp) / "previous"
        if TARGET.exists() and not TARGET.is_symlink():
            marker = TARGET / "SOURCE"
            if (
                not marker.is_file()
                or marker.is_symlink()
                or not re.fullmatch(re.escape(SOURCE_URL) + "[a-f0-9]{40}", marker.read_text().strip())
                or not all((TARGET / name).is_file() for name in REQUIRED)
            ):
                raise FileExistsError(f"Refusing to replace unmanaged folder {TARGET}")
        if TARGET.exists() or TARGET.is_symlink():
            TARGET.rename(previous)
        try:
            os.replace(dest, TARGET)
        except OSError:
            if previous.exists() or previous.is_symlink():
                previous.rename(TARGET)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT.parent / "ReMe2")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--revision", help="Assemble from a full commit ID")
    mode.add_argument("--pin", action="store_true", help="Record the selected ReMe checkout for this release")
    mode.add_argument("--locked", action="store_true", help="Use the commit recorded in framework.lock")
    args = parser.parse_args()
    repo = args.source.resolve()
    revision = args.revision
    if args.pin:
        if git(repo, "status", "--porcelain", "--", "app", "LICENSE").strip():
            raise ValueError("Commit the intended ReMe framework and license before pinning a release")
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
    if args.locked:
        revision = LOCK.read_text().strip()
    sync(repo, revision)
    if args.pin:
        LOCK.write_text(revision + "\n")
