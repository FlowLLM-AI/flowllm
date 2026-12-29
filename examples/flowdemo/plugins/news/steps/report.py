"""Summarize the sources of a batch of news items."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.counter import BaseCounter
from ..schema import NewsReportRequest


@register("news_report_step")
class NewsReportStep(BaseStep):
    input_model = NewsReportRequest
    counter = Ref(BaseCounter)

    async def execute(self, ctx: JobContext[NewsReportRequest]) -> dict[str, int]:
        return self.counter.count(ctx.request.sources)
