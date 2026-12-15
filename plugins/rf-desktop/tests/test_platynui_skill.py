"""Tests for the rf-platynui skill.

Two layers:

1. **Structural** (always run) — the skill directory, frontmatter, references,
   and examples exist and the skill documents the correct library
   (``PlatynUI.BareMetal``, not the placeholder ``PlatynUI``).

2. **Keyword fidelity** (run when ``PlatynUI`` is installed, else skipped) —
   every keyword name the skill claims must be a real keyword in
   ``PlatynUI.BareMetal`` per ``robot.libdoc``. libdoc is display-free (the
   native runtime is lazy), so installing ``robotframework-PlatynUI`` in CI is
   enough — no desktop/AT-SPI needed. Verified against 0.14.0.dev26 and 0.14.0.dev93.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = ROOT / "plugins" / "rf-desktop" / "skills" / "rf-platynui"
SKILL_MD = SKILL_DIR / "SKILL.md"

# The PlatynUI.BareMetal keyword names the skill documents (keywords-reference.md).
# This list IS the skill's claim; the fidelity test checks it against the library.
DOCUMENTED_KEYWORDS = {
    "Activate Window",
    "Bring To Front",
    "Close Window",
    "Focus",
    "Get Attribute Value",
    "Get Element At Point",
    "Pointer Scroll",
    "Set Query Settings",
    "Wait Until Attribute Value",
    "Wait Until Exists",
    "Wait Until Gone",
    "Wait Until Query",
    "Get Pointer Position",
    "Highlight",
    "Keyboard Press",
    "Keyboard Release",
    "Keyboard Type",
    "Maximize Window",
    "Minimize Window",
    "Move And Resize Window",
    "Move Window",
    "Pointer Click",
    "Pointer Move To",
    "Pointer Multi Click",
    "Pointer Press",
    "Pointer Release",
    "Query",
    "Resize Window",
    "Restore Window",
    "Set Root",
    "Take Screenshot",
}

_PLATYNUI_INSTALLED = importlib.util.find_spec("PlatynUI") is not None


# --- Structural (always) --------------------------------------------------


def test_skill_structure_exists() -> None:
    assert SKILL_MD.is_file(), "SKILL.md missing"
    assert (SKILL_DIR / "references").is_dir(), "references/ missing"
    assert (SKILL_DIR / "assets" / "examples").is_dir(), "assets/examples/ missing"
    # At least one reference and one example.
    assert any((SKILL_DIR / "references").glob("*.md"))
    assert any((SKILL_DIR / "assets" / "examples").glob("*.robot"))


def test_skill_frontmatter() -> None:
    content = SKILL_MD.read_text(encoding="utf-8")
    assert content.startswith("---"), "missing frontmatter"
    end = content.find("---", 3)
    assert end != -1, "unclosed frontmatter"
    fm = content[3:end]
    assert "name: rf-platynui" in fm, "frontmatter name must be rf-platynui"
    assert "description:" in fm and "PlatynUI" in fm


def test_skill_documents_baremetal_not_placeholder() -> None:
    content = SKILL_MD.read_text(encoding="utf-8")
    assert "PlatynUI.BareMetal" in content, "skill must document PlatynUI.BareMetal"
    # The footgun + placeholder status must be disclosed somewhere in the skill.
    refs = " ".join(p.read_text(encoding="utf-8") for p in SKILL_DIR.rglob("*.md"))
    blob = content + refs
    assert "placeholder" in blob.lower(), "must note the high-level PlatynUI is a placeholder"
    assert "--pre" in blob or "0.14.0.dev" in blob, "must disclose the pre-release install"


# --- Keyword fidelity (skip if PlatynUI absent) ---------------------------


@pytest.mark.skipif(not _PLATYNUI_INSTALLED, reason="PlatynUI not installed")
def test_documented_keywords_exist_in_library() -> None:
    from robot import libdoc

    ld = libdoc.LibraryDocumentation("PlatynUI.BareMetal")
    actual = {k.name for k in ld.keywords}
    missing = DOCUMENTED_KEYWORDS - actual
    assert not missing, (
        f"skill documents keywords absent from PlatynUI.BareMetal "
        f"{ld.version}: {sorted(missing)}"
    )


@pytest.mark.skipif(not _PLATYNUI_INSTALLED, reason="PlatynUI not installed")
def test_high_level_platynui_is_placeholder() -> None:
    """Guards that we are pinned to new_core: the high-level PlatynUI library is
    a single-keyword placeholder there (sanity that the docs match reality)."""
    from robot import libdoc

    ld = libdoc.LibraryDocumentation("PlatynUI")
    names = {k.name for k in ld.keywords}
    assert names == {"Dummy Keyword"}, (
        f"expected the placeholder PlatynUI library, got keywords: {sorted(names)}"
    )


def test_distributed_under_same_identifier() -> None:
    """The plugin copy uses the same rf-platynui dir and name (skill-metadata-conformance)."""
    for channel in ("plugins/rf-desktop/skills",):
        md = ROOT / channel / "rf-platynui" / "SKILL.md"
        assert md.is_file(), md
        assert "\nname: rf-platynui\n" in md.read_text(encoding="utf-8"), md


# --- robotcode-sessions: discovery, live session, Linux accuracy, install range ----

REFS = SKILL_DIR / "references"


def _text(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def _before_keywords() -> str:
    return SKILL_MD.read_text(encoding="utf-8").split("## Core Keywords Quick Reference", 1)[0]


def test_discovery_section_present() -> None:
    """platynui-skill "Discovery section present": before the keyword reference."""
    head = " ".join(_before_keywords().split())
    assert "## Discover the live tree first" in _before_keywords()
    assert "snapshot" in head and "--no-attrs" in head and "/@*'" in head
    assert "Don't run `snapshot` without `--no-attrs`" in head and "35 KB" in head


def test_no_guessed_attribute_names() -> None:
    """platynui-skill "No guessed attribute names"."""
    head = " ".join(_before_keywords().split())
    assert "Don't guess roles, names or attribute names" in head and "query timeout" in head
    assert 'query "<xpath>/@*"` instead of trying attribute names one by one' in head


def test_discovery_without_the_cli() -> None:
    """platynui-skill "Discovery without the CLI": Query in a REPL session, no throwaway files."""
    head = " ".join(_before_keywords().split())
    assert "Without `platynui-cli`" in head and "`Query` and `Get Attribute Value` in a robotcode REPL session" in head
    assert "not in throwaway `.robot` files" in head


def test_live_session_loop_documented() -> None:
    """platynui-skill "Loop documented with commands"."""
    live = _text(REFS / "live-session.md")
    order = ["robotcode session start repl", "robotcode session send <ID> 'Keyboard Type",
             "platynui-cli query", "robotcode session send <ID> 'Pointer Click", ".save -t",
             "robotcode session stop <ID>", "robotcode session start debug --break-on-exception"]
    positions = [live.index(step) for step in order]
    assert positions == sorted(positions)
    skill = _text(SKILL_MD)
    assert "## Live session" in SKILL_MD.read_text(encoding="utf-8") and "references/live-session.md" in skill


def test_application_outlives_the_session() -> None:
    """platynui-skill "The application outlives the session"."""
    live = _text(REFS / "live-session.md")
    assert "The desktop application keeps running between sessions and between steps" in live
    assert "piped `robotcode repl` call per step" in live and "older than 2.9" in live
    assert "Set Root" in live and "query settings" in live


def test_debug_pause_shows_the_live_ui() -> None:
    """platynui-skill "Debug pause shows the live UI"."""
    live = _text(REFS / "live-session.md")
    pause = live.split("A failing test: pause at the failure", 1)[1].split("Stop every session", 1)[0]
    assert "--break-on-exception" in pause and "platynui-cli query" in pause and "robotcode session stop" in pause


def test_real_desktop_warning() -> None:
    """platynui-skill "Agent works on the real desktop"."""
    live = _text(REFS / "live-session.md")
    assert "click and type on the real desktop" in live and "separate X11 display" in live
    for part in ("Xvfb", "dbus-run-session", "at-spi-bus-launcher --launch-immediately", "GDK_BACKEND=x11",
                 "unset WAYLAND_DISPLAY"):
        assert part in live, part


def test_platynui_traps_documented() -> None:
    """platynui-skill "Opaque Query output" and "Named arguments", with versions."""
    traps = _text(REFS / "live-session.md").split("## PlatynUI traps in a session", 1)[1]
    assert "robotcode 2.9.0 and PlatynUI 0.14.0.dev93" in traps
    assert "UiNode(runtime_id=" in traps and "Get Attribute Value ${node} Name" in traps
    assert 'platynui-cli query "<xpath>/@Name"' in traps and "(`${node}`)" in traps
    assert "Take Screenshot filename=EMBED" in " ".join(traps.replace("`", "").split()) or \
        "`filename=EMBED`" in traps
    assert "Set Query Settings {'timeout': 2}" in traps.replace("`", "") and "TypeError" in traps
    assert "No element matched 'EMBED'" in traps


def test_window_example_works_on_linux() -> None:
    """platynui-skill "Window example works on Linux": the Frame form next to the Window form."""
    skill = SKILL_MD.read_text(encoding="utf-8")
    assert "//control:Frame[" in skill and "top-level window is `Frame`, not `Window`" in " ".join(skill.split())
    locators = _text(REFS / "locators-and-queries.md")
    assert "A top-level window has the role `Frame`, not `Window`" in locators


def test_check_box_state_on_linux() -> None:
    """platynui-skill "Check box state on Linux"."""
    for path in (SKILL_MD, REFS / "locators-and-queries.md"):
        text = _text(path)
        assert "native:Accessible.State" in text and "`Checked`" in text, path.name
        assert "no `Value` or `ToggleState`" in text or "There is no `Value` and no `ToggleState`" in text, path.name


def test_window_list_on_gtk() -> None:
    """platynui-skill "window --list on GTK"."""
    cli = _text(REFS / "cli-and-inspector.md")
    assert "default XPath //control:Window: lists no GTK window on Linux" in cli
    assert 'platynui-cli window --list "//control:Frame"' in cli


def test_cli_installed_with_the_library_extra() -> None:
    """platynui-skill "CLI installed with the library extra"."""
    for path in (SKILL_MD, REFS / "install.md", REFS / "platform-setup.md", REFS / "cli-and-inspector.md"):
        text = _text(path)
        assert "robotframework-PlatynUI[cli" in text and ">=0.14.0.dev26,<0.15" in text, path.name
        for line in path.read_text(encoding="utf-8").splitlines():
            if "uv tool install" in line and "platynui" in line:
                assert "outside a project" in line.lower(), (path.name, line)
