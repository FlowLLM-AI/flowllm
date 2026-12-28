"""The two sample applications share deployment fields and own their component bindings."""

import pytest
from reme.app import RuntimePlan

from flowdemo import FlowDemo
from flowllm import FlowLLM


@pytest.mark.parametrize(("application", "kind"), [(FlowLLM, "machine"), (FlowDemo, "greeter")])
def test_workspace_contract(tmp_path, application, kind):
    workspace = {"root": "data", "resource_dir": "inputs", "state_root": "local", "instance": "demo"}
    plan = application.plan({"workspace": workspace}, launch=tmp_path)
    restored = RuntimePlan.restore(application, plan.payload)
    assert restored.paths.resource == tmp_path / "data/inputs"
    assert restored.paths.logs == tmp_path / "local/logs/demo"
    assert restored.config.components[kind] == plan.config.components[kind]
    with pytest.raises(ValueError, match="app"):
        application.plan({"app": {"resource_dir": "inputs"}})
    with pytest.raises(ValueError, match="session_dir"):
        application.plan({"workspace": {"session_dir": "daily"}})
