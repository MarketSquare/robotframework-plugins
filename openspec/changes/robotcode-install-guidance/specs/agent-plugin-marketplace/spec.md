# Spec Delta

## ADDED Requirements

### Requirement: Install docs add the robotcode companion per agent

The per-agent install section of the README SHALL add the `robotframework-agent-plugins` marketplace and the robotcode plugin in the same block as the Robot Framework plugins, in the form each agent supports: `rf-stack` for Claude Code, one install per plugin for agents that do not resolve dependencies, and the RobotCode extension for VS Code.

#### Scenario: Claude Code block
- **WHEN** the README's Claude Code section is read
- **THEN** it shows `claude plugin marketplace add MarketSquare/robotframework-plugins`, `claude plugin marketplace add robotcodedev/robotframework-agent-plugins` and `claude plugin install rf-stack@robotframework-plugins`, in that order

#### Scenario: Agents without dependencies
- **WHEN** the README's Copilot CLI, Codex and Cursor sections are read
- **THEN** each adds the upstream marketplace and installs `robotcode@robotframework-agent-plugins` next to `rf-core`

#### Scenario: VS Code
- **WHEN** the README's VS Code section is read
- **THEN** it says that the RobotCode extension already bundles the robotcode plugin

### Requirement: The project settings example includes the companion

The committed project-scope `.claude/settings.json` example SHALL list both marketplaces in `extraKnownMarketplaces` and enable `rf-stack`, `robotcode` and the chosen technology plugins.

#### Scenario: Project settings example
- **WHEN** the README's project-scope settings example is parsed as JSON
- **THEN** `extraKnownMarketplaces` holds `robotframework-plugins` and `robotframework-agent-plugins`, and `enabledPlugins` holds `rf-stack@robotframework-plugins` and `robotcode@robotframework-agent-plugins`
