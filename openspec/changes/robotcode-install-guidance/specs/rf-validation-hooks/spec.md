# Spec Delta

## MODIFIED Requirements

### Requirement: Graceful degradation when tooling is absent

Every validation tier SHALL degrade to a silent no-op, never breaking the session, when its tool or a Python interpreter is unavailable, its output cannot be parsed, or it times out. The one exception is the once-per-session notice of "A disabled error check is announced once". A tool crash or unparsable output SHALL NOT count as a finding, and no tier SHALL block.

#### Scenario: Robocop tiers run without robotcode
- **WHEN** a `.robot` file is written, robotcode is absent and Robocop is available
- **THEN** the Robocop advisory tiers still run, and no tier blocks

#### Scenario: Robocop not installed
- **WHEN** a `.robot` file is written and Robocop is not installed in the resolved Python environment
- **THEN** the deprecation and formatting tiers are skipped, the robotcode tier still runs, and no failure is caused by the missing Robocop

#### Scenario: robotcode not installed
- **WHEN** a `.robot` file with an unterminated `FOR` loop is written and robotcode is not installed in the resolved Python environment
- **THEN** the hook exits `0`, the agent's workflow is uninterrupted, and the only model-facing output is the once-per-session notice

#### Scenario: No Python interpreter available
- **WHEN** no usable Python interpreter can be resolved
- **THEN** the hook exits `0` silently

#### Scenario: Unparsable Robocop output
- **WHEN** Robocop exits non-zero but prints nothing the hook can parse as a finding
- **THEN** that tier adds no model-facing output

#### Scenario: Unparsable robotcode output
- **WHEN** `robotcode analyze code` exits non-zero but prints nothing the hook can parse as a diagnostic
- **THEN** the hook exits `0` with no model-facing output

## ADDED Requirements

### Requirement: A disabled error check is announced once

When the robotcode tier cannot run because robotcode is missing, older than 2.8 or lacks the `analyze` extra, the hook SHALL tell the model once per session that the edit was applied but not checked for errors, with the project's install command. It SHALL exit 0 and SHALL NOT present the notice as an error in the file.

#### Scenario: Base robotcode without extras
- **WHEN** a `.robot` file with an unterminated `FOR` loop is written in a project where only the base `robotcode` 2.8 package is installed
- **THEN** the hook exits 0 and the model receives one notice that the error check is off because `robotcode[all]` is missing, with the install command; the next edit in the session produces no notice

#### Scenario: Timeouts stay silent
- **WHEN** robotcode is ready but `robotcode analyze code` times out
- **THEN** the hook exits 0 with no model-facing output
