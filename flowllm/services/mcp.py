from dataclasses import replace

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

from ..schema import FlowError
from .restart import record_restart


class MCPMount:
    def __init__(self, app, access):
        from fastmcp import FastMCP

        self.access = access
        self.apps = {}
        mcp = app.config.service.mcp
        for user in access.users.values():
            caller = replace(user, protocol="mcp")
            server = FastMCP(app.spec.app_name)
            for name, job in app.job_manager.public(caller).items():
                server.add_tool(make_tool(app, caller, job, mcp.tool_name(name)))
            self.apps[caller.subject] = server.http_app(
                path=mcp.path, stateless_http=True, json_response=True
            )

    async def enter(self, stack):
        for child in self.apps.values():
            await stack.enter_async_context(child.lifespan(child))

    async def __call__(self, scope, receive, send):
        try:
            caller = self.access.authenticate(Headers(scope=scope), "mcp")
        except FlowError as e:
            await JSONResponse(e.detail(), status_code=401)(scope, receive, send)
            return
        await self.apps[caller.subject](scope, receive, send)


def make_tool(app, caller, job, name):
    from fastmcp.server.dependencies import get_http_request
    from fastmcp.tools import FunctionTool, ToolResult

    async def execute(**params):
        response = await app.job_manager.call(job.name, params, caller)
        obj = response.model_dump(mode="json")
        result = ToolResult(
            content=response.model_dump_json(), structured_content=obj, is_error=not response.success
        )
        record_restart(get_http_request(), response)
        return result

    return FunctionTool(
        name=name, description=job.config.description or job.name, parameters=job.schema(caller), fn=execute
    )
