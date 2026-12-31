"""The kit is Markdown: a typo in a header turns an agent off without a word."""

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
KIT = ROOT / "plugins" / "kit"
AGENTS = sorted((KIT / "agents").glob("*.md"))
SKILLS = sorted((KIT / "skills").glob("*/SKILL.md"))
AGENT_FIELDS = {"name", "description", "tools", "model", "effort"}
SKILL_FIELDS = {"name", "description", "argument-hint"}


def header(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(), re.S)
    assert match, f"{path} does not start with a header between two --- lines"
    return yaml.safe_load(match[1])


@pytest.mark.parametrize("path", AGENTS, ids=lambda p: p.stem)
def test_agent(path):
    h = header(path)
    assert set(h) == AGENT_FIELDS
    assert h["name"] == path.stem
    assert h["model"] in {"haiku", "sonnet", "opus"}
    assert h["effort"] in {"low", "medium", "high"}


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_skill(path):
    h = header(path)
    assert set(h) <= SKILL_FIELDS
    assert h["name"] == path.parent.name
    assert len(h["description"]) <= 1024
    # Tools cut long descriptions: when to use the skill must come first.
    assert h["description"].startswith("Use it EVERY time")


def test_the_commands_and_the_readme_name_every_agent():
    names = {p.stem for p in AGENTS}
    used = {n for p in SKILLS for n in re.findall(r"kit:(\w+)", p.read_text())}
    assert used == names
    readme = (ROOT / "README.md").read_text()
    assert all(f"`{name}`" in readme for name in names)
    assert all(f"/kit:{p.parent.name}" in readme for p in SKILLS)


def test_the_lines_to_add_name_every_command():
    """Codex may show the agent only the name of a skill: these lines say when to use it."""
    readme = (ROOT / "README.md").read_text()
    lines = re.search(r"Do not skip this step.*?```text\n(.*?)```", readme, re.S)[1]
    assert all(f"`kit:{p.parent.name}`" in lines for p in SKILLS)
    assert all(line.strip().startswith(("For any ", "Before ")) for line in lines.strip().splitlines())


def test_agents_that_only_read_cannot_edit():
    for name in ("reviewer", "invariants"):
        tools = header(KIT / "agents" / f"{name}.md")["tools"]
        assert not {"Write", "Edit"} & set(re.split(r",\s*", tools))


def test_manifests():
    plugin = json.loads((KIT / ".claude-plugin/plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    assert plugin["name"] == market["plugins"][0]["name"] == "kit"
    assert (ROOT / market["plugins"][0]["source"]).samefile(KIT)
