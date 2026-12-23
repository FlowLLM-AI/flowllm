import asyncio
from collections import defaultdict

from .timer import Timer


class Schedules:
    def __init__(self, app):
        self.app = app
        self.drained = False
        self.paused = set()
        self.locks = defaultdict(asyncio.Lock)
        self.groups = defaultdict(asyncio.Lock)
        self.timers = {n: Timer(self, n, c) for n, c in app.config.schedules.items()}

    def for_job(self, job):
        return [t for t in self.timers.values() if t.config.job == job]

    async def restore(self):
        if self.app.daemon:
            data = await self.app.daemon.internal("schedules")
            self.paused = set(data["paused"])
            self.drained = data["drained"]

    def start(self):
        for t in self.timers.values():
            if t.config.enabled and t.caller.allows(t.config.job):
                t.start()

    async def set_paused(self, job, paused):
        async with self.locks[job]:
            for timer in self.for_job(job):
                name = timer.name
                if self.app.daemon:
                    await self.app.daemon.internal("schedule", name=name, paused=paused)
                if paused:
                    timer.next_run = None
                    self.paused.add(name)
                else:
                    self.paused.discard(name)

    def blocked(self, name):
        return self.drained or name in self.paused
