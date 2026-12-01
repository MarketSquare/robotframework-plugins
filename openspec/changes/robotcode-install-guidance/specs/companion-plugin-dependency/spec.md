# Spec Delta

## Purpose

Defines how users get the RobotCode project's `robotcode` plugin together with the Robot Framework plugins: the dependency-only `rf-stack` plugin for Claude Code, and the documented routes for agents without dependencies and for organisations that block the upstream marketplace.

## ADDED Requirements

### Requirement: rf-stack installs rf-core with the robotcode plugin

The marketplace SHALL list a plugin `rf-stack` that ships no skill, subagent or hook. Its `plugin.json` SHALL declare exactly two dependencies, `rf-core` and the bare string `robotcode@robotframework-agent-plugins`, and the marketplace manifest SHALL set `allowCrossMarketplaceDependenciesOn` to `["robotframework-agent-plugins"]`.

#### Scenario: Default install
- **WHEN** a user adds both marketplaces and runs `claude plugin install rf-stack@robotframework-plugins`
- **THEN** the output reports `+ 2 dependencies: rf-core, robotcode`, and `claude plugin list` shows `rf-stack`, `rf-core` and `robotcode` enabled

#### Scenario: Upstream marketplace missing
- **WHEN** only our marketplace is added and `rf-stack` is installed
- **THEN** `rf-core` is enabled, `rf-stack` reports that `robotcode@robotframework-agent-plugins` is not installed, and adding the upstream marketplace afterwards installs robotcode and enables `rf-stack`

#### Scenario: Declared in plugin.json without a version range
- **WHEN** `plugins/rf-stack/.claude-plugin/plugin.json` and the marketplace entry are read
- **THEN** the dependencies are in `plugin.json` as bare strings, and the marketplace entry has none (a dependency there refuses the whole install when the upstream marketplace is missing; a version range fails because the upstream entry has no version)

### Requirement: rf-stack says who it is for

`rf-stack`'s description SHALL say that it is for Claude Code, that it needs the `robotframework-agent-plugins` marketplace, and that users whose organisation blocks it install `rf-core` instead.

#### Scenario: Description
- **WHEN** the marketplace entry of `rf-stack` is read
- **THEN** its description names Claude Code and the `robotframework-agent-plugins` marketplace

### Requirement: A blocked upstream marketplace leaves the Robot Framework content working

`rf-core` and the technology plugins SHALL NOT declare a dependency outside this marketplace. When managed settings block or do not allow `robotframework-agent-plugins`, every plugin except `rf-stack` SHALL install and load.

#### Scenario: Allowlist without upstream
- **WHEN** managed settings set `strictKnownMarketplaces` to only `MarketSquare/robotframework-plugins`, and `rf-stack` and `rf-web` are installed
- **THEN** `rf-core` and `rf-web` are enabled and only `rf-stack` fails to load

#### Scenario: Policy arrives after install
- **WHEN** all plugins were installed and the organisation then blocks the upstream marketplace
- **THEN** `rf-core` and the technology plugins still load

### Requirement: Routes for organisations that block the upstream marketplace are documented

The README SHALL have a section for organisations with marketplace restrictions that gives, best first, the routes to the robotcode plugin or skill, and names the admin setting per agent where one exists.

#### Scenario: Routes listed
- **WHEN** the section is read
- **THEN** it gives, in order: allowing `robotcodedev/robotframework-agent-plugins`; an internal mirror that keeps the marketplace name and the `robotcode--v<version>` tags; `rf-core` plus the robotcode skill as a plain folder from a pinned tag; the RobotCode VS Code extension; and `rf-core` alone

#### Scenario: Admin settings named
- **WHEN** the section is read
- **THEN** it names Claude Code `strictKnownMarketplaces`, Copilot enterprise managed settings, Codex `requirements.toml`, Antigravity `pluginControls` and OpenCode `policies`

#### Scenario: Mirror satisfies the dependency
- **WHEN** a same-named mirror of `robotframework-agent-plugins` is the only allowed source besides our marketplace, and `rf-stack` is installed
- **THEN** `rf-stack`, `rf-core` and `robotcode` are enabled, with robotcode read from the mirror

#### Scenario: Plain skill under an allowlist
- **WHEN** the robotcode skill folder is copied into the user's skills directory and the upstream marketplace is not allowed
- **THEN** a new session lists the `robotcode` skill next to the rf-core skills

### Requirement: Agents without plugin dependencies get the companion through documented commands

For Codex, Copilot CLI, Cursor, OpenCode and Antigravity, the README and the installer SHALL give the commands that add the robotcode plugin or skill next to rf-core. `rf-stack` SHALL be documented as Claude Code only, and the installer SHALL NOT install it for other agents or in file mode.

#### Scenario: Installer skips rf-stack outside Claude Code
- **WHEN** `robotframework-plugins install --agent codex --plugins all` runs
- **THEN** `rf-stack` is not installed, and the output gives the commands that add the robotcode plugin for Codex
