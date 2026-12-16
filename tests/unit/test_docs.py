"""Check the published guides against each other and the request models."""

import ast
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

from flowllm import Application
from flowllm.schema import Actions

DOCS = Path(__file__).parents[2] / "docs"
PROJECT_GUIDES = ("README", "CONTRIBUTING", "SECURITY", "flowdemo/README")


def test_generated_configuration_matches_models():
    defaults = yaml.safe_load((DOCS / "defaults.yaml").read_text(encoding="utf-8"))
    assert defaults == Application().config.model_dump(mode="json")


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
    for guide in PROJECT_GUIDES:
        english = (DOCS.parent / f"{guide}.md").read_text(encoding="utf-8")
        translated = (DOCS.parent / f"{guide}_ZH.md").read_text(encoding="utf-8")
        assert examples(english) == examples(translated), guide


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


def test_documentation_code_blocks_parse():
    root = DOCS.parent
    paths = [root / f"{name}{suffix}.md" for name in PROJECT_GUIDES for suffix in ("", "_ZH")]
    paths.extend(DOCS.rglob("*.md"))
    for path in paths:
        source = path.read_text(encoding="utf-8")
        for kind, code in re.findall(r"^```(\w+)\n(.*?)^```", source, re.MULTILINE | re.DOTALL):
            if kind == "python":
                compile(code, str(path), "exec")
            elif kind == "sh":
                result = subprocess.run(["sh", "-n"], input=code, text=True, capture_output=True)
                assert result.returncode == 0, f"{path}: {result.stderr}"
            elif kind in {"yaml", "json", "toml"}:
                {"yaml": yaml.safe_load, "json": json.loads, "toml": tomllib.loads}[kind](code)


def test_streaming_guide_runs_in_a_clean_directory(tmp_path):
    page = (DOCS / "en/guides/02-jobs.md").read_text(encoding="utf-8")
    steps, app = re.findall(r"^```python\n(.*?)^```", page, re.MULTILINE | re.DOTALL)
    (tmp_path / "messages.py").write_text(steps, encoding="utf-8")
    (tmp_path / "chat.py").write_text(app, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "chat.py"], cwd=tmp_path, text=True, capture_output=True, check=True, timeout=15
    )
    assert result.stdout.splitlines()[:3] == ["Hello Flow", "data Hello", "data Flow"]
    assert result.stdout.splitlines()[3].startswith("done ")


@pytest.mark.parametrize("language", ["en", "zh"])
def test_first_app_matches_the_installed_example_source(language):
    guide = (DOCS / language / "getting-started/02-first-app.md").read_text(encoding="utf-8")
    example = DOCS.parent / "flowdemo/flowdemo"
    snippets = re.findall(r"^```python\n(.*?)^```", guide, re.MULTILINE | re.DOTALL)
    for snippet, name in zip(snippets, ("greetings.py", "__init__.py"), strict=True):
        source = ast.parse((example / name).read_text(encoding="utf-8"))
        if ast.get_docstring(source):
            source.body.pop(0)
        assert ast.dump(ast.parse(snippet)) == ast.dump(source), name
    config = guide.split("```yaml\n")[1].split("```")[0]
    assert yaml.safe_load(config) == yaml.safe_load((example / "default.yaml").read_text(encoding="utf-8"))
