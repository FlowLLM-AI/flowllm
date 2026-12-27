"""Greeting templates shared by both jobs."""

from typing import ClassVar

from reme.app import BaseComponent, register


@register("local")
class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}  # noqa: RUF001

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)
