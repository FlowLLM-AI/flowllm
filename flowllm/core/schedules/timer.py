"""Timers own their lifecycle. Each tick invokes an ordinary JSON job."""

import asyncio
from contextvars import Context
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from ...schema import FlowError
from ...schema.config import next_cron
from ..access.policy import Caller


class Timer:
    def __init__(self, owner, name, config):
        self.owner, self.name, self.config = owner, name, config
        self.app = owner.app
        self.zone = ZoneInfo(config.timezone)
        rules = self.app.config.access.roles[config.role].jobs if config.role else None
        self.caller = Caller("scheduler:" + name, rules).within(self.app.scope)
        self.loop = self.next_run = self.error = None
        self.completed = False
        self.skipped = 0

    def describe(self):
        state = "active"
        if not self.config.enabled:
            state = "disabled"
        elif self.error:
            state = "failed"
        elif self.completed:
            state = "completed"
        elif self.owner.blocked(self.name):
            state = "paused"
        elif not self.loop or self.loop.done():
            state = "stopped"
        return {
            "name": self.name,
            "state": state,
            "cron": self.config.cron,
            "interval": self.config.interval,
            "timezone": self.config.timezone,
            "error": self.error,
            "skipped": self.skipped,
            "next_run_at": self.next_run and self.next_run.isoformat(),
        }

    def start(self):
        self.next_run = self.error = None
        self.completed = False
        self.loop = asyncio.create_task(self.supervise(), name=self.name, context=Context())

    async def invoke(self, name, phase, params, due=None):
        manager = self.app.job_manager
        job = manager.get_visible(name, self.caller)
        if not job:
            raise FlowError("forbidden")
        lock = self.owner.groups[self.config.lock_group or self.name]
        if phase != "init" and self.config.overlap == "skip" and lock.locked():
            self.skip("overlap")
            return True
        async with lock:
            if self.owner.blocked(self.name):
                return False
            result = await asyncio.create_task(manager.execute(job, params, self.caller, phase, due=due))
            return result.success or result.metadata.get("cancelled", False)

    def skip(self, reason):
        self.skipped += 1
        self.app.logger.info("schedule=%s skipped=%s", self.name, reason)

    def following(self, current):
        if self.config.cron:
            return next_cron(self.config.cron, current.astimezone(self.zone))
        return current + timedelta(seconds=self.config.interval)

    async def supervise(self):
        delay = 1
        initialize = self.config.init_job
        try:
            while True:
                if self.owner.blocked(self.name):
                    self.next_run = None
                    await asyncio.sleep(0.2)
                    continue
                now = datetime.now(UTC)
                if initialize:
                    if not await self.invoke(initialize, "init", {}):
                        await asyncio.sleep(delay)
                        delay = min(60, delay * 2)
                        continue
                    initialize = None
                    delay = 1
                    continue
                if self.next_run is None:
                    self.next_run = self.following(now) if self.config.cron else now
                    if self.next_run is None:
                        self.completed = True
                        return
                due = self.next_run
                remaining = (due - now).total_seconds()
                if remaining > 0:
                    await asyncio.sleep(min(1, remaining))
                    continue
                following = self.following(due)
                if following and following <= now:
                    self.skip("misfire")
                    following = self.following(now)
                    if self.config.misfire == "skip":
                        self.next_run = following
                        continue
                    if self.config.cron:
                        from croniter import croniter

                        due = (
                            croniter(
                                self.config.cron, (now + timedelta(microseconds=1)).astimezone(self.zone)
                            )
                            .get_prev(datetime)
                            .astimezone(UTC)
                        )
                    else:
                        due += timedelta(
                            seconds=int(-remaining / self.config.interval) * self.config.interval
                        )
                self.next_run = following
                ok = await self.invoke(self.config.job, "scheduled", self.config.params, due.isoformat())
                if not following:
                    self.completed = True
                    return
                if not ok and self.config.interval:
                    await asyncio.sleep(delay)
                    delay = min(60, delay * 2)
                else:
                    delay = 1
        except Exception as exc:
            self.error = type(exc).__name__
            self.app.logger.error("schedule=%s error=%s", self.name, self.error)
