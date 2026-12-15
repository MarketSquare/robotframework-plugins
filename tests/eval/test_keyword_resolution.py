"""keywords_resolve check: robotcode analyze code against the installed
libraries (spec skill-eval-harness, "Static keyword resolution uses the
installed libraries")."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from rf_skill_eval.domain.run import Run
from rf_skill_eval.domain.task import Task
from rf_skill_eval.grader.robot_runner import robotcode_binary
from rf_skill_eval.scoring.deterministic import check_keywords_resolve
from rf_skill_eval.scoring.keyword_resolution import _library_keywords, resolve_suite_keywords

pytestmark = pytest.mark.skipif(robotcode_binary() is None, reason="robotcode not installed")


def test_library_with_non_ascii_docs_loads_under_windows_code_page(monkeypatch, tmp_path):
    # BuiltIn's docs contain characters cp1252 can't encode; robotcode must still answer.
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    _library_keywords.cache_clear()
    assert "Should Be Equal" in (_library_keywords("BuiltIn", str(tmp_path)) or ())


def _run(workspace: Path) -> Run:
    now = datetime.now(UTC)
    return Run(
        id="r1",
        task_id="t",
        profile_name="treatment",
        started_at=now,
        finished_at=now,
        artifacts_dir=workspace,
        workspace_dir=workspace,
    )


@pytest.fixture
def ws(tmp_path: Path) -> Path:
    pytest.importorskip("AppiumLibrary")
    (tmp_path / "resources").mkdir()
    (tmp_path / "resources" / "app.resource").write_text(
        "*** Settings ***\nLibrary    AppiumLibrary\n\n"
        "*** Keywords ***\n"
        "Log In As ${user}\n"
        "    Input Text    accessibility_id=username_input    ${user}\n"
        "    Click Element    accessibility_id=login_button\n"
    )
    return tmp_path


_GOOD = """*** Settings ***
Library     AppiumLibrary
Resource    ../resources/app.resource

*** Test Cases ***
Login
    Open Application    http://127.0.0.1:4723    platformName=Android
    Given Log In As demo
    AppiumLibrary.Wait Until Element Is Visible    accessibility_id=welcome_text
    Should Be Equal    a    a
    [Teardown]    Close Application
