"""Format greetings with local templates."""

from typing import ClassVar

from flowllm import register

from .base import BaseGreeter


@register("local")
class LocalGreeter(BaseGreeter):
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}  # noqa: RUF001

    def languages(self) -> list[str]:
        return list(self.templates)

    def greet(self, name: str, language: str) -> str:
        return self.templates[language].format(name=name)
