"""Print the complete default configuration without starting any components."""

import yaml

from ..core import Application


def main():
    _, settings, _ = Application.plan({}, managed=False)
    print("# Generated with python -m flowllm.config > docs/defaults.yaml")
    print(yaml.safe_dump(settings.model_dump(mode="json"), sort_keys=False), end="")


if __name__ == "__main__":
    main()
