"""Check the published guides against each other and the request models."""

import re
from pathlib import Path

import pytest

from flowllm import Application
from flowllm.schema import Actions

DOCS = Path(__file__).parents[2] / "docs"


def test_translations_share_examples_and_navigation():
    def pages(language):
        root = DOCS / language
        return {path.relative_to(root): path.read_text(encoding="utf-8") for path in root.rglob("*.md")}

    def examples(markdown):
        # The Chinese walkthrough requests a localized skill in the same directory.
        markdown = markdown.replace("flowdemo build skill language=zh", "flowdemo build skill")
        blocks = re.findall(r"^```(.*?)^```", markdown, re.MULTILINE | re.DOTALL)
        # The integration test compares each localized excerpt with the generated skill.
        return ["markdown" if b.startswith("markdown\n### `flowdemo ") else b for b in blocks]

    en, zh = pages("en"), pages("zh")
    assert en.keys() == zh.keys()
    for path, english in en.items():
        chinese = zh[path]
        prefix = "../" * len(path.parts)
        assert f"]({prefix}zh/{path.as_posix()})" in english, path
        assert f"]({prefix}en/{path.as_posix()})" in chinese, path
        assert examples(english) == examples(chinese), path
    for project in (DOCS.parent, DOCS.parent / "flowdemo"):
        readme = (project / "README.md").read_text(encoding="utf-8")
        translated = (project / "README_ZH.md").read_text(encoding="utf-8")
        assert examples(readme) == examples(translated)


@pytest.mark.parametrize("language", ["en", "zh"])
def test_management_reference_matches_action_models(language):
    page = (DOCS / language / "reference/03-builtin-jobs.md").read_text(encoding="utf-8")
    registry, cfg, _ = Application.plan({"presets": ["operations"]}, managed=True)
    for job, config in cfg.jobs.items():
        step = registry.get("step", config.steps[0]["backend"])
        assert f"| `{job}` | [{step.__name__}]" in page
        schema = step.input_model
        if not isinstance(schema, Actions):
            continue
        section = page.split(f"## {job}\n", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(r"^\| `(\w+)` \| ([^|]+) \| ([^|]+) \|", section, re.MULTILINE)
        documented = {
            action: (re.findall(r"`([^`]+)`", required), re.findall(r"`([^`]+)`", optional))
            for action, required, optional in rows
            if action != "action"
        }
        assert documented.keys() == schema.models.keys(), job
        for action, model in schema.models.items():
            required, optional = documented[action]
            fields = model.model_fields
            assert set(required) == {k for k, f in fields.items() if k != "action" and f.is_required()}
            assert set(optional) == {
                k if f.default is None else f"{k}={str(f.default).lower()}"
                for k, f in fields.items()
                if not f.is_required()
            }
