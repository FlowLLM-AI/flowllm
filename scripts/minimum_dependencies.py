"""Print pip constraints for the minimum direct runtime dependencies."""

import tomllib
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]


def minimum_constraint(dependency: str) -> str:
    requirement = Requirement(dependency)
    bounds = [spec.version for spec in requirement.specifier if spec.operator in {">=", "=="}]
    if len(bounds) != 1 or bounds[0] not in requirement.specifier:
        raise ValueError(f"Expected one installable minimum version for {dependency}")
    marker = f" ; {requirement.marker}" if requirement.marker else ""
    # pip constraints must omit extras. The wheel still requests them during installation.
    return f"{requirement.name}=={bounds[0]}{marker}"


if __name__ == "__main__":
    with (ROOT / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)["project"]
    for dependency in project["dependencies"]:
        print(minimum_constraint(dependency))
