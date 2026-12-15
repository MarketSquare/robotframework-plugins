"""Tests for the rf-setup skill.

Two layers:

1. **Structural** (always run) — directory, frontmatter, references, the
   tool-detection table, Python floors, the no-global-install rule and the
   companion-skill links are present.

2. **Example validity** — the TOML examples parse, the smoke test passes
   ``robot --dryrun`` (skipped if Robot Framework is absent) and the GitHub
   Actions example is valid YAML (skipped if PyYAML is absent). The install
   recipes themselves were run manually against uv 0.9.26 / Poetry 2.4.1 /
   pip 26 on 2026-09-26; they need network access and minutes, so CI doesn't
   repeat them.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest
from _plugins import skill_mds

try:  # Python 3.11+; the CI matrix still includes 3.10
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

needs_tomllib = pytest.mark.skipif(tomllib is None, reason="tomllib needs Python 3.11+")

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = ROOT / "plugins" / "rf-core" / "skills" / "rf-setup"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
EXAMPLES = SKILL_DIR / "assets" / "examples"

EXPECTED_REFERENCES = {
    "uv.md",
    "venv-pip.md",
    "poetry.md",
    "cli-tools.md",
    "libraries.md",
    "project-layout.md",
    "ci.md",
    "troubleshooting.md",
}

COMPANION_SKILLS = {
    "rf-browser",
    "rf-selenium",
    "rf-appium",
    "rf-requests",
    "rf-restinstance",
    "rf-platynui",
}


def _skill_text() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


# --- Structural (always) --------------------------------------------------


def test_skill_structure_exists() -> None:
    assert SKILL_MD.is_file(), "SKILL.md missing"
    assert REFERENCES.is_dir(), "references/ missing"
    assert EXAMPLES.is_dir(), "assets/examples/ missing"
    assert any(EXAMPLES.iterdir()), "assets/examples/ is empty"


def test_skill_frontmatter() -> None:
    content = _skill_text()
    assert content.startswith("---"), "missing frontmatter"
    end = content.find("---", 3)
    assert end != -1, "unclosed frontmatter"
    fm = content[3:end]
    assert "name: rf-setup" in fm, "frontmatter name must be rf-setup"
    desc = fm.split("description:", 1)[1].lower()
    for word in ("install", "uv", "venv", "poetry"):
        assert word in desc, f"description should mention {word!r}"


def test_all_references_present() -> None:
    present = {p.name for p in REFERENCES.glob("*.md")}
    missing = EXPECTED_REFERENCES - present
    assert not missing, f"missing references: {sorted(missing)}"


def test_skill_md_links_resolve() -> None:
    links = set(re.findall(r"(?:references|assets/examples)/[\w.-]+", _skill_text()))
    assert links, "SKILL.md should link to references"
    broken = sorted(link for link in links if not (SKILL_DIR / link).exists())
    assert not broken, f"broken links in SKILL.md: {broken}"


def test_skill_md_stays_a_router() -> None:
    assert len(_skill_text().splitlines()) <= 200, "SKILL.md should stay <= 200 lines"


def test_detection_table_maps_lockfiles_to_tools() -> None:
    content = _skill_text()
    rows = [ln for ln in content.splitlines() if ln.startswith("|")]
    def row_with(marker: str) -> str:
        return next((r for r in rows if marker in r), "")
    assert "uv" in row_with("uv.lock")
    assert "Poetry" in row_with("poetry.lock")
    assert "pip" in row_with("requirements")
    assert "uv" in row_with("New project") or "uv" in row_with("Nothing")


def test_python_floors_and_recommendation() -> None:
    content = _skill_text()
    assert "Python 3.12" in content
    assert "2026-09-26" in content, "floors must carry the date they were checked"
    for floor in ("3.10", "3.11", "3.12"):
        assert floor in content


def test_no_global_install_rule() -> None:
    content = _skill_text()
    assert "sudo pip" in content
    assert "pipx" in content and "uv tool" in content
    # Every documented install command in SKILL.md targets a project env.
    for line in content.splitlines():
        stripped = line.strip()
        assert not stripped.startswith("pip install"), f"bare pip install: {line}"
        assert not stripped.startswith("sudo "), f"sudo command: {line}"


def test_companion_skills_linked() -> None:
    content = _skill_text()
    missing = {s for s in COMPANION_SKILLS if s not in content}
    assert not missing, f"missing companion skills: {sorted(missing)}"


def test_project_layout_points_to_language_skill() -> None:
    """setup-skill delta (add-rf-language-skill): pointer, libraries/, PyYAML, plain robot."""
    text = (REFERENCES / "project-layout.md").read_text(encoding="utf-8")
    assert "rf-language" in text
    for retired in ("rf-resource-architect", "resource_architect", "rf-keyword-design", "rf-test-design"):
        assert retired not in text, retired
    assert "libraries/" in text and "--pythonpath libraries" in text and "python-path" in text
    assert "uv add pyyaml" in text and "PyYAML" in text
    assert re.search(r"JSON variable files[^\n]*no extra package", text)
    assert re.search(r"robot [^\n]*--variablefile variables/\w+\.yaml", text)
    assert "does **not** read `robot.toml`" in text and "only robotcode" in text
    assert 'variable-files = ["variables/staging.yaml"]' in text


def test_companion_table_names_language_skill() -> None:
    section = _skill_text().split("## Companion Skills", 1)[1]
    assert "`rf-language`" in section
    assert "rf-resource-architect" not in section


def test_troubleshooting_covers_required_problems() -> None:
    text = (REFERENCES / "troubleshooting.md").read_text(encoding="utf-8").lower()
    for topic in ("wrong interpreter", "externally-managed-environment", "post-install step",
                  "python too old", "powershell"):
        assert topic in text, f"troubleshooting lacks {topic!r}"


def test_venv_activation_for_all_shells() -> None:
    text = (REFERENCES / "venv-pip.md").read_text(encoding="utf-8")
    for cmd in ("source .venv/bin/activate", "Activate.ps1", "activate.bat", ".venv/bin/python -m"):
        assert cmd in text, f"venv-pip.md lacks {cmd!r}"


def test_library_steps_live_in_the_library_skills() -> None:
    """setup-skill: rf-setup keeps a library-to-plugin table, not the recipes."""
    text = (REFERENCES / "libraries.md").read_text(encoding="utf-8")
    for recipe in ("rfbrowser install", "rfbrowser init", "Browser.entry", "appium driver install", "npm install -g"):
        assert recipe not in text, recipe
    assert "references/install.md" in text
    for skill, plugin in (("rf-browser", "rf-web"), ("rf-appium", "rf-mobile"), ("rf-platynui", "rf-desktop")):
        assert f"`{skill}` (plugin `{plugin}`)" in text


def test_every_other_skill_links_to_setup() -> None:
    for md in skill_mds():
        if md.parent.name == "rf-setup":
            continue
        companion = md.read_text(encoding="utf-8").split("## Companion Skills", 1)[-1]
        assert "`rf-setup`" in companion, md.parent.name


def test_robotcode_is_a_prerequisite_step() -> None:
    text = _skill_text()
    step = text.split("## Required: robotcode in the project environment", 1)[1].split("\n## ", 1)[0]
    for cmd in ('uv add --dev "robotcode[all]>=2.9"', 'poetry add --group dev "robotcode[all]>=2.9"',
                'pip install "robotcode[all]>=2.9"'):
        assert cmd in step, cmd
    for word in ("`runner`", "`analyze`", "`repl`", "Robocop", "robotcode[runner]", "robotcode discover info"):
        assert word in step, word
    step3 = text.split("## Step 3", 1)[1].split("\n## ", 1)[0]
    assert 'uv add --dev "robotcode[all]>=2.9"' in step3 and "uv run robotcode --version" in step3


def test_library_table_has_no_robotcode_or_robocop_row() -> None:
    table = _skill_text().split("## Step 4", 1)[1].split("\n## ", 1)[0]
    assert "rf-robotcode" not in table
    assert "| Robocop" not in table and "| robotcode" not in table


def test_verification_uses_robotcode() -> None:
    step5 = _skill_text().split("## Step 5", 1)[1].split("\n## ", 1)[0]
    assert "robotcode discover info" in step5 and "robotcode analyze code" in step5


# --- Example validity -----------------------------------------------------


@needs_tomllib
@pytest.mark.parametrize("name", ["pyproject.uv.toml", "pyproject.poetry.toml", "robot.toml"])
def test_toml_examples_parse(name: str) -> None:
    with (EXAMPLES / name).open("rb") as fh:
        data = tomllib.load(fh)
    assert data, f"{name} is empty"


@needs_tomllib
def test_poetry_example_uses_non_package_mode() -> None:
    with (EXAMPLES / "pyproject.poetry.toml").open("rb") as fh:
        data = tomllib.load(fh)
    assert data["tool"]["poetry"]["package-mode"] is False


@needs_tomllib
def test_uv_example_pins_python_floor() -> None:
    with (EXAMPLES / "pyproject.uv.toml").open("rb") as fh:
        data = tomllib.load(fh)
    assert data["project"]["requires-python"] == ">=3.12"
    assert "dev" in data["dependency-groups"]


@pytest.mark.skipif(importlib.util.find_spec("robot") is None, reason="robotframework not installed")
def test_smoke_example_passes_dryrun(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "robot", "--dryrun", "--outputdir", str(tmp_path),
         str(EXAMPLES / "smoke.robot")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_github_actions_example_is_valid_yaml() -> None:
    yaml = pytest.importorskip("yaml")
    data = yaml.safe_load((EXAMPLES / "github-actions-robot.yml").read_text(encoding="utf-8"))
    steps = data["jobs"]["robot"]["steps"]
    runs = " ".join(step.get("run", "") for step in steps)
    assert "uv sync --locked" in runs and "uv run robot" in runs


def test_distributed_under_same_identifier() -> None:
    """The plugin copy uses the same rf-setup dir and name (skill-metadata-conformance)."""
    for channel in ("plugins/rf-core/skills",):
        md = ROOT / channel / "rf-setup" / "SKILL.md"
        assert md.is_file(), md
        assert "\nname: rf-setup\n" in md.read_text(encoding="utf-8"), md


# --- robotcode-sessions: what needs robotcode 2.9 (setup-skill "Setup explains what needs robotcode 2.9")

def _robotcode_step() -> str:
    return " ".join(_skill_text().split("## Required: robotcode in the project environment", 1)[1]
                    .split("\n## ", 1)[0].split())


def test_no_such_command_session_means_upgrade() -> None:
    """Scenario "No such command 'session'": ask, upgrade to 2.9, don't reinstall at 2.8."""
    step = _robotcode_step()
    assert "`No such command 'session'`" in step and "ask the user" in step
    assert "robotcode[all]>=2.9" in step and "Don't reinstall `robotcode[all]` at 2.8" in step
    assert "Why ≥ 2.9:** `robotcode session`" in step


def test_missing_extra_in_both_error_forms() -> None:
    """Scenario "Missing extra in the 2.9 error form": both forms lead to `robotcode[all]`."""
    step = _robotcode_step()
    assert "`Error: No such command …`" in step and "`[ ERROR ] No such command …`" in step
    assert "installed without its extras: install `robotcode[all]`" in step


def test_upgrade_command_has_no_prerelease_option() -> None:
    """Scenario "Upgrade command": the uv command is the plain `>=2.9` requirement."""
    step = _robotcode_step()
    assert 'uv add --dev "robotcode[all]>=2.9"' in step
    assert "--prerelease" not in step and "--pre " not in step
    assert "`session`" in step and "`repl` (`doc`, `repl`, `session`, `robot-debug`)" in step
