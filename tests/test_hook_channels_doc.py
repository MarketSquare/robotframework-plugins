"""hook-output-channels: the README states, per agent and version, which hook text reaches the model."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ("Claude Code", "Codex", "Copilot CLI", "VS Code Copilot", "Cursor", "OpenCode", "Antigravity CLI")


def _channel_table() -> list[str]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    section = text.split("### Automated Hooks", 1)[1].split("\n## ", 1)[0]
    head = "| Agent (version checked) | Environment notice at session start |"
    assert head in section, "the channel table is missing from Automated Hooks"
    table = section.split(head, 1)[1]
    return [ln for ln in table.splitlines()[2:] if ln.startswith("| ")]


def test_channel_table_names_every_agent() -> None:
    rows = _channel_table()
    for agent in AGENTS:
        assert any(row.startswith(f"| {agent}") for row in rows), agent


def test_channel_table_rows_name_a_version_or_say_unchecked() -> None:
    for row in _channel_table():
        agent_cell = row.split("|")[1]
        assert re.search(r"\(\d+\.\d+", agent_cell) or "not checked" in row, row
