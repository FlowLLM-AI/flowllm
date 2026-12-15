import asyncio

from .base import BaseJob


class BackgroundJob(BaseJob):
    async def supervise(self):
        delay = 1
        while True:
            if self.app.schedules.blocked(self.name):
                await asyncio.sleep(0.2)
                continue
            result = await self.app.job_manager.scheduled(self, "call")
            if result.success or result.metadata.get("cancelled"):
                delay = 1
                await asyncio.sleep(self.config.interval)
            else:
                delay = min(60, delay * 2)
                await asyncio.sleep(delay)
