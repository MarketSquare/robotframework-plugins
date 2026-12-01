"""Is ``robotcode[all]`` ready in a project's environment, and which command installs it.

A Python port of the hook helpers ``_install_advice.mjs`` and ``robotcodeReadiness``
in ``_python_env.mjs`` (plugins/rf-core/scripts); both follow the table in
plugins/rf-core/tests/fixtures/install_advice.json, which the tests of each side read.
Used by ``install`` and ``doctor``. The installer never installs robotcode itself: it
runs from its own environment (often ``uvx``), which can't see the project's libraries.
Standard library only; the project's interpreter is run, never imported.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REQUIREMENT = "robotcode[all]>=2.8"
MIN_VERSION = (2, 8)
EXTRAS = {"runner": "robotcode-runner", "analyze": "robotcode-analyze", "repl": "robotcode-repl"}
_MARKERS = ("pyproject.toml", "uv.lock", "poetry.lock", "pdm.lock", ".venv", "requirements.txt")
_PROBE = (
    "import json\n"
    "from importlib import metadata as m\n"
    "def v(n):\n"
    "    try: return m.version(n)\n"
    "    except Exception: return None\n"
    f"print(json.dumps({{n: v(n) for n in {['robotcode', 'robotframework', 'robotframework-robocop', *EXTRAS.values()]!r}}}))\n"
)


@dataclass(frozen=True)
class Advice:
    manager: str  # uv | poetry | pdm | hatch | pip | unknown
    command: str
    note: str = ""

    @property
    def text(self) -> str:
        return f"{self.command} ({self.note})" if self.note else self.command


@dataclass(frozen=True)
class Readiness:
    state: str  # ready | partial | old | missing | unknown (no interpreter)
    interpreter: str | None
    version: str | None = None
    robotframework: str | None = None
    missing_extras: tuple[str, ...] = field(default_factory=tuple)


def project_dir(start: Path) -> Path:
    """The nearest folder at or above ``start`` that looks like a Python project root."""
    d = start.resolve()
    for _ in range(20):
        if any((d / m).exists() for m in _MARKERS):
            return d
        if d.parent == d:
            break
        d = d.parent
    return start.resolve()


def install_advice(cwd: Path, env: dict[str, str] | None = None) -> Advice:
    env = dict(os.environ) if env is None else env
    root = project_dir(cwd)
    try:
        pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    except OSError:
        pyproject = ""

    def section(name: str) -> bool:
        return re.search(rf"^\[tool\.{name}(\]|\.)", pyproject, re.MULTILINE) is not None

    req = f'"{REQUIREMENT}"'
    if (root / "uv.lock").exists() or section("uv"):
        return Advice("uv", f"uv add --dev {req}")
    if (root / "poetry.lock").exists() or section("poetry"):
        return Advice("poetry", f"poetry add --group dev {req}")
    if (root / "pdm.lock").exists() or section("pdm"):
        return Advice("pdm", f"pdm add -dG dev {req}")
    if section("hatch"):
        return Advice("hatch", f"add {req} to the dependencies of the Hatch environment that runs the tests",
                      "then recreate it (hatch env prune)")
    active = env.get("VIRTUAL_ENV", "").strip()
    venv = Path(active) if active else (root / ".venv" if (root / ".venv").exists() else None)
    if venv is not None:
        shown = ".venv" if venv == root / ".venv" else str(venv)
        py = f"{shown}\\Scripts\\python.exe" if sys.platform == "win32" else f"{shown}/bin/python"
        req_file = next((n for n in ("requirements-dev.txt", "dev-requirements.txt", "requirements.txt")
                         if (root / n).exists()), None)
        try:
            uv_venv = re.search(r"^uv\s*=", (venv / "pyvenv.cfg").read_text(encoding="utf-8"), re.MULTILINE)
        except OSError:
            uv_venv = None
        command = f"uv pip install --python {shown} {req}" if uv_venv else f"{py} -m pip install {req}"
        return Advice("pip", command, f"and add {REQUIREMENT} to {req_file}" if req_file else "")
    return Advice("unknown", f"uv add --dev {req}", "or the project's own tool (rf-setup skill)")


def project_interpreter(cwd: Path, env: dict[str, str] | None = None) -> str | None:
    """The project's Python: the active venv, the project's .venv, else python3 on PATH."""
    env = dict(os.environ) if env is None else env
    rel = Path("Scripts", "python.exe") if sys.platform == "win32" else Path("bin", "python")
    candidates = []
    if env.get("VIRTUAL_ENV", "").strip():
        candidates.append(Path(env["VIRTUAL_ENV"].strip()) / rel)
    candidates.append(project_dir(cwd) / ".venv" / rel)
    for c in candidates:
        if c.is_file():
            return str(c)
    import shutil
    return shutil.which("python3", path=env.get("PATH")) or shutil.which("python", path=env.get("PATH"))


def _at_least(version: str) -> bool:
    nums = [int(x) for x in re.findall(r"\d+", version)[:2]] + [0, 0]
    return (nums[0], nums[1]) >= MIN_VERSION


def readiness(cwd: Path, env: dict[str, str] | None = None, timeout: float = 15) -> Readiness:
    py = project_interpreter(cwd, env)
    if py is None:
        return Readiness("unknown", None)
    try:
        r = subprocess.run([py, "-c", _PROBE], capture_output=True, text=True, timeout=timeout, env=env)
        dists = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        dists = None
    if not isinstance(dists, dict):
        return Readiness("unknown", py)
    version = dists.get("robotcode")
    if not version:
        return Readiness("missing", py, robotframework=dists.get("robotframework"))
    if not _at_least(version):
        return Readiness("old", py, version, dists.get("robotframework"))
    missing = tuple(extra for extra, dist in EXTRAS.items() if not dists.get(dist))
    return Readiness("partial" if missing else "ready", py, version, dists.get("robotframework"), missing)


def summary(cwd: Path, env: dict[str, str] | None = None) -> tuple[Readiness, str]:
    """Readiness and one line for people: what's wrong and the command, or that it's ready."""
    r = readiness(cwd, env)
    advice = install_advice(cwd, env)
    if r.state == "ready":
        return r, f"robotcode {r.version} with runner, analyze and repl ({r.interpreter})"
    if r.state == "unknown":
        return r, f"no project Python found; install {REQUIREMENT} into the project environment: {advice.text}"
    problem = {
        "missing": "not installed in the project environment",
        "old": f"{r.version} is older than 2.8",
        "partial": f"{r.version} without the extras {', '.join(r.missing_extras)}",
    }[r.state]
    return r, f"robotcode {problem}; install {REQUIREMENT}: {advice.text}"
