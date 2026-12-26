import asyncio
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar

import pytest
import yaml

from flowllm import (
    Application,
    AppSpec,
    BaseStep,
    BaseTask,
    FlowError,
    Profile,
    RuntimePlan,
    Settings,
    register,
)
from flowllm.config.__main__ import main as print_defaults
from flowllm.core import Caller
from flowllm.daemon import Supervisor, TaskManager
from flowllm.daemon.storage import Store
from flowllm.services.cli import cli

__all__ = ["Light", "Predict", "Train"]


class Models(Settings):
    model: str = "a"


class Options(Settings):
    multiplier: int = 2


@register("predict")
class Predict(BaseStep):
    settings_model = Options
    output_model = str

    async def execute(self, ctx):
        if self.settings.multiplier == 0:
            await ctx.tasks.submit("train", args={}, request_key="x")
        ctx.response.answer = (
            ctx.settings.model * self.settings.multiplier if self.settings.multiplier > 0 else {}
        )


@register("train")
class Train(BaseTask):
    direct = True
    gpu = 1
    cpu = 2


@register("light")
class Light(BaseTask):
    direct = True


class Project(Application):
    spec = AppSpec("project", "1", settings_model=Models)
    profiles: ClassVar = {"batch": Profile(modules=(sys.modules[__name__],)), "web": Profile()}


def test_profiles_snapshot_and_plan_restore(monkeypatch, tmp_path):
    with pytest.raises(ValueError, match="profile"):
        Project()
    assert not Project(profile="web").registry.backends("task")
    cfg = {"profile": "batch", "workspace": {"root": str(tmp_path)}}
    plan = Project.plan(cfg, managed=True)
    snapshot = plan.snapshot("train")
    assert snapshot != plan.snapshot("light")
    assert snapshot == Project.plan(
        dict(cfg, service={"port": 8888}, logging={"level": "DEBUG"}), True
    ).snapshot("train")
    assert snapshot != Project.plan(dict(cfg, app={"model": "b"}), True).snapshot("train")
    plan.config.app["model"] = "edit"
    assert plan.config.app["model"] == "a"

    def unexpected(*args):
        pytest.fail("child read a configuration file")

    monkeypatch.setattr("flowllm.config.plan.resource", unexpected)
    monkeypatch.setattr("flowllm.config.loader.resource", unexpected)
    assert RuntimePlan.restore(Project, plan.payload).snapshot("train") == snapshot

    class NewBuild(Project):
        spec = AppSpec("project", "2")

    with pytest.raises(FlowError, match="version_unavailable"):
        RuntimePlan.restore(NewBuild, plan.payload)


async def test_settings_output_and_submission_guards():
    def jobs(value):
        return {"score": {"steps": [{"backend": "predict", "settings": {"multiplier": value}}]}}

    with pytest.raises(ValueError, match=r"steps\.0\.settings\.multiplier"):
        Project(profile="batch", jobs=jobs("invalid"))
    for multiplier, error in ((0, "forbidden"), (-1, "internal_error"), (2, None)):
        async with Project(profile="batch", app={"model": "b"}, jobs=jobs(multiplier)) as app:
            result = await app.call("score")
            if error:
                assert result.metadata["error"]["code"] == error
            else:
                assert result.answer == "bb"
            assert not (await app.call("score", multiplier=1)).success


