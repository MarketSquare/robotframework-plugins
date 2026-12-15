# Spec Delta

## ADDED Requirements

### Requirement: Capability map names robotcode sessions

The `AGENTS.md` capability map SHALL have a row for `robotcode session`, next to `repl` and `robot-debug`: it drives a REPL or a debug run step by step from an agent whose shell can't write to a running command, and it needs robotcode 2.9. The row SHALL link the robotcode guide page on sessions, `https://robotcode.io/guides/cli/sessions/`.

#### Scenario: Agent needs to run steps one by one
- **WHEN** an agent working in this repository needs to try keywords or debug a test step by step and its shell can't write to a running command
- **THEN** the `AGENTS.md` capability map points it to `robotcode session start repl` / `robotcode session start debug`, not to a background process fed through a file or FIFO

#### Scenario: Row checked by the repository test
- **WHEN** the repository test that checks `AGENTS.md` runs
- **THEN** it fails if the capability map has no row naming `robotcode session`
