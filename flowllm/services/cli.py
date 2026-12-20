"""Local startup, recovery and remote HTTP commands."""

import argparse
import asyncio
import json
import os
import sys
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from ..config import ApplicationConfig, ServiceConfig, merge, parse, read_config
from ..config.environment import LaunchEnvironment
from ..config.loader import base_config
from ..core import Paths
from ..schema import FlowError


async def cli(cls, argv):
    command, *args = argv or ["help"]
    if command == "plugins":
        from ..plugin import discover, read_manifest

        entries = discover()
        if args == ["list"]:
            return sorted(entries)
        if len(args) == 2 and args[0] == "inspect":
            return read_manifest(entries[args[1]])
        raise ValueError("plugins list | plugins inspect NAME")
    if command == "daemon":
        action, *args = args
        params = parse(args)
        config = load_config(params)
        return await daemon(cls, action, config, params)

    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--output", type=Path)
    options, args = parser.parse_known_args(args)
    environment = LaunchEnvironment(options.env_file)
    params = parse(args)
    config = load_config(params)
    if command == "start" and "job" not in params:
        if options.output is not None:
            raise FlowError("invalid_request", "--output requires a job")
        from ..daemon import Supervisor

        await Supervisor(cls, merge(config, params), environment=environment).run()
        return None

    with environment.applied():
        call = partial(call_job, cls, command, config, params)
        if options.output is None:
            return await call(sys.stdout)
        return await save_output(options.output, call)


async def save_output(output, call):
    path = output.expanduser()
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise FlowError("invalid_request", f"Expected a regular output file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Publish only complete results, including streams too large to buffer in memory.
    with TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "result"
        with temp.open("w", encoding="utf-8") as stream:
            result = await call(stream)
            if result is not None:
                if not result["success"]:
                    return result
                answer = result["answer"]
                text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False, indent=2)
                stream.write(text)
                result["answer"] = str(path)
        temp.replace(path)
    return result


def load_config(params):
    filename = params.pop("config", None)
    return read_config(filename) if filename else {}


def deployment(cls, config):
    # Locate the deployment without loading its plugins or starting components.
    return merge(base_config(cls.spec, config, managed=True), config)


async def daemon(cls, action, config, params):
    from ..daemon.channel import send

    workspace = params.pop("workspace_dir", deployment(cls, config).get("workspace_dir"))
    paths = Paths.resolve(cls.spec.app_name, workspace)
    if action not in ("status", "restart", "stop"):
        raise ValueError("daemon status | restart | stop")
    if not paths.socket.exists():
        raise FlowError("daemon_unavailable")
    return await send(json.loads(paths.socket.read_text()), "local", request=dict(action=action, **params))


async def call_job(cls, command, config, params, stream):
    if command == "start":
        job = params.pop("job")
        if not isinstance(job, str) or not job.strip():
            raise FlowError("invalid_request", "job must be a non-empty name")
        settings = {k: params.pop(k) for k in params.keys() & ApplicationConfig.model_fields.keys()}
        async with cls(lazy_components=True, **merge(config, settings)) as app:
            return (await app.call(job, **params)).model_dump(mode="json")
    import httpx

    svc = ServiceConfig.model_validate(deployment(cls, config).get("service", {}))
    base = os.getenv("FLOWLLM_URL") or svc.client_url
    token = os.getenv(svc.token_env)
    headers = {"Authorization": "Bearer " + token} if token else {}
    async with (
        httpx.AsyncClient(base_url=base, headers=headers, timeout=60) as client,
        client.stream("POST", "/" + command, json=params) as response,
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
