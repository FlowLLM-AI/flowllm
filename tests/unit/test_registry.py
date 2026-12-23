"""Registration is explicit and local to each application."""

from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest
import yaml

from flowllm import Application, BaseComponent, BaseJob, BaseStep, BaseTask, register
from flowllm.core.registry import Registry
from flowllm.plugin import manager
from flowllm.steps.management import ManageJobsStep


def module(*classes: type) -> ModuleType:
    result = ModuleType("example")
    vars(result)["__all__"] = [cls.__name__ for cls in classes]
    vars(result).update({cls.__name__: cls for cls in classes})
    return result


@register("shared")
class Read(BaseStep):
    pass


def test_only_explicitly_decorated_exports_are_collected():
    @register("shared", "second")
    class Client(BaseComponent):
        component_type = "client"

    class Derived(Read):
        pass

    @register("private")
    class Hidden(BaseStep):
        pass

    selected = module(Client, Read, Derived)
    vars(selected)["Hidden"] = Hidden
    registry = Registry(selected)
    assert registry.get("client", "shared") is registry.get("client", "second") is Client
    assert registry.backends("step") == {"shared": Read}


def test_each_application_assembles_a_frozen_registry():
    @register("worker")
    class Worker(BaseTask):
        pass

    @register("custom")
    class CustomJob(BaseJob):
        pass

    @register("shared")
    class Other(BaseStep):
        pass

    class First(Application):
        modules = (module(Read, Worker), module(CustomJob))

    class Second(Application):
        modules = (module(Other),)

    first, second = First().registry, Second().registry
    assert first.get("step", "shared") is Read
    assert second.get("step", "shared") is Other
    assert first.get("job", "custom") is CustomJob
    assert first.get("task", "worker") is Worker
    assert not second.backends("task")
    with pytest.raises(RuntimeError, match="frozen"):
        first.add("late", Other)
    with pytest.raises(ValueError, match="duplicate step:shared"):
        Registry(*First.modules, *Second.modules)


def test_invalid_registrations_are_rejected():
    with pytest.raises(ValueError, match="duplicate backend"):
        register("one", "one")
    with pytest.raises(ValueError, match="non-empty"):
        register(" ")
    with pytest.raises(ValueError, match="already has a registration"):
        register("second")(Read)
    with pytest.raises(ValueError, match="must declare __all__"):
        Registry(ModuleType("empty"))
    broken = module(Read)
    del vars(broken)["Read"]
    with pytest.raises(ValueError, match="missing name"):
        Registry(broken)
    with pytest.raises(ValueError, match="modules"):
        Application(modules=["foreign.steps"])

    @register("fake")
    class Fake(BaseComponent):
        component_type = "step"

    with pytest.raises(TypeError, match="invalid component_type"):
        Registry(module(Fake))
    with pytest.raises(TypeError, match="must be a FlowLLM"):
        Registry().add("invalid", object)


@pytest.mark.parametrize("kind", ["step", "job", "task"])
def test_config_cannot_use_a_non_component_backend_as_a_component(kind):
    with pytest.raises(ValueError, match=f"invalid component: {kind}"):
        Application(components={kind: {"default": {"backend": "base"}}})


def test_registered_subclass_keeps_management_job_restrictions():
    @register("custom_admin")
    class CustomAdmin(ManageJobsStep):
        pass

    class Demo(Application):
        modules = (module(CustomAdmin),)

    with pytest.raises(ValueError, match="requires job manage_jobs"):
        Demo(jobs={"public": {"steps": [{"backend": "custom_admin"}]}})


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    dist = SimpleNamespace(version="1", locate_file=tmp_path.joinpath)
    entry = SimpleNamespace(module="flowllm", dist=dist)
    discover = Mock(return_value={"demo": entry})
    monkeypatch.setattr(manager, "discover", discover)
    path = tmp_path / "flowllm/plugin.yaml"
    path.parent.mkdir()

    def load(**manifest):
        path.write_text(yaml.safe_dump({"api_version": 1, **manifest}))
        return Application(plugins=["demo"])

    return load, discover


async def test_plugin_jobs_and_backends_stay_local(plugin):
    load, discover = plugin
    Application()
    discover.assert_not_called()
    backends = {"step": {"extra": "flowllm.steps.system:VersionStep"}}
    job = {"steps": [{"backend": "extra"}]}
    async with load(backends=backends, application_defaults={"jobs": {"demo": job}}) as enabled:
        assert (await enabled.call("demo")).answer == enabled.spec.version
    discover.assert_called_once_with()
    plain = Application()
    assert "extra" not in plain.registry.backends("step")
    assert "demo" not in plain.config.jobs
    with pytest.raises(ValueError, match="duplicate job"):
        load(application_defaults={"jobs": {"version": job}})


def test_plugin_cannot_replace_or_mislabel_backends(plugin):
    load, _ = plugin
    with pytest.raises(ValueError, match="duplicate step:version_step"):
        load(backends={"step": {"version_step": "flowllm.steps.system:VersionStep"}})
    with pytest.raises(TypeError, match="step:invalid"):
        load(backends={"step": {"invalid": "flowllm.components.daemon_client:DaemonClient"}})
    with pytest.raises(ValueError, match="foreign plugin module"):
        load(backends={"step": {"external": "other.module:Step"}})
    for kind in (None, "task"):
        with pytest.raises(ValueError, match="plugin demo"):
            load(backends={kind: {}})


async def test_plugin_rebind_uses_compiled_declarations(plugin, monkeypatch):
    from flowllm import RuntimePlan

    load, _ = plugin
    app = load(
        backends={"step": {"custom": "flowllm.steps.system:VersionStep"}},
        application_defaults={"jobs": {"sample": {"steps": [{"backend": "custom"}]}}},
    )

    def denied(entry):
        pytest.fail("worker reopened the manifest")

    monkeypatch.setattr(manager, "manifest", denied)
    restored = RuntimePlan.restore(Application, app.runtime_plan.payload)
    async with Application(runtime_plan=restored) as worker:
        assert (await worker.call("sample")).answer == worker.spec.version
