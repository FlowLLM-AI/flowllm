import pytest
from pydantic import ValidationError

from flowllm import Application
from flowllm.daemon import Supervisor


def test_resource_dir_is_relative_to_workspace(tmp_path):
    assert Application(workspace={"root": str(tmp_path)}).paths.resource == tmp_path / "resource"
    config = {"workspace": {"root": str(tmp_path), "resource_dir": "data/feeds"}}
    for paths in (
        Application(workspace=config["workspace"]).paths,
        Supervisor(Application, config).paths,
    ):
        assert paths.resource == tmp_path / "data/feeds"
        assert paths.daemon == tmp_path / "daemon" / paths.instance
    assert not (tmp_path / "data").exists()


@pytest.mark.parametrize("value", ["", "..", ".", "path/../../outside", "/tmp/absolute"])
def test_invalid_resource_dir(value):
    with pytest.raises(ValidationError, match="resource_dir"):
        Application(workspace={"resource_dir": value})
