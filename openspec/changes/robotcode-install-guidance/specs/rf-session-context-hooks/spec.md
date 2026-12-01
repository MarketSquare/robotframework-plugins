# Spec Delta

## MODIFIED Requirements

### Requirement: Environment report follows rf-setup

The `SessionStart` environment report SHALL NOT recommend `rfbrowser init`, and SHALL recommend `pip install` only into a project's own venv. For missing packages it SHALL refer to `rf-setup` and show the project's install command. It SHALL state whether robotcode and Robocop are ready and which advice on edit depends on them, using the validation hooks' interpreter resolution.

#### Scenario: Missing robocop is reported with its effect
- **WHEN** the session starts in a uv project whose environment has Robot Framework but neither robotcode nor Robocop
- **THEN** the report lists robotcode as not installed, states that the error check, deprecation and formatting advice on edit are disabled, shows `uv add --dev "robotcode[all]>=2.8"`, and points to `rf-setup`
- **AND** the model-facing notice carries the same command

#### Scenario: Robocop comes with robotcode
- **WHEN** Robocop is missing
- **THEN** the fix shown is the `robotcode[all]` command, not a separate Robocop install

#### Scenario: Two parts
- **WHEN** something is missing
- **THEN** the full report goes to stderr, and a model-facing notice of at most 600 characters goes out through the calling agent's output channel

#### Scenario: Nothing missing
- **WHEN** the project environment has Robot Framework and `robotcode[all]` 2.8 or later
- **THEN** the model-facing output is at most one line, and the full report still goes to stderr

## ADDED Requirements

### Requirement: robotcode failures in command output get a one-time hint

The Bash `PostToolUse` error-hint hook SHALL recognise a missing robotcode and a robotcode without the needed extra in command output, and inject one hint per kind per session (at most 400 characters) through the calling agent's output channel. It SHALL never block.

#### Scenario: robotcode not installed
- **WHEN** a Bash command's output contains `robotcode: command not found` or `No module named robotcode`
- **THEN** the hook injects a hint that robotcode is not installed in the project environment, to ask the user, and the project's install command for `robotcode[all]` (rf-setup)

#### Scenario: Missing extra
- **WHEN** a Bash command's output contains `Error: No such command 'doc'.`
- **THEN** the hook injects a hint that names the missing extra, the project's install command for `robotcode[all]`, and says not to retry other spellings

#### Scenario: Once per session
- **WHEN** the same output appears again in the session
- **THEN** no second hint is injected
