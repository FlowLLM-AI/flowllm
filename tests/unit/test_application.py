"""Application identity, plugin selection and workspace isolation."""

import subprocess
import sys
from importlib.metadata import version

import pytest

from flowdemo import FlowDemo
from flowllm import FlowLLMApp, RuntimePlan, __version__


@pytest.mark.parametrize("name", ["flowllm", "flowdemo"])
def test_plugin_imports_in_fresh_process(tmp_path, name):
    script = """
import logging, os, sys
root = logging.getLogger()
before = dict(os.environ), root.level, root.handlers.copy()
name = sys.argv[1]
if name == "flowllm":
    from flowllm import FlowLLMApp as Host
    from flowllm.core import FlowLLMApp
    assert Host is FlowLLMApp
    default = "machine"
else:
    from flowdemo import FlowDemo as Host
    default = "greeting"

empty = Host.plan({"plugins": []})
assert not empty.plugins.loaded
assert {"greet", "languages", "machine_status", "news_report"}.isdisjoint(empty.config.jobs)
assert not any(module.startswith(("flowllm.plugins.", "flowdemo.plugins.")) for module in sys.modules)
loaded = Host.plan({}).plugins.loaded
assert list(loaded) == [default]
assert loaded[default]["module"] == f"{name}.plugins.{default}"
assert {"reme", "reme_engine", "flowdemo.plugins.news"}.isdisjoint(sys.modules)
if name == "flowllm":
    assert {"flowdemo", "flowllm.plugins.machine.components.machine.gpu"}.isdisjoint(sys.modules)

assert Host.plan({"plugins": ["news"]}).plugins.loaded["news"]["module"] == "flowdemo.plugins.news"
assert "flowdemo.plugins.news" in sys.modules
if name == "flowllm":
    assert "flowdemo.plugins.greeting" not in sys.modules
assert before == (dict(os.environ), root.level, root.handlers)
"""
    subprocess.run([sys.executable, "-c", script, name], check=True, cwd=tmp_path)


def test_new_app_owns_its_defaults(tmp_path):
    class Orders(FlowLLMApp):
        app_name = "orders-api"

    plan = Orders.plan({}, launch=tmp_path)
    assert not plan.plugins.loaded
    assert "machine_status" not in plan.config.jobs
    assert plan.config.service.token_env == "ORDERS_API_TOKEN"
    assert Orders.logo == "orders-api"
    assert Orders.plugin_group() == "orders_api.plugins"
    assert plan.paths.workspace == tmp_path / ".orders-api"


async def test_bundled_app(tmp_path):
    async with FlowLLMApp(launch=tmp_path) as app:
        info = await app.call("version")
        assert info.answer == __version__ == version("flowllm")
        assert info.metadata["framework_version"] == version("reme-app")
        assert app.config.service.token_env == "FLOWLLM_TOKEN"
        assert app.paths.workspace == tmp_path / ".flowllm"
        assert not app.config.jobs["machine_status"].expose
        assert not app.config.schedules


@pytest.mark.parametrize(("application", "kind"), [(FlowLLMApp, "machine"), (FlowDemo, "greeter")])
def test_workspace_contract(tmp_path, application, kind):
    workspace = {"root": "data", "resource_dir": "inputs", "state_root": "local", "instance": "demo"}
    plan = application.plan({"workspace": workspace}, launch=tmp_path)
    restored = RuntimePlan.restore(application, plan.payload)
    assert restored.paths.workspace == tmp_path / "data"
    assert restored.paths.resource == tmp_path / "data/inputs"
    assert restored.paths.logs == tmp_path / "local/logs/demo"
    assert restored.config.components[kind] == plan.config.components[kind]