"""


def _check(ws: Path, suite: str, **params: object) -> tuple[str, str]:
    (ws / "tests").mkdir(exist_ok=True)
    (ws / "tests" / "t.robot").write_text(suite)
    base: dict[str, object] = {"path": "tests/t.robot"}
    base.update(params)
    v = check_keywords_resolve(_run(ws), "kr", base)
    return v.status, v.details


def test_resolving_suite_passes(ws: Path) -> None:
    status, details = _check(ws, _GOOD, required_libraries=["AppiumLibrary"], min_calls=3)
    assert status == "passed", details


def test_unknown_keyword_fails(ws: Path) -> None:
    suite = _GOOD.replace("Close Application", "Close The Whole App")
    status, details = _check(ws, suite)
    assert status == "failed"
    assert "Close The Whole App" in details


def test_spec_params_rejected() -> None:
    # Scenario "Spec params rejected".
    for params in ({"specs": ["AppiumLibrary.json"]}, {"spec_dir": "eval/graders/specs"}):
        with pytest.raises(ValidationError) as exc_info:
            Task(id="t", skill="rf-appium", prompt="x",
                 grader_checks=[{"type": "keywords_resolve", "target": "t.robot", **params}])
        assert next(iter(params)) in str(exc_info.value)


def test_library_that_does_not_install_is_unresolved(ws: Path) -> None:
    suite = _GOOD.replace("Library     AppiumLibrary", "Library     AppiumLibrary\nLibrary     NoSuchLibZz")
    status, details = _check(ws, suite)
    assert status == "failed"
    assert "NoSuchLibZz" in details


def test_misspelled_keyword_fails(ws: Path) -> None:
    # Scenario "Misspelled keyword fails".
    suite = _GOOD.replace("Should Be Equal    a    a", "Convert To Uper Case    a")
    status, details = _check(ws, suite)
    assert status == "failed"
    assert "Convert To Uper Case" in details and "KeywordNotFound" in details


def test_wrong_argument_count_fails(ws: Path) -> None:
    suite = _GOOD.replace("Library     AppiumLibrary", "Library     AppiumLibrary\nLibrary     String").replace(
        "Should Be Equal    a    a", "Convert To Upper Case    a    b    c")
    status, details = _check(ws, suite)
    assert status == "failed"
    assert "argument errors" in details and "expected 1 argument, got 3" in details


def test_required_library_must_be_imported(ws: Path) -> None:
    suite = "*** Test Cases ***\nT\n    Log    hi\n"
    status, details = _check(ws, suite, required_libraries=["AppiumLibrary"], min_calls=0)
    assert status == "failed"
    assert "required library not imported" in details


def test_min_library_calls_enforced(ws: Path) -> None:
    status, details = _check(ws, _GOOD, min_calls=10)
    assert status == "failed"
    assert "expected >= 10" in details


def test_missing_suite_fails_not_skips(ws: Path) -> None:
    v = check_keywords_resolve(
        _run(ws), "kr", {"path": "tests/none.robot"}
    )
    assert v.status == "failed"


def test_directory_target_and_missing_resource(ws: Path) -> None:
    (ws / "tests").mkdir(exist_ok=True)
    (ws / "tests" / "a.robot").write_text(
        "*** Settings ***\nResource    ../resources/missing.resource\n"
        "*** Test Cases ***\nT\n    Log    x\n"
    )
    result = resolve_suite_keywords(ws / "tests", min_calls=0)
    assert not result.ok
    assert any("missing.resource" in u for u in result.unresolved_imports)


# --- library calls through user keywords (fix-desktop-eval-turn-overhead 3.1) ----

def _resolve(tmp_path: Path, suite: str, min_calls: int = 4):  # type: ignore[no-untyped-def]
    pytest.importorskip("PlatynUI")
    path = tmp_path / "calc.robot"
    path.write_text(suite)
    return resolve_suite_keywords(path, min_calls=min_calls)


def test_platynui_resolves_without_a_desktop(tmp_path: Path) -> None:
    # Scenario "PlatynUI resolves without a desktop" (no display needed).
    suite = (
        "*** Settings ***\nLibrary    PlatynUI.BareMetal\n\n"
        "*** Test Cases ***\nT\n    Pointer Click    //control:Button[@Id='num1Button']\n"
    )
    result = _resolve(tmp_path, suite, min_calls=1)
    assert result.counted_library_calls == 1
    assert result.ok, result.summary()


_WRAPPED = """*** Settings ***
Library    PlatynUI.BareMetal

*** Test Cases ***
Add
    Press Digit    1
    Press Digit    2
    Press Digit    3
    Get Attribute    //control:Text[@Id='CalculatorResults']    Name

*** Keywords ***
Press Digit
    [Arguments]    ${d}
    Pointer Click    //control:Button[@Id='num${d}Button']
