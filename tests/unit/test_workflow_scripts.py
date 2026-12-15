"""Check repository automation offline without updating tracked files."""

import shutil
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree

import pytest

from flowllm import __version__

ROOT = Path(__file__).parents[2]
SCRIPTS = ROOT / ".github/scripts"


def test_distribution_versions_and_tag_must_match_exactly(tmp_path):
    check = run_path(str(SCRIPTS / "check_distributions.py"))["check"]
    version = __version__
    wheel = tmp_path / f"flowllm-{version}-py3-none-any.whl"
    source = tmp_path / f"flowllm-{version}.tar.gz"
    wheel.touch()
    source.touch()
    check(tmp_path, version)
    check(tmp_path, version, version)
    check(tmp_path, version, "v" + version)
    with pytest.raises(ValueError, match="Release tag"):
        check(tmp_path, version, version + ".0")
    with pytest.raises(ValueError, match="three-part"):
        check(tmp_path, version + ".0")
    extra = tmp_path / f"flowllm-{version}.0.tar.gz"
    extra.touch()
    with pytest.raises(ValueError, match="clean build"):
        check(tmp_path, version)
    source.unlink()
    with pytest.raises(ValueError, match="Expected flowllm"):
        check(tmp_path, version)


def test_clone_badge_keeps_visible_and_accessible_counts_in_sync(tmp_path):
    script = tmp_path / ".github/scripts/update_clone_badge.py"
    badge = tmp_path / "docs/figure/clones.svg"
    for file in (script, badge):
        file.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / file.relative_to(tmp_path), file)
    update = run_path(str(script))["update"]
    for count in (0, 123456):
        update(count)
        image = ElementTree.parse(badge).getroot()
        assert image.get("aria-label") == image.findtext("{*}title") == f"clones/14d: {count}"
        assert image.findall(".//{*}text")[-1].text == str(count)
        right = image.findall(".//{*}rect")[-1]
        assert int(right.attrib["x"]) + int(right.attrib["width"]) == int(image.attrib["width"])
        previous = badge.read_bytes()
        update(count)
        assert badge.read_bytes() == previous

    badge.write_bytes(previous.replace(b">123456</text>", b">0</text>"))
    assert badge.read_bytes() != previous
    update(123456)
    assert badge.read_bytes() == previous
    for invalid in (True, -1, "123456", None):
        with pytest.raises(ValueError, match="clone count"):
            update(invalid)
    assert badge.read_bytes() == previous
