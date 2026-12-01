# Spec Delta

## REMOVED Requirements

### Requirement: No plugin dependency on the robotcode plugin

**Reason**: The robotcode plugin is the base the Robot Framework plugins build on, and Claude Code can now install it as a cross-marketplace dependency. The new `rf-stack` plugin carries that dependency.

**Migration**: Replaced by "Only rf-stack depends outside the marketplace" below and by the `companion-plugin-dependency` capability. `rf-core` and the technology plugins keep loading without the robotcode marketplace.

## ADDED Requirements

### Requirement: Only rf-stack depends outside the marketplace

Of the plugins in this marketplace, only `rf-stack` SHALL declare a dependency outside it: the bare string `robotcode@robotframework-agent-plugins`. Every other dependency SHALL name a plugin of this marketplace by bare name, without a version range, and no other manifest SHALL point outside this marketplace.

#### Scenario: Manifests checked
- **WHEN** every `plugin.json` and `marketplace.json` in the repository is parsed
- **THEN** the only entry naming another marketplace is `robotcode@robotframework-agent-plugins` in `plugins/rf-stack/.claude-plugin/plugin.json`, and `allowCrossMarketplaceDependenciesOn` equals `["robotframework-agent-plugins"]`

#### Scenario: Other manifests
- **WHEN** the Codex, Copilot, Antigravity and Open Plugins manifests are read
- **THEN** none has a field that points outside this marketplace

#### Scenario: rf-core loads without the robotcode marketplace
- **WHEN** `rf-core` is installed in Claude Code in an isolated home where the `robotframework-agent-plugins` marketplace was never added
- **THEN** the install succeeds and its skills, subagents and hooks are listed

### Requirement: Install advice follows the project's package manager

Wherever the plugins tell an agent how to install or upgrade robotcode, the command SHALL match the project's package manager (uv, Poetry, PDM, Hatch, or pip into the project venv; uv when nothing is found). The advice SHALL tell the agent to ask the user before installing, and SHALL NOT recommend `uvx`, `pipx` or `uv tool`.

#### Scenario: venv + pip project
- **WHEN** a session starts in a project with a `.venv`, a `requirements-dev.txt` and no lock file, and robotcode is missing
- **THEN** the notice gives `pip install "robotcode[all]>=2.8"` for that venv and says to add it to `requirements-dev.txt`, and contains no `uv add`

#### Scenario: Poetry project
- **WHEN** the project has `poetry.lock`
- **THEN** the notice gives `poetry add --group dev "robotcode[all]>=2.8"`

#### Scenario: uv, PDM and Hatch projects
- **WHEN** the project has `uv.lock` (or `[tool.uv]`), `pdm.lock`, or `[tool.hatch]` in `pyproject.toml`
- **THEN** the notice gives `uv add --dev "robotcode[all]>=2.8"`, `pdm add -dG dev "robotcode[all]>=2.8"`, or the instruction to add `robotcode[all]>=2.8` to the Hatch environment's dependencies

#### Scenario: Nothing found
- **WHEN** the project has no lock file, tool section or venv
- **THEN** the notice gives the uv command and points to `rf-setup`

## MODIFIED Requirements

### Requirement: Session start reports robotcode availability

The `SessionStart` environment report SHALL say whether robotcode is ready in the project environment: version 2.8 or later with the `runner`, `analyze` and `repl` extras and Robocop. When it is not, a notice of at most 600 characters SHALL reach the model through the calling agent's output channel. The report SHALL never block the session.

#### Scenario: robotcode missing
- **WHEN** a session starts in a Robot Framework project whose environment has Robot Framework but no robotcode
- **THEN** the model-facing notice states that robotcode is not installed, that keyword lookup, result analysis and the error check on edit need it, says to ask the user, and gives the install command for the project; the hook exits 0

#### Scenario: robotcode without extras
- **WHEN** the project environment has the base `robotcode` 2.8 package without extras
- **THEN** the notice says robotcode lacks the `runner`, `analyze` and `repl` extras and Robocop, and gives the command that installs `robotcode[all]`; it does not say that errors are checked on edit

#### Scenario: robotcode too old
- **WHEN** the project environment has robotcode 2.7
- **THEN** the notice states that 2.8 or later is required (for `robotcode doc`) and shows the upgrade command

#### Scenario: Companion named when absent
- **WHEN** robotcode is not ready and the robotcode plugin or skill is not installed for any agent on the machine
- **THEN** the notice also names `robotcode@robotframework-agent-plugins` and `rf-setup`

#### Scenario: robotcode ready
- **WHEN** the project environment has `robotcode[all]` 2.8 or later
- **THEN** the model-facing text is at most one line, and contains no install command
