# Spec Delta

## MODIFIED Requirements

### Requirement: Skill exists with conformant frontmatter and layout

The skill SHALL live at `plugins/rf-core/skills/rf-bdd/` with `SKILL.md` whose `name` is `rf-bdd`. Its frontmatter SHALL satisfy the skill-metadata-conformance rules:
- `license: Apache-2.0`;
- a `compatibility` field naming Python 3.8+, `robotframework>=7` and `robotcode[all]>=2.9` in the project environment;
- `metadata.author`, and no `metadata.version` (a skill's version is its plugin's).

The skill SHALL contain `SKILL.md`, a `references/` folder and an `assets/` folder. It SHALL contain no `scripts/` folder and no `allowed-tools` field.

#### Scenario: Frontmatter validates
- **WHEN** `python scripts/validate-skills.py --channel all` runs
- **THEN** `rf-bdd` passes every frontmatter rule and has no `metadata.version`

#### Scenario: Skill is shipped by rf-core
- **WHEN** `python scripts/build-catalog.py --check` runs
- **THEN** `rf-bdd` is listed once, in `rf-core`
