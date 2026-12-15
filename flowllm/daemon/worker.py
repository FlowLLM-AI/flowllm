import asyncio
import importlib
import json
import logging
import sys

import uvicorn

from ..components import DaemonClient
from ..services import HttpService


async def run(spec):
    cls = getattr(importlib.import_module(spec["module"]), spec["name"])
    client = DaemonClient(spec["endpoint"])
    await client.start()
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    app = cls(**spec["config"], launch=spec["launch"], daemon_client=client, worker_id=spec["worker_id"])
    svc = app.config.service
    api = HttpService(app).api
    ready = asyncio.Event()

    async def serve(scope, receive, send):
        # Uvicorn binds the port before the daemon receives our first heartbeat.
        if scope["type"] == "http":
            await ready.wait()
        await api(scope, receive, send)

    bound = asyncio.Event()

    class WorkerServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets)
            if self.started:
                bound.set()

    server = WorkerServer(
        uvicorn.Config(
            serve,
            host=svc.host,
            port=svc.port,
            log_level="warning",
            access_log=False,
            timeout_graceful_shutdown=int(app.config.daemon.drain_timeout),
        )
    )

    async def heartbeat():
        await bound.wait()
        await app.schedules.restore()
        while True:
            try:
                result = await client.internal(
                    "heartbeat",
                    summary={
                        "registered": len(app.job_manager.jobs),
                        "running": len(app.job_manager.handles),
                    },
                )
            except Exception:
                server.should_exit = True
                return
            app.schedules.drained = result["drained"]
            for event in result["events"]:
                app.events.publish(**event)
            if not ready.is_set():
                app.scheduler = True
                app.job_manager.start_loops()
                ready.set()
            await asyncio.sleep(0.4)

    pulse = asyncio.create_task(heartbeat())

    def on_exit(task):
        if not task.cancelled() and task.exception():
            server.should_exit = True

    pulse.add_done_callback(on_exit)
    try:
        await server.serve()
    finally:
        pulse.cancel()
        await asyncio.gather(pulse, return_exceptions=True)
        await client.close()


if __name__ == "__main__":
    asyncio.run(run(json.loads(sys.stdin.buffer.readline())))
