# Spec Delta

## Purpose

Makes the Antigravity CLI (`agy`) a supported agent: the plugin files it loads, the hooks format it reads, and how users install the plugins and the robotcode companion there.

## ADDED Requirements

### Requirement: Plugins carry generated Antigravity files

Every plugin with content SHALL carry a generated Antigravity manifest at `.antigravity-plugin/plugin.json`. A plugin with subagents SHALL carry them in Antigravity's format under `variants/antigravity/agents/`, and a plugin with hooks SHALL carry a root `hooks.json` in Antigravity's format. All of them SHALL be generated from the canonical files and covered by the drift check.

#### Scenario: Hooks format
- **WHEN** rf-core's root `hooks.json` is read
- **THEN** it maps a named hook to `SessionStart`, `PreInvocation`, `PostToolUse` and `Stop`, with edits matched as `write_to_file|write_file|replace_file_content|edit_file`

#### Scenario: Subagent format
- **WHEN** a file under `variants/antigravity/agents/` is read
- **THEN** its `tools` is a YAML list and the rest equals the canonical subagent

#### Scenario: Validation passes
- **WHEN** `agy plugin validate --strict` runs on the folder the installer writes for rf-core
- **THEN** it reports no error, and counts the 4 rf-core skills, the 3 subagents and the hooks

#### Scenario: Checkout loads skills and hooks
- **WHEN** `agy plugin validate plugins/rf-core` runs on the repository checkout
- **THEN** the skills and the root `hooks.json` load; the subagents, whose Claude-format `tools` string Antigravity rejects, are reported as skipped, and the README points to the installer for them

### Requirement: Other agents ignore the Antigravity files

Claude Code and Copilot CLI SHALL keep loading the plugin's hooks from `hooks/hooks.json` only.

#### Scenario: Other agents unaffected
- **WHEN** rf-core with the root `hooks.json` is loaded with `claude --plugin-dir` and `copilot --plugin-dir`
- **THEN** both run only the hooks from `hooks/hooks.json`

#### Scenario: Install from a checkout
- **WHEN** `agy plugin install <checkout>/plugins/rf-core` runs
- **THEN** `agy plugin list --json` shows rf-core with its skills and hooks, and a new session in a project without robotcode receives the robotcode notice

### Requirement: Antigravity install is documented

The README SHALL have an Antigravity section with the commands that install rf-core, the technology plugins and the robotcode companion, the hook events that are not ported, and the admin control (`pluginControls.pluginsDisabled`, `pluginControls.marketplaceDisabled`) that can block them.

#### Scenario: README section
- **WHEN** the README's Antigravity section is read
- **THEN** it gives the install commands, lists the hooks that are not ported, and names the version that was checked
