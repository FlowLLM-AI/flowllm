"""Local startup, recovery and remote HTTP commands."""

import argparse
import asyncio
import json
import os
import sys
from functools import partial
from pathlib import Path

from pydantic import ValidationError

from ...config import ServiceConfig, merge, parse, read_config
from ...config.environment import LaunchEnvironment
from ...config.loader import locate
from ...core import Caller, Paths
from ...schema import FlowError
from .output import save_output


async def cli(cls, argv):
    command, *args = argv or ["help"]
    if command == "plugins":
        from ...plugin import discover, read_manifest

        entries = discover()
        if args == ["list"]:
            return sorted(entries)
        if len(args) == 2 and args[0] == "inspect":
            return read_manifest(entries[args[1]])
        raise ValueError("plugins list | plugins inspect NAME")
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--role")
    parser.add_argument("--path")
    options, args = parser.parse_known_args(args)
    config = read_config(options.config) if options.config else {}
    source = str(options.config or "deployment")
    if command == "daemon":
        if not args:
            raise FlowError("invalid_request", "daemon status | restart | stop")
        action, *args = args
        return await daemon(cls, action, config, parse(args))
    environment = LaunchEnvironment(options.env_file)
    action = None
    if command in {"config", "start"}:
        if options.output is not None:
            raise FlowError("invalid_request", "--output requires a job")
        if command == "config":
            if not args:
                raise FlowError("invalid_request", "config check | explain")
            action, *args = args
            if action not in ("check", "explain"):
                raise FlowError("invalid_request", "config check | explain")
        try:
            plan = cls.plan(config, managed=True, overrides=parse(args), source=source)
        except ValidationError as exc:
            error = exc.errors()[0]
            field = ".".join(map(str, error["loc"]))
            raise FlowError("invalid_config", f"{source}: {field}: {error['type']}") from None
        except ValueError as exc:
            raise FlowError("invalid_config", f"{source}: {exc}") from None
        if command == "start":
            from ...daemon import Supervisor

            await Supervisor(cls, plan, environment=environment).run()
            return None
        from ..auth import service_tokens

        try:
            service_tokens(plan.config, environment.resolve())
        except ValueError as exc:
            raise FlowError("invalid_config", f"{source}: {exc}") from None
        if action == "check":
            return {"valid": True, "instance": plan.paths.instance}
        return plan.explain(options.role, options.path)
    local = command == "run"
    if local:
        if not args or not args[0].strip() or "=" in args[0]:
            raise FlowError("invalid_request", "run requires a job name")
        command, *args = args
    with environment.applied():
        call = partial(call_job, cls, command, config, parse(args), local)
        if options.output is None:
            return await call(sys.stdout)
        return await save_output(options.output, call)


async def daemon(cls, action, config, params):
    from ...daemon.channel import send
    from ...schema.config import Workspace

    deployment = {k: params.pop(k) for k in ("profile", "workspace") if k in params}
    settings = locate(cls, merge(config, deployment))
    workspace = Workspace.model_validate(settings.get("workspace", {}))
    paths = Paths.resolve(cls.spec.app_name, workspace)
    if action not in ("status", "restart", "stop"):
        raise ValueError("daemon status | restart | stop")
    if not paths.socket.exists():
        raise FlowError("daemon_unavailable")
    return await send(json.loads(paths.socket.read_text()), "local", request=dict(action=action, **params))


async def call_job(cls, command, config, params, local, stream):
    if local:
        async with cls(
            lazy_components=True, runtime_plan=cls.plan(config), scope=Caller(protocol="cli")
        ) as app:
            job = app.job_manager.get_visible(command, app.scope)
            if job and job.config.mode == "stream":
                failed = False
                async for chunk in app.stream(command, **params):
                    failed |= chunk.event == "error"
                    print("[DONE]" if chunk.event == "done" else chunk.model_dump_json(), file=stream)
                if failed:
                    raise SystemExit(1)
                return None
            return (await app.call(command, **params)).model_dump(mode="json")
    import httpx

    svc = ServiceConfig.model_validate(locate(cls, config).get("service", {}))
    base = os.getenv("FLOWLLM_URL") or svc.client_url
    token = os.getenv(svc.token_env)
    headers = {"Authorization": "Bearer " + token} if token else {}
    async with (
        httpx.AsyncClient(base_url=base, headers=headers, timeout=60) as client,
        client.stream("POST", "/jobs/" + command, json=params) as response,
    ):
        if not response.is_success:
            # Preserve structured job errors, but never report a proxy or routing error as success.
            try:
                result = json.loads(await response.aread())
            except ValueError:
                result = None
            if isinstance(result, dict) and result.get("success") is False:
                return result
            raise FlowError("http_error", f"HTTP {response.status_code}")
        if "text/event-stream" in response.headers.get("content-type", ""):
            failed = False
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    payload = line[6:]
                    print(payload, file=stream, flush=True)
                    if payload == "[DONE]":
                        if failed:
                            raise SystemExit(1)
                        return None
                    if json.loads(payload).get("event") == "error":
                        if stream is not sys.stdout:
                            print(payload, file=sys.stderr)
                        failed = True
            raise FlowError("incomplete_stream")
        return json.loads(await response.aread())


def run_cli(cls):
    try:
        result = asyncio.run(cli(cls, sys.argv[1:]))
    except ValidationError as exc:
        for error in exc.errors(include_url=False, include_input=False, include_context=False):
            field = ".".join(map(str, error["loc"])) or "config"
            print(f"{field}: {error['msg']}", file=sys.stderr)
        raise SystemExit(1) from None
    except KeyboardInterrupt:
        return
    except Exception as exc:
        print(
            str(exc)
            if isinstance(exc, FlowError)
            else type(exc).__name__ + ": check arguments, configuration and service",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    if result is not None:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and result.get("success") is False:
            raise SystemExit(1)
