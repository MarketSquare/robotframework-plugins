"""robotcode readiness and install advice (robotcode-prerequisite).

Stub ``python`` and ``robotcode`` executables in a fake project ``.venv`` stand in
for real installs: the stub python answers the metadata probe with canned
versions, the stub robotcode answers ``--version``. Real-install behaviour was
checked on 2026-11-24 against venvs with no robotcode, base ``robotcode`` 2.8.0
and ``robotcode[all]`` 2.8.0, and on 2026-12-15 with ``robotcode[all]`` 2.9.0
(robotcode-sessions: 2.9 is the floor, a base install prints
``[ ERROR ] No such command 'analyze'.``).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "plugins" / "rf-core" / "scripts"
NODE = shutil.which("node")
pytestmark = [
    pytest.mark.skipif(NODE is None, reason="node not on PATH"),
    pytest.mark.skipif(sys.platform == "win32", reason="POSIX stub executables"),
]

ALL = {"robotcode": "2.9.0", "robotframework-robocop": "6.9.0", "robotcode-runner": "2.9.0",
       "robotcode-analyze": "2.9.0", "robotcode-repl": "2.9.0"}
BASE = {"robotcode": "2.9.0", "robotframework-robocop": None, "robotcode-runner": None,
        "robotcode-analyze": None, "robotcode-repl": None}
OLD = {**ALL, "robotcode": "2.7.0", "robotcode-runner": "2.7.0", "robotcode-analyze": "2.7.0",
       "robotcode-repl": "2.7.0"}
# robotcode 2.8 with every extra: below the 2.9 floor (no `robotcode session`).
OLD_28 = {**ALL, "robotcode": "2.8.0", "robotcode-runner": "2.8.0", "robotcode-analyze": "2.8.0",
          "robotcode-repl": "2.8.0"}
# A 2.9.0 dev build already has `robotcode session`: it meets the floor.
DEV_29 = {**ALL, "robotcode": "2.9.0.dev264", "robotcode-runner": "2.9.0.dev264",
          "robotcode-analyze": "2.9.0.dev264", "robotcode-repl": "2.9.0.dev264"}


def make_project(tmp_path: Path, dists: dict | None) -> tuple[Path, dict]:
    """A project whose .venv has Robot Framework and, when ``dists`` is given, robotcode."""
    project = tmp_path / "proj"
    bin_dir = project / ".venv" / "bin"
    bin_dir.mkdir(parents=True)
    probe_answer = json.dumps(dists or {k: None for k in ALL})
    py = bin_dir / "python"
    py.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "-c" ]; then\n'
        '  case "$2" in\n'
        '    "import robot") exit 0;;\n'
        "    *robot.version*) echo 7.3; exit 0;;\n"
        f"    *importlib*) echo '{probe_answer}'; exit 0;;\n"
        "  esac\n"
        "fi\nexit 1\n",
        encoding="utf-8",
    )
    py.chmod(0o755)
    if dists and dists.get("robotcode"):
        rc = bin_dir / "robotcode"
        rc.write_text(f"#!/bin/sh\necho 'robotcode, version {dists['robotcode']}'\n", encoding="utf-8")
        rc.chmod(0o755)
    # PATH: a failing robotcode first, so a global install can't answer.
    fake_bin = tmp_path / "pathbin"
    fake_bin.mkdir()
    for name in ("robotcode", "python3", "python"):
        f = fake_bin / name
        f.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        f.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "RF_HOOK_AGENT")}
    env["PATH"] = f"{fake_bin}{os.pathsep}{Path(NODE).resolve().parent}{os.pathsep}/usr/bin{os.pathsep}/bin"  # type: ignore[arg-type]
    return project, env


def readiness(project: Path, env: dict) -> dict:
    code = (
        f"import {{ robotcodeReadiness }} from {json.dumps((SCRIPTS / '_python_env.mjs').as_uri())};"
        "const p = process.argv[1];"
        "process.stdout.write(JSON.stringify(robotcodeReadiness(p, p + '/.venv/bin/python')));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code, str(project)],  # type: ignore[list-item]
                         capture_output=True, text=True, timeout=60, check=True, env=env)
    return json.loads(out.stdout)


@pytest.mark.parametrize(("dists", "state", "missing", "robocop"), [
    (None, "missing", [], False),
    (BASE, "partial", ["runner", "analyze", "repl"], False),
    (ALL, "ready", [], True),
    (OLD, "old", [], True),
    (OLD_28, "old", [], True),
    (DEV_29, "ready", [], True),
])
def test_readiness_states(tmp_path: Path, dists: dict | None, state: str, missing: list[str],
                          robocop: bool) -> None:
    project, env = make_project(tmp_path, dists)
    r = readiness(project, env)
    assert r["state"] == state
    assert r["missingExtras"] == missing
    assert r["robocop"] is robocop


def test_readiness_without_metadata_falls_back_to_version(tmp_path: Path) -> None:
    """An interpreter that can't answer the metadata probe: judge by `--version` only."""
    project, env = make_project(tmp_path, ALL)
    py = project / ".venv" / "bin" / "python"
    py.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    r = readiness(project, env)
    assert (r["state"], r["version"], r["robocop"]) == ("ready", "2.9.0", None)


