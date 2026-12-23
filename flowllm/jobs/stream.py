import asyncio

from ..core.registry import register
from ..schema import FlowError, Response, StreamChunk
from .base import BaseJob


@register("stream")
class StreamJob(BaseJob):
    async def stream(self, params, caller, *, prepared=None):
        queue = asyncio.Queue(maxsize=32)
        task = asyncio.create_task(
            self.app.job_manager.execute(self, params, caller, queue=queue, prepared=prepared)
        )

        def wake_consumer(_):
            # Completion must never block on a full queue, even during application shutdown.
            if queue.empty():
                queue.put_nowait(None)

        task.add_done_callback(wake_consumer)
        try:
            while not task.done() or not queue.empty():
                chunk = await queue.get()
                if chunk is None:
                    break
                yield chunk
            if task.cancelled():
                response = Response(metadata={"cancelled": True}).fail(FlowError("cancelled"))
            else:
                response = task.result()
            if not response.success:
                yield StreamChunk(event="error", data=response.metadata["error"])
            yield StreamChunk(event="done", data=response.metadata)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
