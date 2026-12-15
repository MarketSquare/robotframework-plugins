# Spec Delta

## MODIFIED Requirements

### Requirement: robotcode is a prerequisite step

The skill SHALL install robotcode as part of every new or repaired setup, right after Robot Framework, as `robotcode[all]>=2.9` in the project environment:
- uv: `uv add --dev "robotcode[all]>=2.9"`;
- Poetry: `poetry add --group dev "robotcode[all]>=2.9"`;
- venv + pip: `pip install "robotcode[all]>=2.9"`.

The step SHALL state:
- the other rf-agentskills skills and hooks assume robotcode is present;
- `[all]` is needed because it alone bundles `runner`, `analyze`, `repl` and Robocop;
- a CI job that only runs tests can use `robotcode[runner]`;
- it is verified with `robotcode --version` and `robotcode discover info` through the project environment.

When robotcode is already present but older than 2.9, the skill SHALL show the upgrade command.

#### Scenario: New uv project gets robotcode
- **WHEN** `SKILL.md` Step 3 (new project with uv) is read
- **THEN** it adds `robotcode[all]>=2.9` as a dev dependency and verifies it with `uv run robotcode --version`

#### Scenario: Extras rationale stated
- **WHEN** the robotcode prerequisite step is read
- **THEN** it names the `runner`, `analyze` and `repl` extras and Robocop as the reasons for `[all]`, and names `robotcode[runner]` for test-only CI

#### Scenario: Existing project without robotcode
- **WHEN** an agent follows the skill in a project that has Robot Framework but no robotcode
- **THEN** the skill tells it to add robotcode with the project's own tool before writing or checking tests

## ADDED Requirements

### Requirement: Setup explains what needs robotcode 2.9

The robotcode step of `rf-setup` SHALL state that robotcode 2.9 or later is required and that `robotcode session` needs it. It SHALL treat `No such command 'session'` on robotcode 2.8 as a reason to upgrade to 2.9, not to reinstall `[all]` at the same version, and SHALL quote the error in both forms robotcode prints: `Error: No such command '…'` (2.8) and `[ ERROR ] No such command '…'` (2.9).

#### Scenario: No such command 'session'
- **WHEN** an agent following `rf-setup` sees `No such command 'session'` and `robotcode --version` prints 2.8.x
- **THEN** the skill tells it to ask the user, then upgrade to `robotcode[all]>=2.9` with the project's tool, and not to reinstall `robotcode[all]` at 2.8

#### Scenario: Missing extra in the 2.9 error form
- **WHEN** an agent sees `[ ERROR ] No such command 'analyze'.` on robotcode 2.9
- **THEN** the skill still tells it to install `robotcode[all]` with the project's tool

#### Scenario: Upgrade command
- **WHEN** the project uses uv and robotcode is 2.8
- **THEN** the upgrade shown is `uv add --dev "robotcode[all]>=2.9"` (or the project's equivalent for Poetry and pip), with no prerelease option