# --- the SessionStart report (robotcode-prerequisite: "Session start reports robotcode availability")

CHECK_ENV = SCRIPTS / "check_rf_environment.mjs"


def run_report(project: Path, env: dict) -> tuple[str, str, int]:
    proc = subprocess.run([NODE, str(CHECK_ENV)], input=json.dumps({"cwd": str(project)}),  # type: ignore[list-item]
                          capture_output=True, text=True, timeout=60, env=env)
    return proc.stdout, proc.stderr, proc.returncode


def notice(stdout: str) -> str:
    return json.loads(stdout)["hookSpecificOutput"]["additionalContext"] if stdout.strip() else ""


def test_report_robotcode_missing(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, None)
    out, err, rc = run_report(project, env)
    text = notice(out)
    assert rc == 0
    assert "robotcode is not installed" in text
    assert "error check on edit" in text and "Ask the user" in text
    assert '.venv/bin/python -m pip install "robotcode[all]>=2.9"' in text
    assert "robotcode: not installed" in err


def test_report_robotcode_without_extras(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, BASE)
    out, err, rc = run_report(project, env)
    text = notice(out)
    assert rc == 0
    assert "without the extras runner" in text and "analyze" in text and "repl" in text
    assert "robotcode[all]>=2.9" in text
    assert "errors are checked on every" not in err


def test_report_robotcode_too_old(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, OLD)
    out, _err, rc = run_report(project, env)
    text = notice(out)
    assert rc == 0
    assert "robotcode 2.7.0 is older than 2.9" in text and "robotcode[all]>=2.9" in text


def test_report_robotcode_28_with_extras(tmp_path: Path) -> None:
    """robotcode-prerequisite "robotcode too old": 2.8 with extras is below the floor; sessions need 2.9."""
    project, env = make_project(tmp_path, OLD_28)
    out, _err, rc = run_report(project, env)
    text = notice(out)
    assert rc == 0
    assert "robotcode 2.8.0 is older than 2.9" in text and "`robotcode session` needs 2.9" in text
    assert "robotcode[all]>=2.9" in text


def test_report_robotcode_ready(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, ALL)
    out, err, rc = run_report(project, env)
    assert rc == 0
    assert out.strip() == ""
    assert "robotcode 2.9.0: ready" in err and "errors are checked on every" in err


def test_report_follows_the_package_manager(tmp_path: Path) -> None:
    """robotcode-prerequisite "Poetry project": the notice gives the Poetry command, no uv add."""
    project, env = make_project(tmp_path, None)
    (project / "poetry.lock").write_text("", encoding="utf-8")
    text = notice(run_report(project, env)[0])
    assert 'poetry add --group dev "robotcode[all]>=2.9"' in text and "uv add" not in text


def test_report_notice_stays_within_budget(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, BASE)
    assert 0 < len(notice(run_report(project, env)[0])) <= 600


# --- validate_robot.mjs (rf-validation-hooks: "A disabled error check is announced once")

