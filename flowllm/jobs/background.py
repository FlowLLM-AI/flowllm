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
            delay = 1 if result.success else min(60, delay * 2)
            await asyncio.sleep(self.config.interval if result.success else delay)
