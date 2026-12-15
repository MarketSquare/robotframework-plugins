"""robotcode readiness and install advice in the installer (installer-plugin-bootstrap,
"Doctor reports the CLI"). The advice cases are the hooks' own table:
plugins/rf-core/tests/fixtures/install_advice.json."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from robotframework_plugins import _robotcode_env
from robotframework_plugins.cli import main

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "plugins" / "rf-core" / "tests" / "fixtures" / "install_advice.json")
                   .read_text(encoding="utf-8"))["cases"]
posix_only = pytest.mark.skipif(sys.platform == "win32", reason="POSIX venv layout and stub interpreters")


@posix_only
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_install_advice_matches_the_hooks(tmp_path: Path, case: dict) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    for rel, text in case["files"].items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    advice = _robotcode_env.install_advice(project, env)
    assert advice.manager == case["manager"]
    for needle in case["contains"]:
        assert needle in advice.text, advice
    for needle in case.get("excludes", []):
        assert needle not in advice.text, advice


def _stub_venv(project: Path, dists: dict | None) -> dict[str, str]:
    """A project .venv whose python answers the metadata probe with ``dists``."""
    py = project / ".venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    answer = json.dumps(dists or {})
    py.write_text(f"#!/bin/sh\necho '{answer}'\n", encoding="utf-8")
    py.chmod(0o755)
    return {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}


ALL = {"robotcode": "2.9.0", "robotframework": "7.3", "robotcode-runner": "2.9.0",
       "robotcode-analyze": "2.9.0", "robotcode-repl": "2.9.0"}


@posix_only
@pytest.mark.parametrize(("dists", "state", "missing"), [
    ({"robotframework": "7.3"}, "missing", ()),
    ({**ALL, "robotcode-runner": None, "robotcode-analyze": None, "robotcode-repl": None}, "partial",
     ("runner", "analyze", "repl")),
    ({**ALL, "robotcode": "2.7.0"}, "old", ()),
    ({**ALL, "robotcode": "2.8.0"}, "old", ()),
    ({**ALL, "robotcode": "2.9.0.dev264"}, "ready", ()),
    (ALL, "ready", ()),
])
def test_readiness(tmp_path: Path, dists: dict, state: str, missing: tuple) -> None:
    env = _stub_venv(tmp_path, dists)
    r = _robotcode_env.readiness(tmp_path, env)
    assert (r.state, r.missing_extras) == (state, missing)


@posix_only
def test_doctor_reports_the_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                capsys: pytest.CaptureFixture[str]) -> None:
    """Scenario "Doctor reports the CLI": a uv project without robotcode."""
    (tmp_path / "uv.lock").write_text("", encoding="utf-8")
    env = _stub_venv(tmp_path, {"robotframework": "7.3"})
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    assert env  # the stub venv is in place
    from robotframework_plugins import cli
    monkeypatch.setattr(cli.console, "width", 400)  # one table row per line
    main(["doctor"])
    row = next(ln for ln in capsys.readouterr().out.splitlines() if "robotcode (project)" in ln)
    assert "warn" in row and "not installed" in row
    assert 'uv add --dev "robotcode[all]>=2.9"' in row


@posix_only
def test_install_reports_robotcode(tmp_path: Path, fake_home: Path, capsys: pytest.CaptureFixture[str],
                                   monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)  # uv run exports the test env's own
    project = tmp_path / "proj"
    project.mkdir()
    (project / "poetry.lock").write_text("", encoding="utf-8")
    _stub_venv(project, {"robotframework": "7.3"})
    assert main(["install", "--agent", "opencode", "--scope", "project", "--project", str(project), "--yes"]) == 0
    out = " ".join(capsys.readouterr().out.split())
    assert "robotcode: robotcode not installed in the project environment" in out
    assert 'poetry add --group dev "robotcode[all]>=2.9"' in out
