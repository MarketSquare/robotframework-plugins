# Spec Delta

## MODIFIED Requirements

### Requirement: Skill exists with conformant frontmatter and layout

The repository SHALL provide the skill at `plugins/rf-core/skills/rf-language/` with:
- a `SKILL.md` whose frontmatter `name` is `rf-language` (equal to the directory name), with `description`, `license`, `compatibility` and `metadata` (`author`, `version`) in the form required for every shipped skill;
- a `references/` directory;
- an `assets/examples/` directory;
- a `scripts/` directory containing `rf_conventions.py`.

The `compatibility` text SHALL be at most 500 characters and SHALL state that Python and `robotframework>=7` in the project environment are needed for the bundled script, that the guidance is version-gated, and that `robotcode[all]>=2.9` is required in the project environment (it also provides Robocop). The skill SHALL contain only regular files (no symlinks).

#### Scenario: Directory and frontmatter
- **WHEN** `plugins/rf-core/skills/rf-language/SKILL.md` is parsed
- **THEN** `name` is `rf-language`, `license`, `compatibility` (≤ 500 characters) and `metadata` (`author`, `version`) are present, `scripts/rf_conventions.py` exists, and the skill validator used for all skills reports no violation
