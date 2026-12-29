"""Keep teaching files out of releases and both News entry points in the teaching wheel."""

from pathlib import Path
from runpy import run_path

import pytest

# The CI suite runs from outside the checkout with only installed applications on sys.path.
check_contents = run_path(str(Path(__file__).resolve().parents[2] / "scripts/check_distributions.py"))[
    "check_contents"
]


@pytest.fixture
def example(tmp_path):
    (tmp_path / "flowdemo").mkdir()
    (tmp_path / "flowdemo/index.html").write_bytes(b"page")
    (tmp_path / "pyproject.toml").write_text(
        """
[project.scripts]
flowdemo = "flowdemo:FlowDemo.cli"
[project.entry-points."flowdemo.plugins"]
news = "flowdemo.plugins.news"
[project.entry-points."flowllm.plugins"]
news = "flowdemo.plugins.news"
"""
    )
    return {
        "flowdemo/index.html": b"page",
        "flowdemo.dist-info/entry_points.txt": b"""
[console_scripts]
flowdemo = flowdemo:FlowDemo.cli
[flowdemo.plugins]
news = flowdemo.plugins.news
[flowllm.plugins]
news = flowdemo.plugins.news
""",
    }


@pytest.mark.parametrize("extra", ["flowllm/__init__.py", "examples/README.md", "reme_app/config.py"])
def test_foreign_package_rejected(tmp_path, example, extra):
    check_contents(tmp_path, "flowdemo", "flowdemo.dist-info", example)
    with pytest.raises(ValueError, match="Unexpected flowdemo contents"):
        check_contents(tmp_path, "flowdemo", "flowdemo.dist-info", example | {extra: b""})


def test_missing_entry_point_rejected(tmp_path, example):
    key = "flowdemo.dist-info/entry_points.txt"
    example[key] = example[key].split(b"[flowllm.plugins]")[0]
    with pytest.raises(ValueError, match="entry points"):
        check_contents(tmp_path, "flowdemo", "flowdemo.dist-info", example)


def test_damaged_source_assets_rejected(tmp_path, example):
    example["flowdemo.egg-info/entry_points.txt"] = example.pop("flowdemo.dist-info/entry_points.txt")
    example["pyproject.toml"] = (tmp_path / "pyproject.toml").read_bytes()
    check_contents(tmp_path, "flowdemo", "flowdemo.egg-info", example)
    example["flowdemo/index.html"] = b"stale"
    with pytest.raises(ValueError, match="Mismatched packaged resource"):
        check_contents(tmp_path, "flowdemo", "flowdemo.egg-info", example)
    del example["flowdemo/index.html"]
    with pytest.raises(ValueError, match="Unexpected flowdemo contents"):
        check_contents(tmp_path, "flowdemo", "flowdemo.egg-info", example)


@pytest.mark.parametrize(
    ("foreign", "message"),
    [
        ("flowdemo/__init__.py", "Unexpected flowllm contents"),
        ("examples/flowdemo/static/index.html", "Unexpected flowllm contents"),
        ("flowllm/app/__init__.py", "The framework belongs to reme-app"),
    ],
)
def test_release_contains_no_examples_or_framework(tmp_path, foreign, message):
    with pytest.raises(ValueError, match=message):
        check_contents(tmp_path, "flowllm", "flowllm.dist-info", {foreign: b""})
