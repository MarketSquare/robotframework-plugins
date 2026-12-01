# Spec Delta

## Purpose

Defines how the plugins' hooks deliver text to the model on each supported agent: how the calling agent is recognised, which output shape each agent reads, and the fallback where an agent reads none.

## ADDED Requirements

### Requirement: Model-facing hook text uses the calling agent's output shape

Every hook that gives the model context SHALL write it to stdout as one JSON object in the shape the calling agent reads: `hookSpecificOutput.additionalContext` for Claude Code, Codex and OpenCode, `injectSteps` with a `systemMessage` for Antigravity CLI, and `additional_context` for Cursor. The hook SHALL recognise the agent from its input and environment, fall back to the Claude Code shape, and never combine shapes in one object.

#### Scenario: Claude Code sees the environment report
- **WHEN** a Claude Code session starts with rf-core in a project that has Robot Framework but no robotcode
- **THEN** the model's context holds the robotcode notice, verified with a headless `claude -p` session that quotes it

#### Scenario: Antigravity sees the environment report
- **WHEN** an Antigravity CLI session starts with rf-core installed in the same project
- **THEN** the hook writes `{"injectSteps": [{"systemMessage": {"systemMessage": "<notice>"}}]}` with no other top-level field, and the model's context holds the robotcode notice

#### Scenario: OpenCode sees the environment report
- **WHEN** an OpenCode session in that project runs its first tool
- **THEN** that tool's output carries the robotcode notice

#### Scenario: Cursor shape
- **WHEN** the hook input carries `cursor_version`
- **THEN** the hook writes `{"additional_context": "<text>"}`

#### Scenario: No combined object
- **WHEN** any hook writes model-facing text
- **THEN** the object has exactly one of `hookSpecificOutput`, `injectSteps` or `additional_context`, because Antigravity and Codex drop an object with fields they do not expect

#### Scenario: Unknown caller
- **WHEN** the hook input matches no known agent
- **THEN** the hook writes the Claude Code shape and exits 0

### Requirement: Model-facing text never relies on stderr

Text meant only for the person (the full environment report) MAY go to stderr. Model-facing text SHALL go to stdout, because no agent shows a hook's stderr to the model when the hook exits 0.

#### Scenario: Report split
- **WHEN** the environment check runs in a project where robotcode is missing
- **THEN** the full report is on stderr and the short notice is JSON on stdout

### Requirement: Agents without a session-start channel get the notice at the first edit

For an agent that passes no `SessionStart` output to the model (Copilot CLI 1.0.91 in our checks), the robotcode notice SHALL reach the model once per session through the validation hook's `decision`/`reason` after the first `.robot` or `.resource` edit. The notice SHALL say that the edit was applied, so the agent does not undo it.

#### Scenario: Copilot CLI first edit without robotcode
- **WHEN** Copilot CLI writes a `.robot` file in a project without robotcode
- **THEN** the hook's reason says the edit was applied, that the error check needs `robotcode[all]`, and gives the install command; a second edit in the same session does not repeat it

### Requirement: The output channel per agent is verified and documented

The README SHALL state, per supported agent and version, which hook text reaches the model. Each claim SHALL come from a live check that a release re-runs.

#### Scenario: README states the channel
- **WHEN** the README's hooks section is read
- **THEN** it names, for Claude Code, Codex, Copilot CLI, VS Code Copilot, Cursor, OpenCode and Antigravity, whether the environment report reaches the model, and the agent version that was checked
