# Spec Delta

## MODIFIED Requirements

### Requirement: robotcode CLI is a documented prerequisite

rf-agentskills SHALL require robotcode 2.9 or later, the first version with `robotcode session`: `robotcode[all]>=2.9` installed in the project's Python environment. The requirement SHALL appear in:
- the root README;
- the plugin README;
- the `rf-setup` skill;
- the `compatibility` field of every shipped skill whose guidance runs a robotcode command.

The README SHALL explain the choice of the `all` extra:
- it is the only extra that bundles everything the skills and hooks use:
  - `runner` (`robot`, `discover`, `results`, `libdoc`);
  - `analyze` (`analyze code`);
  - `repl` (`doc`, `repl`, `session`, `robot-debug`);
  - Robocop, which the advisory hook tiers use;
- `runner` alone is enough to execute tests in CI.

The texts SHALL NOT recommend `uvx`, `pipx` or `uv tool` for robotcode, because an isolated install cannot see the project's libraries.

#### Scenario: README states the requirement
- **WHEN** the root README's prerequisites section is read
- **THEN** it names `robotcode[all]>=2.9` in the project environment, gives one install command each for uv, Poetry and venv + pip, and explains why the `all` extra is required

#### Scenario: Skill compatibility names robotcode
- **WHEN** the frontmatter of any shipped skill whose SKILL.md contains a `robotcode` command is read
- **THEN** its `compatibility` text names `robotcode[all]>=2.9` in the project environment and stays within 500 characters

#### Scenario: One floor everywhere
- **WHEN** shipped texts, hooks, READMEs, installer assets and tests are searched for `robotcode[all]>=2.8` and "2.8 or later"
- **THEN** nothing is found outside `CHANGELOG.md` history and archived changes, and the hook minimum `ROBOTCODE_MIN` is `2.9`

#### Scenario: No isolated install advice
- **WHEN** shipped skill, README and hook texts are searched for `uvx robotcode`, `pipx install robotcode`, `pipx run robotcode` and `uv tool install robotcode`
- **THEN** none is found outside a sentence that warns against them

### Requirement: Session start reports robotcode availability

The `SessionStart` environment report SHALL say whether robotcode is ready in the project environment: version 2.9 or later with the `runner`, `analyze` and `repl` extras and Robocop. When it is not, a notice of at most 600 characters SHALL reach the model through the calling agent's output channel. The report SHALL never block the session. Versions SHALL be compared by their release segments, so a 2.9.0 dev build counts as 2.9.

#### Scenario: robotcode missing
- **WHEN** a session starts in a Robot Framework project whose environment has Robot Framework but no robotcode
- **THEN** the model-facing notice states that robotcode is not installed, that keyword lookup, result analysis and the error check on edit need it, says to ask the user, and gives the install command for the project; the hook exits 0

#### Scenario: robotcode without extras
- **WHEN** the project environment has the base `robotcode` 2.9 package without extras
- **THEN** the notice says robotcode lacks the `runner`, `analyze` and `repl` extras and Robocop, and gives the command that installs `robotcode[all]`; it does not say that errors are checked on edit

#### Scenario: robotcode too old
- **WHEN** the project environment has robotcode 2.7, or 2.8 with or without extras
- **THEN** the notice states that 2.9 or later is required (`robotcode session` needs it) and shows the upgrade command to `robotcode[all]>=2.9`; on 2.8 with `analyze` the edit-time check still runs

#### Scenario: Companion named when absent
- **WHEN** robotcode is not ready and the robotcode plugin or skill is not installed for any agent on the machine
- **THEN** the notice also names `robotcode@robotframework-agent-plugins` and `rf-setup`

#### Scenario: robotcode ready
- **WHEN** the project environment has `robotcode[all]` 2.9.0, 2.9.0.dev264, 2.9.0-dev.264 or 2.10.0
- **THEN** the model-facing text is at most one line, and contains no install command

### Requirement: robotcode traps are handed upstream

Before `rf-robotcode` is deleted, every limitation in its gotchas reference that the robotcode plugin's skill does not document SHALL be re-checked on robotcode 2.8.0. The result for each limitation SHALL be recorded in the change's design notes:
- one that still reproduces SHALL be reported to `robotcodedev/robotframework-agent-plugins`, or to `robotcodedev/robotcode` for a CLI defect;
- one that no longer reproduces SHALL be recorded as fixed.

rf-agentskills SHALL NOT keep robotcode CLI traps in its own skills, unless the trap is specific to a test library's use of robotcode and is taught in that library's skill, or it is the piped fallback for agents where a session can't run, which stays until the robotcode plugin documents one.

#### Scenario: Each trap has an outcome
- **WHEN** the change's design notes are read after implementation
- **THEN** each re-checked limitation has the robotcode version tested, the outcome (reproduces / fixed), and for a reproducing one the upstream issue or PR link

#### Scenario: Library-specific trap stays local
- **WHEN** a trap concerns how one test library behaves under `robotcode repl` (for example Browser needing an existing output directory)
- **THEN** it may stay in that library skill's Gotchas section, stated with the robotcode version it was observed on

#### Scenario: Piped fallback stays until upstream has one
- **WHEN** a shipped text gives the piped fallback for a per-command sandbox
- **THEN** it is the short paragraph from the `robotcode-sessions` capability, and it is removed once the robotcode plugin's skill documents a fallback

## ADDED Requirements

### Requirement: The repository develops against robotcode 2.9

The repository's own development environment and CI SHALL install `robotcode[all]>=2.9`, so that tests, eval runs and the live checks of shipped guidance run on the version the texts require, and local checks and CI run the same robotcode version.

#### Scenario: Dev dependency
- **WHEN** `pyproject.toml` and `uv.lock` are read
- **THEN** the dev dependency is `robotcode[all]>=2.9`, the lock resolves robotcode 2.9.x, and `uv sync --all-packages` succeeds without extra flags

#### Scenario: CI installs
- **WHEN** the `pip install` lines in `.github/workflows/ci.yml` that install robotcode are read
- **THEN** each one installs `robotcode[all]>=2.9`, and a CI step starts a REPL session, sends `Log    ok` and stops it, all with exit code 0

### Requirement: The installer follows the robotcode floor

The `robotframework-plugins` installer SHALL check for `robotcode[all]>=2.9` in the project environment, report an older robotcode as older than 2.9, and fetch the robotcode plugin from the upstream tag of the same release line, `robotcode--v2.9.0`, so that the installed skill teaches `robotcode session`.

#### Scenario: Installer requirement
- **WHEN** the installer checks the project environment
- **THEN** its requirement string is `robotcode[all]>=2.9` and a robotcode 2.8.0 is reported as older than 2.9

#### Scenario: Plugin tag
- **WHEN** the installer prints or uses the upstream source of the robotcode plugin
- **THEN** it names the tag `robotcode--v2.9.0`
