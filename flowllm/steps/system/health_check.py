from ...core.registry import register
from .. import BaseStep


@register("health_check_step")
class HealthCheckStep(BaseStep):
    async def execute(self):
        app = self.context.app
        self.context.response.answer = {
            "alive": True,
            "ready": app.started and not app.schedules.drained,
            "worker_id": app.worker_id,
        }
