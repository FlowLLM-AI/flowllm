import asyncio
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from croniter import croniter

from .base import BaseJob


class CronJob(BaseJob):
    async def supervise(self):
        zone = ZoneInfo(self.app.config.timezone)
        delay = 1
        while True:
            if self.app.schedules.blocked(self.name):
                self.next_run = None
                await asyncio.sleep(0.2)
                continue
            if not self.initialized:
                if self.config.init_steps:
                    response = await self.app.job_manager.scheduled(self, "init")
                    if not response.success:
                        await asyncio.sleep(delay)
                        delay = min(60, delay * 2)
                        continue
                self.initialized = True
            current = datetime.now(zone)
            if not self.next_run:
                self.next_run = croniter(self.config.cron, current).get_next(datetime).astimezone(UTC)
            remaining = self.next_run.timestamp() - current.timestamp()
            if remaining > 0:
                await asyncio.sleep(min(1, remaining))
                continue
            due = self.next_run
            self.next_run = None
            await self.app.job_manager.scheduled(self, "scheduled", due.isoformat())
