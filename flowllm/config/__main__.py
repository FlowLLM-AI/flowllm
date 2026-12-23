"""Print the complete default configuration without starting any components."""

import yaml

from ..builtin.config import DEFAULT
from ..schema import ApplicationConfig
from .loader import resource


def main():
    settings = ApplicationConfig.model_validate(resource(DEFAULT))
    print("# Generated with python -m flowllm.config > docs/defaults.yaml")
    print(yaml.safe_dump(settings.model_dump(mode="json"), sort_keys=False), end="")


if __name__ == "__main__":
    main()