"""


def test_library_keyword_wrapped_in_a_user_keyword_counts_per_call(tmp_path: Path) -> None:
    result = _resolve(tmp_path, _WRAPPED)
    assert (result.library_calls, result.counted_library_calls) == (2, 4)
    assert result.ok, result.summary()


def test_embedded_argument_wrapper_counts_per_call(tmp_path: Path) -> None:
    suite = (
        _WRAPPED.replace("    Press Digit    ", "    Press Digit ")
        .replace("Press Digit\n    [Arguments]    ${d}\n", "Press Digit ${d}\n")
    )
    result = _resolve(tmp_path, suite)
    assert not result.unknown, result.unknown
    assert result.counted_library_calls == 4
    assert result.ok


def test_builtin_only_suite_still_fails(tmp_path: Path) -> None:
    suite = (
        "*** Settings ***\nLibrary    PlatynUI.BareMetal\n\n"
        "*** Test Cases ***\nT\n    Log    hi\n    Should Be Equal    a    a\n"
    )
    result = _resolve(tmp_path, suite)
    assert result.counted_library_calls == 0
    assert not result.ok
    assert "expected >= 4" in result.summary()


def test_unused_user_keyword_adds_nothing(tmp_path: Path) -> None:
    body = "    Pointer Click    //control:Button[@Id='num1Button']\n" * 4
    suite = (
        "*** Settings ***\nLibrary    PlatynUI.BareMetal\n\n"
        "*** Test Cases ***\nT\n    Log    hi\n\n"
        f"*** Keywords ***\nNever Called\n{body}"
    )
    result = _resolve(tmp_path, suite)
    assert result.library_calls == 4
    assert result.counted_library_calls == 0
    assert not result.ok


def test_recursive_user_keyword_terminates(tmp_path: Path) -> None:
    suite = (
        "*** Settings ***\nLibrary    PlatynUI.BareMetal\n\n"
        "*** Test Cases ***\nT\n    Loop\n    Loop\n\n"
        "*** Keywords ***\nLoop\n"
        "    Pointer Click    //control:Button[@Id='num1Button']\n"
        "    Loop\n"
    )
    result = _resolve(tmp_path, suite, min_calls=2)
    assert result.counted_library_calls == 2
    assert result.ok


def test_fixtures_and_keyword_setup_count(tmp_path: Path) -> None:
    suite = (
        "*** Settings ***\nLibrary    PlatynUI.BareMetal\n"
        "Suite Setup    Bring Up\n\n"
        "*** Test Cases ***\nT\n    [Teardown]    Pointer Click    //control:Button[@Id='equalButton']\n"
        "    Log    x\n\n"
        "*** Keywords ***\nBring Up\n"
        "    [Setup]    Pointer Click    //control:Button[@Id='num1Button']\n"
        "    Bring To Front    //control:Window[@Name='Calculator' or @Name='Rechner']\n"
    )
    result = _resolve(tmp_path, suite, min_calls=3)
    assert result.counted_library_calls == 3, result.summary()


def test_summary_reports_sites_and_counted_calls(ws: Path) -> None:
    status, details = _check(ws, _GOOD, min_calls=10)
    assert status == "failed"
    assert "calls=7 library_calls=5 counted_library_calls=5" in details
    assert "(counted through user keywords)" in details


# --- robotcode 2.9 diagnostic codes (robotcode-sessions, task 2.2) -------------
# Recorded with robotcode 2.9.0 `analyze code` on 2026-12-15: a missing library,
# resource or variables file, a library and a variables file that raise on import,
# inline Python in an import path, a wrong argument count, an unknown keyword and
# variable, and an unclosed FOR.
_CODES_290 = [
    ("LibraryNotFound", "Importing library 'NoSuchLib' failed: ModuleNotFoundError", True),
    ("ImportContainsErrors", "Import definition contains errors.", True),
    ("ResourceNotFound", "Resource file 'missing.resource' does not exist.", True),
    ("VariablesNotFound", "Variable file 'missing_vars.py' does not exist.", True),
    ("VariableNeedsPythonEvaluation", "Replacing variables from setting 'Variables' failed", False),
    ("DataError", "Keyword 'BuiltIn.Should Be Equal' expected 2 to 10 arguments, got 0.", False),
    ("KeywordNotFound", "No keyword with name 'Nope Keyword' found.", False),
    ("VariableNotFound", "Variable '${undefined}' not found.", False),
    ("ModelError", "FOR loop must have closing END.", False),
    # robotcode 2.8 shape of a missing library
    ("DataError", "Importing test library 'NoSuchLib' failed: ModuleNotFoundError", True),
]


@pytest.mark.parametrize(("code", "message", "expected"), _CODES_290, ids=[c[0] for c in _CODES_290])
def test_import_failure_codes_of_robotcode_29(code: str, message: str, expected: bool) -> None:
    from rf_skill_eval.scoring.keyword_resolution import Diagnostic, is_import_failure

    assert is_import_failure(Diagnostic("t.robot", 1, code, message, 1)) is expected
