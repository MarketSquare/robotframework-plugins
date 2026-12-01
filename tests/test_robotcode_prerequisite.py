"""The robotcode CLI is a documented prerequisite (robotcode-prerequisite spec)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "rf-core"
READMES = [ROOT / "README.md", PLUGIN / "README.md"]
ISOLATED = re.compile(r"uvx robotcode|pipx (install|run) robotcode|uv tool install robotcode")


@pytest.mark.parametrize("readme", READMES, ids=lambda p: str(p.relative_to(ROOT)))
def test_readme_states_requirement_and_extras(readme: Path) -> None:
    text = readme.read_text(encoding="utf-8")
    for cmd in ('uv add --dev "robotcode[all]>=2.8"', 'poetry add --group dev "robotcode[all]>=2.8"',
                'pip install "robotcode[all]>=2.8"'):
        assert cmd in text, cmd
    for extra in ("`runner`", "`analyze`", "`repl`", "Robocop", "robotcode[runner]"):
        assert extra in text, extra


@pytest.mark.parametrize("readme", READMES, ids=lambda p: str(p.relative_to(ROOT)))
def test_readme_recommends_robotcode_plugin(readme: Path) -> None:
    text = readme.read_text(encoding="utf-8")
    assert "robotcode@robotframework-agent-plugins" in text
    assert "robotcodedev/robotframework-agent-plugins" in text
    assert "RobotCode" in text and "extension" in text


def test_readme_per_agent_companion_commands() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for agent in ("claude", "copilot", "codex"):
        ours = text.index(f"{agent} plugin marketplace add MarketSquare/robotframework-plugins")
        theirs = text.index(f"{agent} plugin marketplace add robotcodedev/robotframework-agent-plugins")
        assert ours < theirs, agent


def test_readme_states_ownership_split() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    prereq = text.split("## Prerequisites", 1)[1].split("\n## ", 1)[0]
    for area in ("running", "discovery", "keyword documentation", "result analysis", "the debugger"):
        assert area in prereq, area
    for owned in ("Robot Framework syntax", "Python keyword libraries", "test-library skills",
                  "environment setup", "validation hooks"):
        assert owned in prereq, owned


def _shipped_texts() -> list[Path]:
    paths = [*READMES, *ROOT.glob("plugins/*/skills/**/*.md"), *(PLUGIN / "agents").glob("*.md"),
             PLUGIN / "hooks" / "README.md", *(PLUGIN / "scripts").glob("*.mjs")]
    return [p for p in paths if p.is_file()]


def test_no_isolated_robotcode_install_advice() -> None:
    for path in _shipped_texts():
        for line in path.read_text(encoding="utf-8").splitlines():
            if ISOLATED.search(line):
                assert re.search(r"(?i)\b(never|don't|do not|not)\b", line), f"{path}: {line}"


def _manifests() -> list[Path]:
    found = [*ROOT.glob(".claude-plugin/*.json"), *ROOT.glob(".agents/plugins/*.json"),
             *ROOT.glob(".plugin/*.json"), *ROOT.glob("plugins/*/.*-plugin/*.json"), *ROOT.glob("plugins/*/.plugin/*.json")]
    return sorted(p for p in found if p.is_file())


def _keys(node: object) -> set[str]:
    if isinstance(node, dict):
        return set(node) | {k for v in node.values() for k in _keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in _keys(v)}
    return set()


EXTERNAL = "robotcode@robotframework-agent-plugins"


def test_manifests_checked() -> None:
    """robotcode-prerequisite "Manifests checked": the only entry naming another marketplace is
    robotcode@robotframework-agent-plugins in rf-stack, and the marketplace allowlist names only it."""
    manifests = _manifests()
    assert any(p.name == "marketplace.json" for p in manifests)
    assert any(p.name == "plugin.json" for p in manifests)
    ours = {p.parent.parent.name for p in ROOT.glob("plugins/*/.claude-plugin/plugin.json")}
    external = []
    for path in manifests:
        data = json.loads(path.read_text(encoding="utf-8"))
        if path == ROOT / ".claude-plugin" / "marketplace.json":
            assert data["allowCrossMarketplaceDependenciesOn"] == ["robotframework-agent-plugins"], path
        else:
            assert "allowCrossMarketplaceDependenciesOn" not in _keys(data), path
        for dep in data.get("dependencies", []) if path.name == "plugin.json" else []:
            assert isinstance(dep, str), (path, dep)  # bare strings: no marketplace key, no version range
            if "@" in dep:
                external.append((path.relative_to(ROOT).as_posix(), dep))
            else:
                assert dep in ours, (path, dep)
    assert external == [("plugins/rf-stack/.claude-plugin/plugin.json", EXTERNAL)]


def test_rf_core_and_technology_plugins_stay_free_of_robotcode() -> None:
    """companion-plugin-dependency: a blocked upstream marketplace must not disable them."""
    for path in ROOT.glob("plugins/*/.claude-plugin/plugin.json"):
        if path.parent.parent.name == "rf-stack":
            continue
        deps = json.loads(path.read_text(encoding="utf-8")).get("dependencies", [])
        assert all("@" not in str(d) and "robotcode" not in str(d) for d in deps), path


def _section(text: str, heading: str) -> str:
    return text.split(heading, 1)[1].split("\n#", 1)[0]


def test_readme_claude_code_block() -> None:
    """agent-plugin-marketplace "Claude Code block": both marketplaces, then rf-stack, in order."""
    block = _section((ROOT / "README.md").read_text(encoding="utf-8"), "#### Claude Code")
    order = [block.index("claude plugin marketplace add MarketSquare/robotframework-plugins"),
             block.index("claude plugin marketplace add robotcodedev/robotframework-agent-plugins"),
             block.index("claude plugin install rf-stack@robotframework-plugins")]
    assert order == sorted(order)


def test_readme_project_settings_example() -> None:
    """agent-plugin-marketplace "Project settings example"."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    snippet = text.split("**Project scope for your team.**", 1)[1].split("```json", 1)[1].split("```", 1)[0]
    data = json.loads(snippet)
    assert set(data["extraKnownMarketplaces"]) == {"robotframework-plugins", "robotframework-agent-plugins"}
    for plugin in ("rf-stack@robotframework-plugins", "robotcode@robotframework-agent-plugins"):
        assert data["enabledPlugins"][plugin] is True


def test_readme_restricted_marketplace_routes() -> None:
    """companion-plugin-dependency: the five routes and the admin setting per agent."""
    section = _section((ROOT / "README.md").read_text(encoding="utf-8"), "### Organisations that restrict marketplaces")
    for needle in ("Allow the upstream marketplace", "Mirror it internally", "plain files", "RobotCode extension",
                   "`rf-core` alone", "strictKnownMarketplaces", "requirements.toml", "pluginControls", "policies"):
        assert needle in section, needle
