from ..._version import __version__
from .. import BaseStep


class VersionStep(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.response.answer = ctx.app.spec.version
        ctx.response.metadata.update(app_name=ctx.app.spec.app_name, framework_version=__version__)
