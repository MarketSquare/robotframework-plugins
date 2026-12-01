# Spec Delta

## ADDED Requirements

### Requirement: The catalogue knows which agents a plugin serves

`catalog.yaml` SHALL accept an optional `agents` list. A plugin that lists `agents` SHALL be offered only to those agents: the generated catalogue names them, and the installer skips the plugin for other agents and in file mode. `rf-stack` SHALL list `[claude-code]`.

#### Scenario: Catalogue names the agent
- **WHEN** `docs/catalog.md` is generated
- **THEN** the `rf-stack` row says it is for Claude Code and that it brings `rf-core` and the robotcode plugin

#### Scenario: Dependency-only plugin checked
- **WHEN** a dependency-only plugin's `plugin.json` names a marketplace other than `robotframework-agent-plugins`, or a version range
- **THEN** `python scripts/build-catalog.py --check` fails and names the entry

### Requirement: Generated manifests include the Antigravity files

`scripts/build-catalog.py` SHALL generate each content plugin's `.antigravity-plugin/plugin.json`, with the same name, version, description and author as its Claude manifest, and `--check` SHALL fail when it is stale.

#### Scenario: Version stamp
- **WHEN** the release version changes and `python scripts/build-catalog.py` runs
- **THEN** every `.antigravity-plugin/plugin.json` carries the new version
