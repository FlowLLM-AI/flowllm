"""Only decorated exports of explicitly selected modules belong to the application."""

from types import MappingProxyType, ModuleType, SimpleNamespace

import pytest

from flowllm import Application, AppSpec, BaseComponent, BaseJob, BaseStep, BaseTask, register
from flowllm.plugin import manager
from flowllm.steps.management import ManageJobsStep


def module(*classes: type) -> ModuleType:
    result = ModuleType("example")
    vars(result)["__all__"] = [cls.__name__ for cls in classes]
    vars(result).update({cls.__name__: cls for cls in classes})
    return result


def test_only_explicitly_decorated_exports_are_collected():
    @register("shared", "second")
    class Client(BaseComponent):
        component_type = "client"

    @register("shared")
    class Read(BaseStep):
        pass

    class Derived(Read):
        pass

    @register("private")
    class Hidden(BaseStep):
        pass

    selected = module(Client, Read, Derived, str)
    vars(selected)["Hidden"] = Hidden

    class Demo(Application):
        modules = (selected,)

    registry = Demo().registry
    assert registry.get("client", "shared") is registry.get("client", "second") is Client
    assert registry.get("step", "shared") is Read
    assert "private" not in registry.backends("step")
    assert "shared" not in Application().registry.backends("step")
    assert isinstance(registry.backends("step"), MappingProxyType)


def test_names_and_modules_are_checked():
    with pytest.raises(ValueError, match="duplicate backend"):
        register("one", "one")
    with pytest.raises(ValueError, match="non-empty"):
        register("one", " ")

    @register("first")
    class First(BaseStep):
        pass

    with pytest.raises(ValueError, match="already has a registration"):
        register("second")(First)

    class MissingExports(Application):
        modules = (ModuleType("empty"),)

    with pytest.raises(ValueError, match="empty must declare __all__"):
        MissingExports()
    vars(MissingExports.modules[0])["__all__"] = ["Typo"]
    with pytest.raises(ValueError, match=r"empty\.__all__.*Typo"):
        MissingExports()
    with pytest.raises(ValueError, match="modules"):
        Application(modules=["foreign.steps"])


def test_invalid_backends_fail_during_assembly():
    @register("fake")
    class Fake(BaseComponent):
        component_type = "step"

    class BadComponent(Application):
        modules = (module(Fake),)

    with pytest.raises(TypeError, match="invalid component_type"):
        BadComponent()

    @register("other")
    class Unrelated:
        pass

    class BadStep(Application):
        modules = (module(Unrelated),)

    with pytest.raises(TypeError, match="must be a FlowLLM"):
        BadStep()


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


def test_each_application_assembles_a_fresh_registry():
    @register("shared")
    class Read(BaseStep):
        pass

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
        spec = AppSpec("first", "1")
        modules = (module(Read, Worker), module(CustomJob))

    class Second(Application):
        spec = AppSpec("second", "1")
        modules = (module(Other),)

    first, second = First(), Second()
    assert first.registry.get("step", "shared") is Read
    assert second.registry.get("step", "shared") is Other
    assert first.registry.get("job", "custom") is CustomJob
    assert first.registry.get("task", "worker") is Worker
    assert not second.registry.backends("task")
    assert First().registry is not first.registry
    with pytest.raises(RuntimeError, match="frozen"):
        first.registry.add("late", Other)

    class Conflict(First):
        modules = (*First.modules, *Second.modules)

    with pytest.raises(ValueError, match=r"duplicate step:shared.*Read.*Other"):
        Conflict()


def test_alias_cannot_replace_a_builtin():
    @register("unique", "version_step")
    class ConflictStep(BaseStep):
        pass

    class Conflict(Application):
        modules = (module(ConflictStep),)

    with pytest.raises(ValueError, match="duplicate step:version_step"):
        Conflict()
    assert "unique" not in Application().registry.backends("step")


def test_plugin_backends_stay_local_and_match_the_declared_type(monkeypatch):
    entry = SimpleNamespace(dist=SimpleNamespace(version="1.0"), module="flowllm")
    backends = {"step": {"extra": "flowllm.steps.system:VersionStep"}}
    monkeypatch.setattr(manager, "discover", lambda: {"demo": entry})
    monkeypatch.setattr(manager, "manifest", lambda entry: {"backends": backends})
    app = Application(plugins=["demo"])
    assert app.registry.get("step", "extra") is app.registry.get("step", "version_step")
    assert "extra" not in Application().registry.backends("step")
    backends["step"] = {"version_step": "flowllm.steps.system:VersionStep"}
    with pytest.raises(ValueError, match="duplicate step:version_step"):
        Application(plugins=["demo"])
    backends["step"] = {"invalid": "flowllm.components:DaemonClient"}
    with pytest.raises(TypeError, match="step:invalid"):
        Application(plugins=["demo"])


@pytest.mark.parametrize("kind", [None, "task"])
def test_plugin_rejects_invalid_backend_groups(monkeypatch, kind):
    entry = SimpleNamespace(module="flowllm")
    monkeypatch.setattr(manager, "discover", lambda: {"demo": entry})
    monkeypatch.setattr(manager, "manifest", lambda entry: {"backends": {kind: {}}})
    with pytest.raises(ValueError, match="plugin demo"):
        Application(plugins=["demo"])
