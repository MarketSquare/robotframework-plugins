# Spec Delta

## MODIFIED Requirements

### Requirement: The content is split into a core and technology plugins

The catalogue SHALL contain `rf-core`, `rf-web`, `rf-api`, `rf-mobile`, `rf-desktop` and `rf-stack`, and every skill and subagent SHALL belong to exactly one of them. A technology plugin SHALL NOT be added without content and at least one maintainer. `rf-stack` is the one dependency-only plugin, listed for Claude Code only.

#### Scenario: Content per plugin
- **WHEN** the plugins' skill, subagent and hook folders are listed
- **THEN** `rf-core` holds `rf-language`, `rf-bdd`, `rf-setup`, `rf-python-library`, the three subagents and all hooks; `rf-web` holds `rf-browser` and `rf-selenium`; `rf-api` holds `rf-requests` and `rf-restinstance`; `rf-mobile` holds `rf-appium`; `rf-desktop` holds `rf-platynui`; `rf-stack` holds nothing and depends on `rf-core` and `robotcode@robotframework-agent-plugins`

#### Scenario: Every skill has one home
- **WHEN** the skill directories of all plugins are listed
- **THEN** the ten skills appear once each, in the plugins "Content per plugin" names

#### Scenario: Empty plugin refused
- **WHEN** a PR adds `plugins/rf-database/` with a `catalog.yaml` but no skill, subagent or hook
- **THEN** the catalogue check fails and says a plugin needs content

#### Scenario: rf-stack accepted without content
- **WHEN** the catalogue check runs on `plugins/rf-stack/`, which has a `catalog.yaml` and a `plugin.json` with the two dependencies and no other content
- **THEN** the check passes
