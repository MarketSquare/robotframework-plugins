"""The ``antigravity`` adapter (installer-plugin-bootstrap, "Installer supports Antigravity";
antigravity-support). The folder layout was checked live with agy 1.5.0: Antigravity
loads ``.agents/plugins/<plugin>/`` and ``~/.gemini/config/plugins/<plugin>/``."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from robotframework_plugins import transforms as _x
from robotframework_plugins.cli import main

AGY = shutil.which("agy")


@pytest.fixture(autouse=True)
def _force_node(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_x, "node_available", lambda: True)


def _install(*extra: str) -> int:
    return main(["install", "--agent", "antigravity", "--yes", *extra])


def test_project_install_writes_the_plugin_folder(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    assert _install("--scope", "project", "--project", str(project), "--plugins", "rf-core,rf-web") == 0
    core = project / ".agents" / "plugins" / "rf-core"
    manifest = json.loads((core / ".antigravity-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "rf-core"
    assert {p.name for p in (core / "skills").iterdir()} == {"rf-bdd", "rf-language", "rf-python-library", "rf-setup"}
    agents = sorted((core / "agents").glob("*.md"))
    assert [a.stem for a in agents] == ["rf-debug-expert", "rf-migration-guide", "rf-test-architect"]
    assert all("\ntools: [" in a.read_text(encoding="utf-8") for a in agents)
    hooks = json.loads((core / "hooks.json").read_text(encoding="utf-8"))
    assert set(hooks["rf-core"]) == {"SessionStart", "PreInvocation", "PostToolUse", "Stop"}
    assert (core / "scripts" / "check_rf_environment.mjs").is_file()
    assert not (core / "hooks").exists() and not (core / "variants").exists()
    web = project / ".agents" / "plugins" / "rf-web"
    assert (web / ".antigravity-plugin" / "plugin.json").is_file() and not (web / "hooks.json").exists()


def test_user_install_and_uninstall(tmp_path: Path, fake_home: Path) -> None:
    assert _install("--scope", "user", "--plugins", "rf-core") == 0
    core = fake_home / ".gemini" / "config" / "plugins" / "rf-core"
    assert (core / "hooks.json").is_file()
    assert main(["uninstall", "--agent", "antigravity", "--scope", "user"]) == 0
    assert not (core / "hooks.json").exists() and not list(core.rglob("SKILL.md"))


def test_robotcode_skill_goes_to_plain_skills(tmp_path: Path, fake_home: Path) -> None:
    clone = tmp_path / "clone"
    skill = clone / "plugins" / "robotcode" / "skills" / "robotcode"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: robotcode\ndescription: x\n---\n", encoding="utf-8")
    (clone / "plugins" / "robotcode" / "LICENSE").write_text("Apache\n", encoding="utf-8")
    project = tmp_path / "proj"
    project.mkdir()
    assert _install("--scope", "project", "--project", str(project), "--plugins", "rf-core",
                    "--robotcode-source", str(clone)) == 0
    assert (project / ".agents" / "skills" / "robotcode" / "SKILL.md").is_file()
    assert (project / ".agents" / "skills" / "robotcode" / "LICENSE").is_file()


@pytest.mark.skipif(AGY is None, reason="agy not on PATH")
def test_written_folder_passes_agy_validate(tmp_path: Path, fake_home: Path) -> None:
    """antigravity-support "Validation passes"."""
    project = tmp_path / "proj"
    project.mkdir()
    assert _install("--scope", "project", "--project", str(project), "--plugins", "rf-core") == 0
    r = subprocess.run([AGY, "plugin", "validate", str(project / ".agents" / "plugins" / "rf-core"), "--strict",  # type: ignore[list-item]
                        "--json"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    report = json.loads(r.stdout)
    assert report["components"]["skills"] == 4 and report["components"]["agents"] == 3
    assert report["components"]["hooks"] == 1
