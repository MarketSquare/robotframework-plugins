"""The RobotCode project's ``robotcode`` skill, for file-mode installs (design D7).

Used only with ``install --robotcode-source``; a file-mode install without it makes
no network call (adoption-reporting, "No telemetry"). The source is

* a local folder: a clone or a mirror checkout of robotframework-agent-plugins, its
  ``plugins/robotcode`` folder, or the skill folder itself (no network);
* ``github``: the archive of the upstream tag ``ROBOTCODE_PLUGIN_TAG``;
* any other value: a git URL of an internal mirror, cloned at that tag.

Only ``plugins/robotcode/skills/robotcode/`` and the plugin's ``LICENSE`` are
taken. The result is a plugin-shaped tree (``<root>/skills/robotcode/``, LICENSE
inside the skill folder) that every adapter installs like a bundled plugin.
Nothing from the source is imported or run.
"""

from __future__ import annotations

import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath

from .adapters._base import ROBOTCODE_PLUGIN_TAG, ROBOTCODE_REPO

#: Name the skill tree is installed under (manifest ``plugin`` of its files).
PLUGIN_NAME = "robotcode"
SKILL_NAME = "robotcode"
MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
_SKILL_PARTS = ("plugins", "robotcode", "skills", "robotcode")


class SkillSourceError(RuntimeError):
    """The robotcode skill could not be taken from the given source."""


def archive_url(tag: str = ROBOTCODE_PLUGIN_TAG) -> str:
    return f"https://codeload.github.com/{ROBOTCODE_REPO}/tar.gz/refs/tags/{tag}"


def manual_commands(tag: str = ROBOTCODE_PLUGIN_TAG) -> list[str]:
    """What a user runs to add the skill by hand (printed when no source is given)."""
    return [
        f"git clone --depth 1 --branch {tag} https://github.com/{ROBOTCODE_REPO}",
        "robotframework-plugins install ... --robotcode-source ./robotframework-agent-plugins",
    ]


def _find_skill(root: Path) -> tuple[Path, Path | None]:
    """(skill folder, LICENSE or None) inside a local source folder."""
    for skill in (root.joinpath(*_SKILL_PARTS), root / "skills" / SKILL_NAME, root):
        if (skill / "SKILL.md").is_file():
            break
    else:
        raise SkillSourceError(f"{root}: no robotcode skill (looked for plugins/robotcode/skills/robotcode/SKILL.md)")
    for lic in (root / "plugins" / "robotcode" / "LICENSE", root / "LICENSE", skill / "LICENSE"):
        if lic.is_file():
            return skill, lic
    return skill, None


def _build_tree(skill: Path, license_file: Path | None, dest: Path) -> Path:
    target = dest / "skills" / SKILL_NAME
    shutil.copytree(skill, target, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    if license_file is not None and not (target / "LICENSE").is_file():
        shutil.copy2(license_file, target / "LICENSE")
    return dest


def _extract_archive(archive: Path, dest: Path) -> Path:
    """Unpack only plugins/robotcode/ (regular files and folders, no links, no ..)."""
    with tarfile.open(archive, "r:gz") as tf:
        for m in tf.getmembers():
            parts = PurePosixPath(m.name).parts
            if len(parts) < 3 or parts[1:3] != ("plugins", "robotcode"):
                continue
            if m.name.startswith("/") or ".." in parts or not (m.isfile() or m.isdir()):
                raise SkillSourceError(f"unsafe archive entry: {m.name}")
            out = dest.joinpath(*parts[1:])
            if m.isdir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(m)
            if src is None:
                continue
            with src, open(out, "wb") as fh:
                shutil.copyfileobj(src, fh)
    return dest


def _download(url: str, dest: Path, timeout: float) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "robotframework-plugins-installer"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as fh:
        total = 0
        while chunk := resp.read(65536):
            total += len(chunk)
            if total > MAX_ARCHIVE_BYTES:
                raise SkillSourceError(f"{url}: archive larger than {MAX_ARCHIVE_BYTES} bytes")
            fh.write(chunk)


def fetch(source: str, dest: Path, *, tag: str = ROBOTCODE_PLUGIN_TAG, timeout: float = 30) -> Path:
    """Build the plugin-shaped robotcode skill tree in ``dest`` and return it."""
    local = Path(source).expanduser()
    if local.is_dir():
        return _build_tree(*_find_skill(local), dest)
    with tempfile.TemporaryDirectory(prefix="rf-robotcode-") as tmp:
        work = Path(tmp)
        if source == "github":
            archive = work / "src.tar.gz"
            try:
                _download(archive_url(tag), archive, timeout)
            except OSError as exc:
                raise SkillSourceError(f"download of {archive_url(tag)} failed: {exc}") from exc
            checkout = _extract_archive(archive, work / "repo")
        else:
            if shutil.which("git") is None:
                raise SkillSourceError("git is needed to clone a mirror URL")
            checkout = work / "repo"
            r = subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--branch", tag, source, str(checkout)],
                               capture_output=True, text=True, timeout=timeout * 4)
            if r.returncode != 0:
                raise SkillSourceError(f"git clone {source} at {tag} failed: {r.stderr.strip()[:300]}")
        return _build_tree(*_find_skill(checkout), dest)
