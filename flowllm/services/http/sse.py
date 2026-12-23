import asyncio
from contextlib import aclosing


async def events(iterator):
    async with aclosing(iterator):
        pending = None
        try:
            while True:
                if not pending:
                    pending = asyncio.create_task(anext(iterator))
                if not (await asyncio.wait([pending], timeout=15))[0]:
                    yield ": ping\n\n"
                    continue
                item = pending.result()
                pending = None
                if item.event == "done":
                    yield "data: [DONE]\n\n"
                    return
                yield "data: " + item.model_dump_json() + "\n\n"
        finally:
            if pending:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
