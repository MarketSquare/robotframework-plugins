"""The installer sets up the RobotCode project's robotcode plugin or skill next to ours
(installer-plugin-bootstrap, "Installer sets up the robotcode companion")."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from robotframework_plugins import transforms as _x
from robotframework_plugins.cli import main

CONTENT = ("rf-core", "rf-web", "rf-api", "rf-mobile", "rf-desktop")


@pytest.fixture(autouse=True)
def _force_node(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_x, "node_available", lambda: True)


def _install(project: Path, *extra: str) -> int:
    return main(["install", "--scope", "project", "--project", str(project), *extra])


def _settings(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_claude_code_enables_rf_stack_and_robotcode(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "claude-code", "--mode", "plugin", "--yes") == 0
    data = _settings(project / ".claude" / "settings.json")
    assert data["extraKnownMarketplaces"]["robotframework-agent-plugins"] == {
        "source": {"source": "github", "repo": "robotcodedev/robotframework-agent-plugins"}}
    assert data["enabledPlugins"]["rf-stack@robotframework-plugins"] is True
    assert data["enabledPlugins"]["robotcode@robotframework-agent-plugins"] is True
    assert "robotframework-plugins" in data["extraKnownMarketplaces"]


def test_mirror_source(tmp_path: Path, fake_home: Path) -> None:
    """Scenario "Mirror source": the entry uses the mirror's git URL."""
    project = tmp_path / "proj"
    project.mkdir()
    url = "https://git.example.com/mirror/robotframework-agent-plugins"
    assert _install(project, "--agent", "claude-code", "--mode", "plugin", "--yes", "--robotcode-source", url) == 0
    entry = _settings(project / ".claude" / "settings.json")["extraKnownMarketplaces"]["robotframework-agent-plugins"]
    assert entry == {"source": {"source": "git", "url": url}}


def test_local_mirror_folder(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    mirror = tmp_path / "mirror"
    mirror.mkdir()
    assert _install(project, "--agent", "claude-code", "--mode", "plugin", "--yes",
                    "--robotcode-source", str(mirror)) == 0
    entry = _settings(project / ".claude" / "settings.json")["extraKnownMarketplaces"]["robotframework-agent-plugins"]
    assert entry == {"source": {"source": "directory", "path": str(mirror.resolve())}}


def test_copilot_enables_robotcode_without_rf_stack(tmp_path: Path, fake_home: Path) -> None:
    """Copilot CLI doesn't resolve dependencies: robotcode itself, never rf-stack."""
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "copilot", "--mode", "plugin", "--yes") == 0
    for path in (project / ".claude" / "settings.json", project / ".github" / "copilot" / "settings.json"):
        enabled = _settings(path)["enabledPlugins"]
        assert enabled["robotcode@robotframework-agent-plugins"] is True, path
        assert "rf-stack@robotframework-plugins" not in enabled, path


def test_no_robotcode_leaves_it_out(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "claude-code", "--mode", "plugin", "--yes", "--no-robotcode") == 0
    data = _settings(project / ".claude" / "settings.json")
    assert "robotframework-agent-plugins" not in data["extraKnownMarketplaces"]
    assert not any("rf-stack" in k or "robotcode" in k for k in data["enabledPlugins"])


def test_uninstall_removes_the_companion_entries(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    settings = project / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text('{"enabledPlugins": {"other@mkt": true}}\n', encoding="utf-8")
    assert _install(project, "--agent", "claude-code", "--mode", "plugin", "--yes") == 0
    assert main(["uninstall", "--agent", "claude-code", "--scope", "project", "--project", str(project)]) == 0
    data = _settings(settings)
    assert data.get("enabledPlugins") == {"other@mkt": True}
    assert "robotframework-agent-plugins" not in data.get("extraKnownMarketplaces", {})


def test_codex_adds_the_robotcode_marketplace_and_plugin(
    tmp_path: Path, fake_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil
    import subprocess
    calls: list[list[str]] = []

    class _Done:
        returncode = 0

    monkeypatch.setattr(shutil, "which", lambda name, **_: f"/usr/bin/{name}")
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: (calls.append(cmd) if cmd[0] == "codex" else None) or _Done())
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "codex", "--mode", "plugin", "--yes") == 0
    assert calls[-2:] == [
        ["codex", "plugin", "marketplace", "add", "robotcodedev/robotframework-agent-plugins"],
        ["codex", "plugin", "add", "robotcode@robotframework-agent-plugins"],
    ]
    assert not any("rf-stack" in " ".join(c) for c in calls)


def test_cursor_prints_the_robotcode_steps(tmp_path: Path, fake_home: Path,
                                          capsys: pytest.CaptureFixture[str]) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "cursor", "--mode", "plugin") == 0
    out = " ".join(capsys.readouterr().out.split())
    assert "https://github.com/robotcodedev/robotframework-agent-plugins" in out
    assert "robotcode@robotframework-agent-plugins" in out


