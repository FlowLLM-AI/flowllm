from dataclasses import asdict

from ..core import BaseComponent
from ..core.registry import register
from ..core.scope import current_execution
from ..schema import FlowError


@register("local")
class DaemonClient(BaseComponent):
    component_type = "daemon_client"

    def __init__(self, endpoint=None, **kwargs):
        super().__init__(**kwargs)
        self.endpoint = endpoint

    async def _start(self):
        if not self.endpoint:
            raise FlowError("daemon_unavailable")

    async def internal(self, op, **data):
        from ..daemon.channel import send

        return await send(self.endpoint, op, **data)

    async def manage_service(self, request, *, caller):
        return await self.internal("service", request=request.model_dump(), caller=asdict(caller))

    async def manage_task(self, request, *, caller):
        return await self.internal("task", request=request.model_dump(), caller=asdict(caller))

    async def acknowledge(self, task_id: str, *, caller) -> bool:
        """Allow retention cleanup after the application commits a terminal task's outcome."""
        return await self.internal("ack", task_id=task_id, caller=asdict(caller))

    async def submit(self, name, args, request_key, *, caller, origin=None):
        execution = current_execution.get() or {}
        source = {
            k: execution[k] for k in ("job", "worker_id", "execution_id", "request_id") if k in execution
        }
        result = await self.internal(
            "submit",
            name=name,
            args=args,
            request_key=request_key,
            caller=asdict(caller),
            origin=dict(source, **(origin or {})),
        )
        if execution:
            execution["task_ids"].append(result["task_id"])
        return result
