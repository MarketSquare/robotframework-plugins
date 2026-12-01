"""``_hook_output.mjs``: model-facing hook text in each agent's shape (hook-output-channels).

Input shapes and environment names were recorded on 2026-11-24 from Claude Code
2.1.331, Copilot CLI 1.0.91 and Antigravity CLI 1.5.0.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HELPER = ROOT / "plugins" / "rf-core" / "scripts" / "_hook_output.mjs"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node not on PATH")

CLAUDE_INPUT = {"cwd": "/p", "hook_event_name": "SessionStart", "session_id": "s", "source": "startup",
                "transcript_path": "/t"}
COPILOT_INPUT = {"cwd": "/p", "hook_event_name": "SessionStart", "initial_prompt": "hi", "session_id": "s",
                 "source": "new", "timestamp": "2026-11-24T11:31:56.158Z"}
AGY_INPUT = {"artifactDirectoryPath": "/a", "conversationId": "c", "cwd": "/p", "hookEventName": "SessionStart"}
CURSOR_INPUT = {"cursor_version": "2026.10.01", "hook_event_name": "sessionStart", "conversation_id": "c"}


def _emit(event: object, env: dict[str, str], hook_event: str = "SessionStart", text: str = "NOTICE") -> str:
    code = (
        f"import {{ emitContext }} from {json.dumps(HELPER.as_uri())};"
        "emitContext(JSON.parse(process.argv[1]), process.argv[2], process.argv[3], JSON.parse(process.argv[4]));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code,  # type: ignore[list-item]
                          json.dumps(event), hook_event, text, json.dumps(env)],
                         capture_output=True, text=True, timeout=30, check=True)
    return out.stdout


def _detect(event: object, env: dict[str, str]) -> str:
    code = (
        f"import {{ detectAgent }} from {json.dumps(HELPER.as_uri())};"
        "process.stdout.write(detectAgent(JSON.parse(process.argv[1]), JSON.parse(process.argv[2])));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code,  # type: ignore[list-item]
                          json.dumps(event), json.dumps(env)],
                         capture_output=True, text=True, timeout=30, check=True)
    return out.stdout


@pytest.mark.parametrize(("event", "env", "agent"), [
    (CLAUDE_INPUT, {"CLAUDE_PLUGIN_ROOT": "/r"}, "claude"),
    # Copilot CLI also sets CLAUDE_PLUGIN_ROOT (and inherits CLAUDECODE when started from Claude Code).
    (COPILOT_INPUT, {"CLAUDE_PLUGIN_ROOT": "/r", "CLAUDECODE": "1", "COPILOT_CLI": "1",
                     "COPILOT_PLUGIN_ROOT": "/r", "PLUGIN_ROOT": "/r"}, "copilot"),
    (AGY_INPUT, {"PLUGIN_ROOT": "/r"}, "antigravity"),
    (AGY_INPUT, {}, "antigravity"),
    (CURSOR_INPUT, {"CLAUDE_PLUGIN_ROOT": "/r"}, "cursor"),
    (CLAUDE_INPUT, {"RF_HOOK_AGENT": "opencode"}, "opencode"),
    (None, {}, "claude"),
    ("not an object", {}, "claude"),
])
def test_detect_agent(event: object, env: dict[str, str], agent: str) -> None:
    assert _detect(event, env) == agent


def test_antigravity_shape_has_no_other_field() -> None:
    """Antigravity drops an object with fields it does not expect (checked live)."""
    out = json.loads(_emit(AGY_INPUT, {"PLUGIN_ROOT": "/r"}))
    assert out == {"injectSteps": [{"systemMessage": {"systemMessage": "NOTICE"}}]}


def test_cursor_shape() -> None:
    assert json.loads(_emit(CURSOR_INPUT, {})) == {"additional_context": "NOTICE"}


@pytest.mark.parametrize("env", [{"CLAUDE_PLUGIN_ROOT": "/r"}, {"RF_HOOK_AGENT": "codex"},
                                 {"RF_HOOK_AGENT": "opencode"}])
def test_hook_specific_output_shape(env: dict[str, str]) -> None:
    out = json.loads(_emit(CLAUDE_INPUT, env, hook_event="UserPromptSubmit"))
    assert out == {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "NOTICE"}}


def test_unknown_caller_gets_claude_shape() -> None:
    out = json.loads(_emit({"something": "else"}, {}))
    assert set(out) == {"hookSpecificOutput"}


def test_empty_text_writes_nothing() -> None:
    assert _emit(CLAUDE_INPUT, {}, text="") == ""


def test_copilot_has_no_session_start_channel() -> None:
    code = (
        f"import {{ hasContextChannel }} from {json.dumps(HELPER.as_uri())};"
        "process.stdout.write(JSON.stringify([hasContextChannel('copilot','SessionStart'),"
        "hasContextChannel('copilot','PostToolUse'), hasContextChannel('claude','SessionStart')]));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code],  # type: ignore[list-item]
                         capture_output=True, text=True, timeout=30, check=True)
    assert json.loads(out.stdout) == [False, True, True]