VALIDATE = SCRIPTS / "validate_robot.mjs"
BROKEN = "*** Test Cases ***\nT\n    FOR    ${i}    IN RANGE    3\n        Log    ${i}\n"


def run_validate(project: Path, env: dict, session: str) -> tuple[str, int]:
    suite = project / "bad.robot"
    suite.write_text(BROKEN, encoding="utf-8")
    event = {"hook_event_name": "PostToolUse", "cwd": str(project), "session_id": session,
             "tool_name": "Write", "tool_input": {"file_path": str(suite)}}
    proc = subprocess.run([NODE, str(VALIDATE)], input=json.dumps(event),  # type: ignore[list-item]
                          capture_output=True, text=True, timeout=120, env=env)
    return proc.stdout, proc.returncode


def _base_robotcode(project: Path, version: str = "2.9.0") -> None:
    """Base robotcode: answers --version, but has no `analyze` command (exit 2).

    2.9 writes the error as `[ ERROR ] No such command 'analyze'.`, 2.8 as `Error: …`.
    """
    error = "Error: No such command 'analyze'." if version.startswith("2.8") else \
        "[ ERROR ] No such command 'analyze'."
    rc = project / ".venv" / "bin" / "robotcode"
    rc.write_text(f"#!/bin/sh\n[ \"$1\" = \"--version\" ] && {{ echo 'robotcode, version {version}'; exit 0; }}\n"
                  f"echo \"{error}\" >&2; exit 2\n", encoding="utf-8")


def test_validate_announces_base_robotcode_once(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, BASE)
    _base_robotcode(project)
    session = f"rc-{uuid.uuid4().hex}"
    out, rc = run_validate(project, env, session)
    assert rc == 0
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert text.startswith("The edit was applied.") and "not checked for errors" in text
    assert "without the extras" in text and "robotcode[all]>=2.9" in text
    out2, rc2 = run_validate(project, env, session)
    assert rc2 == 0 and out2.strip() == ""


def test_validate_announces_missing_robotcode(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, None)
    out, rc = run_validate(project, env, f"rc-{uuid.uuid4().hex}")
    assert rc == 0
    assert "robotcode is not installed" in json.loads(out)["hookSpecificOutput"]["additionalContext"]


def test_validate_copilot_gets_the_notice_as_reason(tmp_path: Path) -> None:
    """Scenario "Copilot CLI first edit without robotcode": decision/reason, once."""
    project, env = make_project(tmp_path, None)
    env = {**env, "COPILOT_CLI": "1", "COPILOT_PLUGIN_ROOT": str(tmp_path)}
    session = f"rc-{uuid.uuid4().hex}"
    out, rc = run_validate(project, env, session)
    payload = json.loads(out)
    assert rc == 0
    assert payload["decision"] == "block"
    assert payload["reason"].startswith("The edit was applied.")
    assert "robotcode[all]>=2.9" in payload["reason"]
    assert run_validate(project, env, session)[0].strip() == ""


def test_validate_antigravity_gets_inject_steps(tmp_path: Path) -> None:
    project, env = make_project(tmp_path, None)
    env = {**env, "RF_HOOK_AGENT": "antigravity"}
    payload = json.loads(run_validate(project, env, f"rc-{uuid.uuid4().hex}")[0])
    assert list(payload) == ["injectSteps"]


# --- versionAtLeast (robotcode-prerequisite: versions compare by their release segments)

@pytest.mark.parametrize(("version", "expected"), [
    ("2.8.0", False), ("2.8.9", False),
    ("2.9.0", True), ("2.9.0.dev264", True), ("2.9.0-dev.264", True),
    ("2.10.0", True), ("2.10.0-dev.1", True), ("2.10-dev.1", True), ("3.0.0", True),
])
def test_version_at_least_29(version: str, expected: bool) -> None:
    code = (
        f"import {{ versionAtLeast }} from {json.dumps((SCRIPTS / '_python_env.mjs').as_uri())};"
        "process.stdout.write(String(versionAtLeast(process.argv[1], '2.9')));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", code, version],  # type: ignore[list-item]
                         capture_output=True, text=True, timeout=60, check=True)
    assert out.stdout == str(expected).lower()