async def test_config_commands_do_not_start_resources(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "app.yaml"
    path.write_text(
        "profile: batch\napp: {model: secret-example}\naccess:\n  roles:\n    public:\n      jobs: {version: {}}\n"
    )
    args = ["--config", str(path)]
    check = await cli(Project, ["config", "check", *args])
    assert isinstance(check, dict)
    assert check["valid"]
    report = await cli(Project, ["config", "explain", *args, "--role", "public", "--path", "app.model"])
    assert isinstance(report, dict)
    assert report["source"] == str(path)
    assert report["http"] == report["mcp"] == ["version"]
    assert "secret-example" not in str(report)
    assert not (tmp_path / ".project").exists()
    with pytest.raises(FlowError, match="unknown role"):
        await cli(Project, ["config", "check", *args, "access.tokens.KEY=missing"])


def test_role_targets_and_submission_contract():
    config = {
        "profile": "batch",
        "jobs": {"manage_task": {"expose": True}},
        "access": {
            "roles": {"researcher": {"jobs": {"manage_task": {"actions": ["submit"], "targets": ["train"]}}}}
        },
    }
    plan = Project.plan(config, managed=True)
    app = Project(runtime_plan=plan, lazy_components=True)
    rules = plan.config.access.roles["researcher"].jobs
    schema = app.job_manager.jobs["manage_task"].schema(Caller("researcher", rules, "mcp"))
    assert schema["oneOf"][0]["properties"]["name"]["enum"] == ["train"]
    with pytest.raises(ValueError, match="invalid targets"):
        Project.plan({**config, "profile": "web"}, managed=True)
    with pytest.raises(ValueError, match="task submission"):
        Project.plan({"profile": "batch", "jobs": {"version": {"tasks": ["train"]}}}, managed=True)


async def test_capacity_and_daemon_recheck(tmp_path, monkeypatch):
    server = Supervisor(
        Project,
        {
            "workspace": {"root": str(tmp_path)},
            "profile": "batch",
            "daemon": {"cpu": 3, "gpu": 1, "max_running": 3, "max_queued": 1},
        },
    )
    monkeypatch.setattr(server, "service", SimpleNamespace(blocked=False), raising=False)
    caller = Caller()
    with pytest.raises(FlowError, match="forbidden"):
        await server.dispatch(
            {"op": "submit", "caller": {}, "origin": {"job": "version"}, "name": "train"}, False
        )

    async def block(tid):
        await asyncio.Event().wait()

    with closing(Store(tmp_path / "state.db")) as store:
        server.store = store
        tasks = TaskManager(server)
        monkeypatch.setattr(tasks, "launch", block)
        try:
            first = tasks.submit(caller, "train", {}, "one", {})["task_id"]
            second = tasks.submit(caller, "train", {}, "two", {})["task_id"]
            with pytest.raises(FlowError, match="queue_full"):
                tasks.submit(caller, "train", {}, "three", {})
            small = tasks.submit(caller, "light", {}, "four", {})["task_id"]
            assert set(tasks.runners) == {first, small}
            assert tasks.store.get(second)["state"] == "queued"
            tasks.store.save(tasks.store.get(second), snapshot="old")
            tasks.pump()
            assert tasks.store.get(second)["error"] == "version_unavailable"
        finally:
            for task in tasks.runners.values():
                task.cancel()
            await asyncio.gather(*tasks.runners.values(), return_exceptions=True)


def test_profile_settings_are_restored_with_the_plan():
    class Online(Settings):
        symbols: tuple[str, ...]

    class Deployment(Project):
        profiles: ClassVar = {"online": Profile(settings_model=Online), "offline": Profile()}

    with pytest.raises(ValueError, match=r"app\.symbols"):
        Deployment.plan({"profile": "online"})
    with pytest.raises(ValueError, match=r"app\.symbols"):
        Deployment.plan({"profile": "offline", "app": {"symbols": ["a"]}})
    plan = Deployment.plan({"profile": "online", "app": {"symbols": ["a"]}})
    restored = RuntimePlan.restore(Deployment, plan.payload)
    assert Deployment(runtime_plan=restored).settings == Online(symbols=("a",))
    assert Deployment(profile="offline").settings == Models()


def test_defaults_are_portable(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    print_defaults()
    rendered = capsys.readouterr().out
    config = yaml.safe_load(rendered)
    assert all("enabled" not in job and "expose" not in job for job in config["jobs"].values())
    assert Application(**config).config == Application().config
    workspace = config["workspace"]
    assert workspace == {"root": None, "state_root": None, "instance": None, "resource_dir": "resource"}
    assert rendered == (Path(__file__).resolve().parents[2] / "docs/defaults.yaml").read_text()


@pytest.mark.parametrize("role", ["", "  "])
def test_blank_scheduler_role_is_rejected(role):
    with pytest.raises(ValueError, match="role name"):
        Application.plan(
            {
                "access": {"roles": {role: {"jobs": {}}}},
                "schedules": {"daily": {"job": "version", "role": role, "cron": "0 0 * * *"}},
            }
        )


@pytest.mark.parametrize("name", ["enabled", "expose"])
@pytest.mark.parametrize("value", [1, "true", "http", None])
def test_job_flags_require_booleans(name, value):
    with pytest.raises(ValueError, match="bool_type"):
        Application(jobs={"version": {name: value}})


def test_job_rejects_obsolete_exposure():
    with pytest.raises(ValueError, match="extra_forbidden"):
        Application(jobs={"version": {"exposure": "tool"}})


async def test_publication_and_scheduler_are_independent():
    steps = [{"backend": "version_step"}]
    jobs = {
        "score": {"steps": steps},
        "tick": {"steps": steps, "expose": False},
        "feed": {"steps": steps, "mode": "stream"},
        "local_feed": {"steps": steps, "mode": "stream", "expose": False},
        "off": {"steps": steps, "enabled": False},
    }
    timers = {"hourly": {"job": "tick", "interval": 3600}}
    async with Application(jobs=jobs, schedules=timers) as app:
        routes = app.runtime_plan.explain()
        assert set(jobs).intersection(routes["http"]) == {"score", "feed"}
        assert set(jobs).intersection(routes["mcp"]) == {"score"}
        assert (await app.call("tick")).success
        assert not (await app.call("off")).success
        timer = app.schedules.timers["hourly"]
        assert await timer.invoke("tick", "scheduled", {})
    with pytest.raises(ValueError, match="unavailable"):
        Application(jobs=jobs, schedules={"invalid": {"job": "off", "interval": 1}})
