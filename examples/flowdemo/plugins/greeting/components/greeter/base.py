"""Contract for greeting providers."""

from abc import ABC, abstractmethod

from flowllm import BaseComponent


class BaseGreeter(BaseComponent, ABC):
    component_type = "greeter"

    @abstractmethod
    def languages(self) -> list[str]:
        """List the supported language codes."""

    @abstractmethod
    def greet(self, name: str, language: str) -> str:
        """Greet a person in the selected language."""
