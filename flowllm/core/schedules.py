import asyncio
from collections import defaultdict


class Schedules:
    def __init__(self, app):
        self.app = app
        self.drained = False
        self.paused = set()
        self.locks = defaultdict(asyncio.Lock)

    async def restore(self):
        if self.app.daemon:
            data = await self.app.daemon.internal("schedules")
            self.paused = set(data["paused"])
            self.drained = data["drained"]

    async def set_paused(self, name, paused):
        async with self.locks[name]:
            if self.app.daemon:
                await self.app.daemon.internal("schedule", name=name, paused=paused)
            if paused:
                self.app.job_manager.jobs[name].next_run = None
                self.paused.add(name)
            else:
                self.paused.discard(name)

    def blocked(self, name):
        return self.drained or name in self.paused
