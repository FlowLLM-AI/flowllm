from .. import BaseStep


class HealthCheckStep(BaseStep):
    async def execute(self):
        app = self.context.app
        self.context.response.answer = {
            "alive": True,
            "ready": app.started and not app.schedules.drained,
            "worker_id": app.worker_id,
        }
