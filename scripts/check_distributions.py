"""Verify FlowLLM and FlowDemo archives independently before testing their wheels."""

import argparse
import re
import tarfile
import tomllib
import zipfile
from configparser import ConfigParser
from pathlib import Path
from runpy import run_path

from packaging.utils import parse_sdist_filename, parse_wheel_filename

ROOT = Path(__file__).resolve().parents[1]


def check_contents(root: Path, package: str, metadata: str, files: dict[str, bytes]) -> None:
    """Compare an unpacked archive with the package and entry points in its source tree."""
    if any(name.startswith(f"{package}/app/") for name in files):
        raise ValueError("The framework belongs to reme-app")
    expected = {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in (root / package).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and not path.name.startswith(".")
    }
    extras = set()
    if metadata.endswith(".egg-info"):
        # setuptools also writes top-level build and project metadata to the sdist.
        expected["pyproject.toml"] = (root / "pyproject.toml").read_bytes()
        extras = {"PKG-INFO", "README.md", "LICENSE", "setup.cfg"}
    payload = {
        key: value for key, value in files.items() if key not in extras and not key.startswith(f"{metadata}/")
    }
    if payload.keys() != expected.keys():
        raise ValueError(f"Unexpected {package} contents: {sorted(payload.keys() ^ expected.keys())}")
    for path, content in expected.items():
        if payload[path] != content:
            raise ValueError(f"Mismatched packaged resource: {path}")

    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    entries = ConfigParser(interpolation=None)
    entries.optionxform = lambda optionstr: optionstr
    entries.read_string(files.get(f"{metadata}/entry_points.txt", b"").decode())
    if {group: dict(entries[group]) for group in entries.sections()} != {
        "console_scripts": project["scripts"],
        **project["entry-points"],
    }:
        raise ValueError(f"Unexpected {package} entry points in {metadata}")


def check(root: Path, package: str, tag: str | None = None) -> None:
    version = run_path(str(root / package / "_version.py"))["__version__"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError(f"Expected a three-part application version, got {version}")
    if tag is not None and tag.removeprefix("v") != version:
        raise ValueError(f"Release tag {tag} does not match application version {version}")

    dist = root / "dist"
    wheels = list(dist.glob("*.whl"))
    sources = list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1 or len(list(dist.iterdir())) != 2:
        raise ValueError(
            f"Expected only one wheel and one source archive in {dist}. Use a clean build directory."
        )

    for file, parse in ((wheels[0], parse_wheel_filename), (sources[0], parse_sdist_filename)):
        name, packaged, *_ = parse(file.name)
        # PEP 440 equality alone accepts extra trailing zeros.
        if name != package or str(packaged) != version:
            raise ValueError(f"Expected {package} {version}, got {file.name}")

    prefix = f"{package}-{version}"
    with zipfile.ZipFile(wheels[0]) as wheel:
        files = {item.filename: wheel.read(item) for item in wheel.infolist() if not item.is_dir()}
        check_contents(root, package, f"{prefix}.dist-info", files)

    with tarfile.open(sources[0]) as source:
        files = {}
        for item in source:
            if item.isdir():
                continue
            if not item.isfile() or not item.name.startswith(f"{prefix}/"):
                raise ValueError(f"Unexpected source archive member: {item.name}")
            data = source.extractfile(item)
            if data is None:
                raise ValueError(f"Unreadable source archive member: {item.name}")
            files[item.name.removeprefix(f"{prefix}/")] = data.read()
        check_contents(root, package, f"{package}.egg-info", files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="FlowLLM GitHub release tag, optionally prefixed with v")
    args = parser.parse_args()
    check(ROOT, "flowllm", args.tag)
    check(ROOT / "examples", "flowdemo")
