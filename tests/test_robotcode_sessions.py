"""Shipped skills and subagents drive the REPL and the debugger through sessions
(robotcode-sessions spec).

An agent whose shell tool can't write to a running command hangs on a bare
`robotcode repl` or `robotcode robot-debug`: both wait at their prompt for input
that never comes. Shipped texts start them as `robotcode session start repl|debug`,
or pipe a fixed input into them, or name them in a sentence that routes them
through a session or warns against the bare form.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# `robotcode session start repl|debug` doesn't contain these words, so sessions never match.
INTERACTIVE = re.compile(r"\brobotcode\s+(repl|robot-debug|run-debug)\b")
# A shell pipe into the command (`… | robotcode robot-debug`, also behind `uv run` and the like).
PIPED_IN = re.compile(r"\|\s*(?:timeout\s+\d+\s+)?(?:(?:uv|poetry|hatch|pdm)\s+run\s+)?"
                      r"robotcode\s+(?:repl|robot-debug|run-debug)\b")
# Input redirected into the command on the same line.
REDIRECTED = re.compile(r"\brobotcode\s+(?:repl|robot-debug|run-debug)\b[^|`]*\s<<?\s")
# A sentence that routes the command through a session or warns against the bare form.
ROUTED_OR_WARNED = re.compile(r"\bsession\b|\bnever\b|\bdon't\b|\bdo not\b|\bnot\b", re.IGNORECASE)


def shipped_files() -> list[Path]:
    files = [*ROOT.glob("plugins/*/skills/**/*.md"), *ROOT.glob("plugins/*/agents/*.md"),
             *ROOT.glob("plugins/*/variants/**/*.md"), *ROOT.glob("plugins/*/variants/**/*.toml")]
    return sorted(p for p in files if p.is_file())


def _lines() -> list[tuple[Path, int, str]]:
    return [(p, n, line) for p in shipped_files()
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)]


def bare_commands() -> list[str]:
    offenders = []
    for path, n, line in _lines():
        if not INTERACTIVE.search(line):
            continue
        if PIPED_IN.search(line) or REDIRECTED.search(line) or ROUTED_OR_WARNED.search(line):
            continue
        offenders.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()}")
    return offenders


def test_shipped_files_found() -> None:
    names = {p.name for p in shipped_files()}
    assert {"rf-debug-expert.md", "rf-debug-expert.toml", "SKILL.md"} <= names


def test_no_bare_interactive_robotcode_command() -> None:
    """Scenario "Lint finds a bare debugger command"."""
    assert bare_commands() == []


@pytest.mark.parametrize(("line", "bare"), [
    ('robotcode robot-debug -bl "<longname>" --output NONE --log NONE --report NONE', True),
    ("uv run robotcode repl", True),
    ('robotcode session start debug -bl "<longname>"', False),
    ("robotcode session start repl", False),
    ("printf '.where\\n.abort\\n' | robotcode robot-debug -bl \"T\"", False),
    ("@'", False),
    ("'@ | robotcode robot-debug -bl \"T\"", False),
    ("robotcode repl < steps.txt", False),
    ("printf '.where\\n.abort\\n' | timeout 120 robotcode robot-debug -bl \"T\"", False),
    ("Never start a bare `robotcode robot-debug` and wait for it to exit.", False),
    ("| Stepping through a test | `robotcode robot-debug -bl`, through `robotcode session start debug` |", False),
])
def test_bare_command_rule(line: str, bare: bool) -> None:
    found = bool(INTERACTIVE.search(line)) and not (
        PIPED_IN.search(line) or REDIRECTED.search(line) or ROUTED_OR_WARNED.search(line))
    assert found is bare


def test_no_removed_session_command() -> None:
    """Scenario "Lint finds a removed session command": robotcode 2.9.0 has no `session restart`."""
    offenders = [f"{p.relative_to(ROOT)}:{n}" for p, n, line in _lines() if "session restart" in line]
    assert offenders == []


EXIT_124 = re.compile(r"exit code 124|`124`")


def test_no_copy_of_the_session_reference() -> None:
    """Scenario "No copy of the session reference": the details stay in the robotcode plugin."""
    offenders = [f"{p.relative_to(ROOT)}:{n}" for p, n, line in _lines()
                 if "--idle-timeout" in line or "session interrupt" in line or EXIT_124.search(line)]
    assert offenders == []


def test_session_texts_name_the_robotcode_skill() -> None:
    """Each file that starts a session names the robotcode plugin's `robotcode` skill for the details."""
    missing = []
    for path in shipped_files():
        text = path.read_text(encoding="utf-8")
        if "robotcode session start" in text and not re.search(r"robotcode plugin|`robotcode` skill", text):
            missing.append(str(path.relative_to(ROOT)))
    assert missing == []