@pytest.mark.parametrize("agent", ["codex", "copilot", "cursor", "opencode", "goose", "claude-desktop"])
def test_installer_skips_rf_stack_outside_claude_code(tmp_path: Path, fake_home: Path, agent: str,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario "Installer skips rf-stack outside Claude Code" (all plugins, files and plugin mode)."""
    import shutil
    import subprocess

    class _Done:
        returncode = 0

    monkeypatch.setattr(shutil, "which", lambda name, **_: f"/usr/bin/{name}")
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: _Done())
    project = tmp_path / "proj"
    project.mkdir()
    for mode in ("files", "plugin"):
        assert _install(project, "--agent", agent, "--mode", mode, "--plugins", "all", "--yes") == 0
    assert not list(project.rglob("rf-stack*"))
    for settings in project.rglob("settings.json"):
        assert "rf-stack" not in settings.read_text(encoding="utf-8"), settings


# --- file mode: the robotcode skill, only with --robotcode-source (design D7) -----------

import io  # noqa: E402
import socket  # noqa: E402
import tarfile  # noqa: E402

from robotframework_plugins import _robotcode_skill  # noqa: E402


def _fixture_clone(root: Path) -> Path:
    """A clone of robotframework-agent-plugins, reduced to the robotcode skill."""
    skill = root / "plugins" / "robotcode" / "skills" / "robotcode"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: robotcode\ndescription: Drive the robotcode CLI.\n---\nBody\n",
                                    encoding="utf-8")
    (skill / "references" / "install.md").write_text("install\n", encoding="utf-8")
    (root / "plugins" / "robotcode" / "LICENSE").write_text("Apache License 2.0\n", encoding="utf-8")
    return root


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args, **kwargs):
        raise AssertionError(f"network call during install: {args[:2]!r}")

    for target, name in ((socket.socket, "connect"), (socket, "create_connection"), (socket, "getaddrinfo")):
        monkeypatch.setattr(target, name, refuse)


def _skill_dirs(root: Path, exclude: Path | None = None) -> list[Path]:
    """Installed robotcode skill folders under ``root`` (not the fixture clone itself)."""
    found = {p.parent for p in root.rglob("SKILL.md") if p.parent.name == "robotcode"}
    return sorted(d for d in found if exclude is None or exclude not in d.parents)


def test_file_mode_copies_the_skill_from_a_local_source(tmp_path: Path, fake_home: Path, no_network: None) -> None:
    """Scenario "File mode copies the skill from a local source"."""
    project = tmp_path / "proj"
    project.mkdir()
    clone = _fixture_clone(tmp_path / "clone")
    assert _install(project, "--agent", "opencode", "--mode", "files", "--yes",
                    "--robotcode-source", str(clone)) == 0
    [skill] = _skill_dirs(project)
    assert (skill / "LICENSE").read_text(encoding="utf-8").startswith("Apache")
    assert (skill / "references" / "install.md").is_file()
    from robotframework_plugins import manifest as _m
    manifest = _m.manifest_path_for("project", project)
    assert "robotcode" in {f["plugin"] for ins in json.loads(manifest.read_text())["installations"] for f in ins["files"]}
    # A later install without the flag keeps the copy.
    assert _install(project, "--agent", "opencode", "--mode", "files", "--yes") == 0
    assert _skill_dirs(project)
    assert main(["uninstall", "--agent", "opencode", "--scope", "project", "--project", str(project)]) == 0
    assert _skill_dirs(project) == []


def test_file_mode_stays_offline_by_default(tmp_path: Path, fake_home: Path, no_network: None,
                                           capsys: pytest.CaptureFixture[str]) -> None:
    """Scenario "File mode stays offline by default"."""
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(project, "--agent", "opencode", "--mode", "files", "--yes") == 0
    assert _skill_dirs(project) == []
    out = " ".join(capsys.readouterr().out.split())
    assert "--robotcode-source" in out and "git clone --depth 1 --branch robotcode--v2.8.0" in out


@pytest.mark.parametrize("agent", ["claude-code", "codex", "cursor", "copilot"])
def test_file_mode_skill_for_other_agents(tmp_path: Path, fake_home: Path, no_network: None, agent: str) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    clone = _fixture_clone(tmp_path / "clone")
    assert _install(project, "--agent", agent, "--mode", "files", "--yes", "--robotcode-source", str(clone)) == 0
    skills = _skill_dirs(fake_home, exclude=clone)
    assert skills and all((s / "LICENSE").is_file() for s in skills)


def test_bad_source_fails_cleanly(tmp_path: Path, fake_home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    empty = tmp_path / "empty"
    empty.mkdir()
    assert _install(project, "--agent", "opencode", "--mode", "files", "--yes", "--robotcode-source", str(empty)) == 1
    assert "no robotcode skill" in " ".join(capsys.readouterr().err.split())


def _tar(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, data in entries.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_archive_extracts_only_the_robotcode_plugin(tmp_path: Path) -> None:
    archive = tmp_path / "a.tar.gz"
    archive.write_bytes(_tar({
        "repo-tag/plugins/robotcode/skills/robotcode/SKILL.md": b"---\nname: robotcode\n---\n",
        "repo-tag/plugins/robotcode/LICENSE": b"Apache",
        "repo-tag/README.md": b"not taken",
        "repo-tag/plugins/other/x.md": b"not taken",
    }))
    out = _robotcode_skill._extract_archive(archive, tmp_path / "repo")
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        "plugins/robotcode/LICENSE", "plugins/robotcode/skills/robotcode/SKILL.md"]


def test_archive_with_an_unsafe_entry_is_refused(tmp_path: Path) -> None:
    archive = tmp_path / "a.tar.gz"
    archive.write_bytes(_tar({"repo-tag/plugins/robotcode/../../evil": b"x"}))
    with pytest.raises(_robotcode_skill.SkillSourceError):
        _robotcode_skill._extract_archive(archive, tmp_path / "repo")
