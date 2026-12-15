"""Tests for scripts/check-skill-keywords.py (library-skill keyword checker,
spec skill-content-verification)."""

from __future__ import annotations

import contextlib
import functools
import importlib.util
import io
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("tomllib")  # checker reads its allowlist with tomllib (3.11+)


def _tool(name: str) -> bool:
    return (Path(sys.executable).parent / name).is_file() or shutil.which(name) is not None


if not (_tool("robotcode") and _tool("robocop")):
    pytest.skip("the checker needs robotcode and robocop (robotcode[all])", allow_module_level=True)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "check-skill-keywords.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "skill_keywords"
EMPTY_ALLOWLIST = FIXTURES / "empty-allowlist.toml"


def _load_checker():
    spec = importlib.util.spec_from_file_location("check_skill_keywords", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_skill_keywords"] = module
    spec.loader.exec_module(module)
    return module


checker = _load_checker()


def run(capsys, skills_root: Path, allowlist: Path = EMPTY_ALLOWLIST, *extra: str):
    code = checker.main(["--skills-root", str(skills_root), "--allowlist", str(allowlist), *extra])
    return code, capsys.readouterr().out


def test_library_with_non_ascii_docs_loads_under_windows_code_page(monkeypatch):
    # BuiltIn's docs contain characters cp1252 can't encode; robotcode must still answer.
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    checker.robotcode_keywords.cache_clear()
    keywords = checker.robotcode_keywords("BuiltIn")
    assert keywords and "Should Be Equal" in keywords


@pytest.fixture
def browser():
    return pytest.importorskip("Browser")


# (a) + (d) + (h)
def test_clean_fixture_passes(capsys, browser):
    """Settings lines, multi-assign, IF/FOR/VAR, inline IF, wrappers, indented
    fenced blocks, header-less test names and locally defined (embedded-arg)
    user keywords produce no findings."""
    code, out = run(capsys, FIXTURES / "clean")
    assert code == 0, out
    assert "browser: checked 3 files, 0 findings" in out
    assert "RESULT: OK" in out


# (b)
def test_deprecated_keyword_fails(capsys, browser):
    code, out = run(capsys, FIXTURES / "deprecated")
    assert code == 1
    # Browser marked this keyword deprecated, and newer releases removed it
    # entirely (then it is UNKNOWN). Either way the checker must fail it.
    if "DEPRECATED Wait Until Network Is Idle" in out:
        assert "Wait For Load State" in out  # libdoc deprecation text names the replacement
        kind = "DEPRECATED"
    else:
        kind = "UNKNOWN"
    assert f"browser SKILL.md:4 {kind} Wait Until Network Is Idle" in out
    # wrapped keyword name on a "..." continuation row is checked too, on its own line
    assert f"browser SKILL.md:6 {kind} Wait Until Network Is Idle" in out


# (c)
def test_unknown_keyword_fails_with_suggestion(capsys, browser):
    code, out = run(capsys, FIXTURES / "unknown")
    assert code == 1
    assert "browser SKILL.md:4 UNKNOWN Fill ~" in out
    assert "Fill Text" in out
    # keyword-name argument of a wrapper keyword is checked too
    assert "browser SKILL.md:5 UNKNOWN Get Titel ~ Get Title" in out


def test_wrong_argument_count_fails(capsys, browser):
    # Scenario "Wrong argument count fails": RobotCode's argument message.
    code, out = run(capsys, FIXTURES / "args")
    assert code == 1
    assert "browser SKILL.md:4 ARGS Convert To Upper Case ~" in out
    assert "expected 1 argument, got 3" in out


# (e)
def test_run_keyword_if_fails(capsys, browser):
    code, out = run(capsys, FIXTURES / "legacy")
    assert code == 1
    assert "browser SKILL.md:4 LEGACY Run Keyword If" in out


# (f)
def test_allowlisted_call_passes(capsys, browser):
    code, out = run(capsys, FIXTURES / "allowlisted", FIXTURES / "allowlisted" / "allow.toml")
    assert code == 0, out
    assert "UNKNOWN" not in out


def test_unallowlisted_call_fails(capsys, browser):
    code, out = run(capsys, FIXTURES / "allowlisted")
    assert code == 1
    assert "UNKNOWN Create New Item" in out


def test_stale_allowlist_entry_fails(capsys, browser):
    code, out = run(capsys, FIXTURES / "allowlisted", FIXTURES / "allowlisted" / "stale.toml")
    assert code == 1
    assert "STALE allowlist entry" in out
    assert "Keyword That Is Gone" in out
    assert "UNKNOWN Create New Item" not in out


# (g)
def test_wait_for_condition_get_prefix_fails(capsys, browser):
    code, out = run(capsys, FIXTURES / "waitcond")
    assert code == 1
    assert "BAD-ARG Wait For Condition    Get Text" in out
    assert "Element States" in out


def test_output_is_deterministic(capsys, browser):
    first = run(capsys, FIXTURES / "unknown")
    second = run(capsys, FIXTURES / "unknown")
    assert first == second


def test_missing_library_is_reported_as_skipped(capsys, monkeypatch):
    monkeypatch.setitem(checker.SKILL_LIBRARIES, "browser", "NoSuchLibraryForSkillCheck")
    code, out = run(capsys, FIXTURES / "clean")
    assert code == 0
    assert "browser: skipped (library not installed" in out
    code, out = run(capsys, FIXTURES / "clean", EMPTY_ALLOWLIST, "--require-all")
    assert code == 1


# (i) real tree, one test per library skill; the checker runs once for all six


@functools.lru_cache(maxsize=1)
def _real_tree_output() -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        checker.main([])
    return buf.getvalue()


@pytest.mark.parametrize(
    ("skill", "module"),
    [
        ("browser", "Browser"),
        ("selenium", "SeleniumLibrary"),
        ("appium", "AppiumLibrary"),
        ("requests", "RequestsLibrary"),
        ("restinstance", "REST"),
        ("platynui", "PlatynUI"),
    ],
)
def test_real_skill_is_clean(skill, module):
    pytest.importorskip(module)
    out = _real_tree_output()
    findings = [line for line in out.splitlines() if line.startswith(f"{skill} ")]
    stale = [line for line in out.splitlines() if line.startswith("STALE") and f"skill={skill} " in line]
    assert not findings, "\n".join(findings)
    assert not stale, "\n".join(stale)
    assert f"{skill}: checked " in out
    assert f"{skill}: skipped" not in out


# robotcode 2.9.0 `analyze code` diagnostics, recorded 2026-12-15 (robotcode-sessions task 2.3).
@pytest.mark.parametrize(("code", "message", "kind"), [
    ("KeywordNotFound", "No keyword with name 'Nope Keyword' found.", "UNKNOWN"),
    ("DataError", "Keyword 'BuiltIn.Should Be Equal' expected 2 to 10 arguments, got 0.", "ARGS"),
    ("LibraryNotFound", "Importing library 'NoSuchLib' failed: ModuleNotFoundError", None),
    ("ImportContainsErrors", "Import definition contains errors.", None),
    ("ResourceNotFound", "Resource file 'missing.resource' does not exist.", None),
    ("VariableNeedsPythonEvaluation", "Replacing variables from setting 'Variables' failed", None),
    ("DataError", "Importing test library 'NoSuchLib' failed: ModuleNotFoundError", None),  # 2.8 shape
])
def test_classify_robotcode_29_diagnostics(code: str, message: str, kind: str | None) -> None:
    assert checker.classify(code, message) == kind
