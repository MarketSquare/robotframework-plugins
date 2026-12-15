# Spec Delta

## ADDED Requirements

### Requirement: Hints recognise robotcode 2.9 error output

The Bash `PostToolUse` error-hint hook SHALL recognise `No such command '…'` in both forms robotcode prints, `Error: No such command '…'` (2.8) and `[ ERROR ] No such command '…'` (2.9 and later). For `session` it SHALL say that `robotcode session` needs `robotcode[all]>=2.9` (robotcode older than 2.9, or 2.9 without the `repl` extra) and give that install command. It SHALL hint only when the command ran `robotcode` or the output contains `Usage: robotcode`.

#### Scenario: Missing extra on robotcode 2.9
- **WHEN** a Bash command's output contains `[ ERROR ] No such command 'doc'.`
- **THEN** the hook injects the missing-extra hint with the project's install command for `robotcode[all]`

#### Scenario: Missing session command
- **WHEN** a Bash command's output contains `No such command 'session'` in either form
- **THEN** the hook injects a hint that `robotcode session` needs `robotcode[all]>=2.9`, to ask the user, and the project's install command for it

#### Scenario: robotcode 2.8 form still recognised
- **WHEN** a Bash command's output contains `Error: No such command 'analyze'.`
- **THEN** the hook injects the missing-extra hint as before

#### Scenario: Other tools stay quiet
- **WHEN** a Bash command that doesn't run robotcode prints `Error: No such command 'session'.` without `Usage: robotcode`
- **THEN** no robotcode hint is injected
