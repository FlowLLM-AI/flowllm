"""Confirm a reserved worker restart only after sending its HTTP or MCP receipt."""

from starlette.requests import Request

_RESERVATION = "flowllm.restart_id"


def record_restart(request, result):
    if (
        result.success
        and result.metadata.get("job") == "manage_service"
        and result.metadata.get("action") == "restart"
    ):
        if result.answer["state"] == "reserved":
            request.scope[_RESERVATION] = result.answer["restart_id"]
        return True
    return False


class RestartHandoff:
    def __init__(self, app, daemon):
        self.app = app
        self.daemon = daemon

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)

        receipt = None

        async def send_response(message):
            nonlocal receipt
            restart_id = scope.get(_RESERVATION)
            # Uvicorn can silently discard writes after the caller disconnects.
            if (
                restart_id
                and message["type"] == "http.response.start"
                and 200 <= message["status"] < 300
                and not await Request(scope, receive).is_disconnected()
            ):
                receipt = bytearray()
            await send(message)
            if receipt is not None and message["type"] == "http.response.body":
                # A JSON-RPC error may also have HTTP status 200. Require the matching receipt.
                receipt.extend(message.get("body", b""))
                if not message.get("more_body") and restart_id.encode() in receipt:
                    await self.daemon.internal("confirm", restart_id=restart_id)

        await self.app(scope, receive, send_response)
