from typing import Any

from ..schema import Settings


class BaseStep:
    required_job: str | None = None
    supports_targets = False
    input_model = None
    output_model = None
    event_model = None
    settings_model: type[Settings] = Settings
    settings: Any

    async def execute(self, ctx):
        raise NotImplementedError
