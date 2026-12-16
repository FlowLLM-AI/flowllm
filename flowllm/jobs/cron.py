import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from ..core.registry import register
from ..schema.config import next_cron
from .base import BaseJob


@register("cron")
class CronJob(BaseJob):
    async def supervise(self):
        zone = ZoneInfo(self.app.config.timezone)
        delay = 1
        initialize = bool(self.config.init_steps)
        while True:
            if self.app.schedules.blocked(self.name):
                self.next_run = None
                await asyncio.sleep(0.2)
                continue
            if not self.next_run:
                self.next_run = next_cron(self.config.cron, datetime.now(zone))
                if self.next_run is None:
                    self.completed = True
                    return
            if initialize:
                response = await self.app.job_manager.scheduled(self, "init")
                if not response.success:
                    await asyncio.sleep(delay)
                    delay = min(60, delay * 2)
                    continue
                initialize = False
            current = datetime.now(zone)
            if self.next_run is None:
                continue
            remaining = self.next_run.timestamp() - current.timestamp()
            if remaining > 0:
                await asyncio.sleep(min(1, remaining))
                continue
            due = self.next_run
            self.next_run = None
            await self.app.job_manager.scheduled(self, "scheduled", due.isoformat())
