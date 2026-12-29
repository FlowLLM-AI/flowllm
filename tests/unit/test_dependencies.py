"""Verify the framework dependency and the standalone example."""

import tomllib
from pathlib import Path
from runpy import run_path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[2]


def test_framework_dependencies(capsys):
    run_path(str(ROOT / "scripts/minimum_dependencies.py"), run_name="__main__")
    constraints = capsys.readouterr().out.splitlines()
    assert all(not Requirement(line).extras for line in constraints)

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    packages = {req.name: req for req in map(Requirement, project["dependencies"])}
    runtime = packages["reme-app"]
    assert not runtime.extras
    assert {"reme-ai", "reme-engine"}.isdisjoint(packages)
    (pin,) = runtime.specifier
    assert pin.operator == "=="
    assert str(runtime) in constraints
    (agents,) = map(Requirement, project["optional-dependencies"]["agents"])
    assert agents.name == runtime.name
    assert agents.extras == {"agents"}
    assert agents.specifier == runtime.specifier
    example = tomllib.loads((ROOT / "examples/pyproject.toml").read_text(encoding="utf-8"))["project"]
    requirements = {req.name: req for req in map(Requirement, example["dependencies"])}
    assert {"reme-app", "reme-ai", "reme-engine"}.isdisjoint(requirements)
    assert run_path(str(ROOT / "flowllm/_version.py"))["__version__"] in requirements["flowllm"].specifier
