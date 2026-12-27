"""Count articles per source."""

from collections import Counter

from reme.app import BaseComponent, register


@register("sources")
class SourceCounter(BaseComponent):
    component_type = "counter"

    def count(self, sources):
        return dict(Counter(sources))
