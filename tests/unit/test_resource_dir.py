import pytest
from pydantic import ValidationError

from flowllm import Application
from flowllm.daemon import Supervisor


def test_resource_dir_is_relative_to_workspace(tmp_path):
    assert Application(workspace_dir=str(tmp_path)).paths.resource == tmp_path / "resource"
    config = {"workspace_dir": str(tmp_path), "resource_dir": "data/feeds"}
    for paths in (
        Application(workspace_dir=str(tmp_path), resource_dir="data/feeds").paths,
        Supervisor(Application, config).paths,
    ):
        assert paths.resource == tmp_path / "data/feeds"
        assert paths.daemon == tmp_path / "daemon"
    assert not (tmp_path / "data").exists()


@pytest.mark.parametrize("value", ["", "..", ".", "path/../../outside", "/tmp/absolute"])
def test_invalid_resource_dir(value):
    with pytest.raises(ValidationError, match="resource_dir"):
        Application(resource_dir=value)
