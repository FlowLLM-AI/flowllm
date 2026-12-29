"""Count articles by source."""

from collections import Counter

from flowllm import register

from .base import BaseCounter


@register("sources")
class SourceCounter(BaseCounter):
    def count(self, sources: list[str]) -> dict[str, int]:
        return dict(Counter(sources))
