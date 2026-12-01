"""``_install_advice.mjs``: the robotcode install command follows the project's package
manager (robotcode-prerequisite). Cases live in fixtures/install_advice.json, which
the installer's doctor tests share."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HELPER = ROOT / "plugins" / "rf-core" / "scripts" / "_install_advice.mjs"
CASES = json.loads((Path(__file__).parent / "fixtures" / "install_advice.json").read_text(encoding="utf-8"))["cases"]
NODE = shutil.which("node")
pytestmark = [
    pytest.mark.skipif(NODE is None, reason="node not on PATH"),
    pytest.mark.skipif(sys.platform == "win32", reason="fixture paths use the POSIX venv layout"),
]


def _advice(project: Path) -> dict:
    code = (
        f"import {{ robotcodeInstallAdvice, installAdviceText }} from {json.dumps(HELPER.as_uri())};"
        "const p = process.argv[1];"
        "process.stdout.write(JSON.stringify({...robotcodeInstallAdvice(p), text: installAdviceText(p)}));"
    )
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    out = subprocess.run([NODE, "--input-type=module", "-e", code, str(project)],  # type: ignore[list-item]
                         capture_output=True, text=True, timeout=30, check=True, env=env)
    return json.loads(out.stdout)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_install_advice(tmp_path: Path, case: dict) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    for rel, text in case["files"].items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8")
    advice = _advice(project)
    assert advice["manager"] == case["manager"]
    venv = str(project / ".venv")
    for needle in case["contains"]:
        assert needle.replace("{venv}", venv) in advice["text"], advice
    for needle in case.get("excludes", []):
        assert needle not in advice["text"], advice
    for isolated in ("uvx", "pipx", "uv tool"):
        assert isolated not in advice["text"]


def test_advice_found_from_a_subdirectory(tmp_path: Path) -> None:
    """The session cwd may be a subfolder (tests/); the project markers are above it."""
    (tmp_path / "poetry.lock").write_text("", encoding="utf-8")
    sub = tmp_path / "tests" / "ui"
    sub.mkdir(parents=True)
    assert _advice(sub)["manager"] == "poetry"
