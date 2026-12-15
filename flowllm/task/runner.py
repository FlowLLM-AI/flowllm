"""One execution per child. No Application, scheduler or inherited control endpoint."""

import asyncio
import importlib
import json
import logging
import os
import signal
import sys

from ..core import Paths
from ..daemon.channel import LIMIT, encode
from ..daemon.storage import digest
from ..schema import FlowError
from .base import TaskContext


async def run(spec, report):
    app = getattr(importlib.import_module(spec["module"]), spec["name"])
    registry, settings, plugins = app.plan(spec["config"], managed=True)
    snapshot = digest((app.spec.version, plugins.loaded, settings.model_dump(mode="json")))
    if snapshot != spec["snapshot"]:
        raise FlowError("version_unavailable")
    cls = registry.get("task", spec["task"])
    args = cls.input_model.model_validate(spec["args"])
    cancelled = asyncio.Event()
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGTERM, cancelled.set)

    def check():
        if cancelled.is_set():
            raise asyncio.CancelledError()

    def progress(data=None, **fields):
        check()
        report("progress", value=data if data is not None else fields)

    paths = Paths.resolve(app.spec.app_name, settings.workspace_dir, spec["launch"])
    logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    ctx = TaskContext(
        spec["id"],
        paths,
        settings,
        logging.getLogger(paths.app_name),
        progress,
        check,
        registry,
    )
    report("ready")
    if await asyncio.to_thread(sys.stdin.readline) != "go\n":
        return
    try:
        output = await cls().run(ctx, args)
        if cls.output_model:
            output = cls.output_model.model_validate(output).model_dump(mode="json")
        report("result", value=output)
    except asyncio.CancelledError:
        report("cancelled")
    except Exception as error:
        report("error", code=error.code if isinstance(error, FlowError) else type(error).__name__)
        raise SystemExit(1) from None


def main():
    # Keep prints, logging and native output on a separate pipe from the control channel.
    with os.fdopen(os.dup(sys.stdout.fileno()), "wb") as control:
        os.dup2(sys.stderr.fileno(), sys.stdout.fileno())

        def report(kind, **payload):
            data = encode(dict(kind=kind, **payload))
            # A status reply must fit the last progress and the result in a single message.
            if len(data) > LIMIT // 4:
                raise FlowError("too_large")
            control.write(data)
            control.flush()

        try:
            asyncio.run(run(json.loads(sys.stdin.buffer.readline()), report))
        except Exception as exc:
            report("error", code=exc.code if isinstance(exc, FlowError) else type(exc).__name__)
            raise SystemExit(1) from None


if __name__ == "__main__":
    main()
