"""Contract for news counters."""

from abc import ABC, abstractmethod

from flowllm import BaseComponent


class BaseCounter(BaseComponent, ABC):
    component_type = "counter"

    @abstractmethod
    def count(self, sources: list[str]) -> dict[str, int]:
        """Return the number of articles per source."""
