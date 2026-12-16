import subprocess
import sys
from importlib import import_module
from pkgutil import walk_packages

from packaging.version import Version

import flowllm
from flowllm.builtin.config import DEFAULT
from flowllm.components import BaseComponent, DaemonClient
from flowllm.config import ApplicationConfig, AppSpec, resource
from flowllm.core import Application
from flowllm.jobs import BaseJob
from flowllm.steps import management, system


async def test_framework_version_has_three_parts_and_one_source():
    version = flowllm.__version__
    assert len(Version(version).release) == 3
    async with Application() as app:
        response = await app.call("version")
        assert response.answer == app.spec.version == version
        assert response.metadata["framework_version"] == version


def test_public_exports_resolve():
    for info in walk_packages(flowllm.__path__, "flowllm."):
        if info.ispkg:
            check_exports(import_module(info.name))
    check_exports(flowllm)


def check_exports(package):
    names = package.__all__
    assert names, package.__name__
    assert len(names) == len(set(names)), package.__name__
    for name in names:
        assert name in dir(package), (package.__name__, name)
        assert getattr(package, name) is not None


def test_public_types_match_registered_backends():
    assert Application is flowllm.Application
    assert AppSpec is flowllm.AppSpec
    assert BaseComponent is flowllm.BaseComponent
    assert "version" in resource(DEFAULT)["jobs"]
    app = Application()
    assert isinstance(app.config, ApplicationConfig)
    assert callable(flowllm.register)
    assert app.registry.get("job", "base") is BaseJob is flowllm.BaseJob
    assert app.registry.get("daemon_client", "local") is DaemonClient
    assert set(app.registry.backends("step").values()) == {
        getattr(module, name) for module in (system, management) for name in module.__all__
    }


def test_framework_import_leaves_services_and_probes_unloaded():
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from flowllm.config import read_config
from flowllm.core import Application

assert "flowllm.components" not in sys.modules
deferred = {
    "croniter", "fastapi", "fastmcp", "httpx", "jsonschema", "psutil", "uvicorn", "flowllm.daemon",
    "flowllm.components.machine.gpu",
}
assert not (unexpected := deferred & sys.modules.keys()), unexpected
Application()
assert not (unexpected := deferred & sys.modules.keys()), unexpected
from flowllm.services import HttpService
assert "flowllm.services.http" in sys.modules
""",
        ],
        check=True,
    )
