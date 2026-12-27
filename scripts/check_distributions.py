"""Check the framework archives against the source version and optional release tag."""

import argparse
import re
import tarfile
import zipfile
from pathlib import Path
from runpy import run_path

from packaging.utils import parse_sdist_filename, parse_wheel_filename

ROOT = Path(__file__).resolve().parents[1]


def check(dist: Path, version: str, tag: str | None = None):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError(f"Expected a three-part framework version, got {version}")
    wheels = list(dist.glob("*.whl"))
    sources = list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError(f"Expected one wheel and one source archive in {dist}. Use a clean build directory.")

    for file, parse in ((wheels[0], parse_wheel_filename), (sources[0], parse_sdist_filename)):
        name, packaged, *_ = parse(file.name)
        # PEP 440 equality alone accepts extra trailing zeros.
        if name != "flowllm" or str(packaged) != version:
            raise ValueError(f"Expected flowllm {version}, got {file.name}")
    with zipfile.ZipFile(wheels[0]) as wheel, tarfile.open(sources[0]) as source:
        config_dir = "flowllm/app/builtin/config/"
        configs = [config_dir + name for name in ("default.yaml", "managed.yaml")]
        for prefix, members in (("", wheel.namelist()), (f"flowllm-{version}/", source.getnames())):
            packaged_configs = sorted(
                name for name in members if name.startswith(prefix + config_dir) and name.endswith(".yaml")
            )
            if packaged_configs != [prefix + path for path in configs]:
                raise ValueError(f"Unexpected framework configuration files: {packaged_configs}")

        for path in (
            "flowllm/py.typed",
            "flowllm/app/py.typed",
            "flowllm/app/SOURCE",
            "flowllm/app/LICENSE",
            *configs,
        ):
            expected = (ROOT / path).read_bytes()
            archived = source.extractfile(f"flowllm-{version}/{path}")
            if archived is None or archived.read() != expected or wheel.read(path) != expected:
                raise ValueError(f"Missing or mismatched packaged resource: {path}")
    if tag is not None and tag.removeprefix("v") != version:
        raise ValueError(f"Release tag {tag} does not match framework version {version}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="GitHub release tag, optionally prefixed with v")
    args = parser.parse_args()
    check(ROOT / "dist", run_path(str(ROOT / "flowllm/_version.py"))["__version__"], args.tag)
