from ..._version import __version__
from ...core.registry import register
from .. import BaseStep


@register("version_step")
class VersionStep(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.response.answer = ctx.app.spec.version
        ctx.response.metadata.update(app_name=ctx.app.spec.app_name, framework_version=__version__)
